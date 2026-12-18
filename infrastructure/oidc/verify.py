"""Real OIDC integration over HTTPS using a loopback authorization callback.

The human flow uses an HTTP user-agent harness with cookies, redirects and the
Keycloak login form. It exercises Authorization Code with PKCE, without a UI.
"""
import argparse
import base64
import hashlib
import http.cookiejar
import json
import os
import secrets
import ssl
import subprocess
import sys
import threading
import time
from html.parser import HTMLParser
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlencode, urlsplit
from urllib.request import HTTPSHandler, HTTPCookieProcessor, Request, build_opener

ISSUER = os.environ.get("AUTOSOC_OIDC_ISSUER", "https://localhost:58443/realms/autosoc-lab")
API_BASE = os.environ.get("AUTOSOC_E2E_API_BASE", "https://localhost:58001")
API = API_BASE + "/api/v1/auth/me"
CALLBACK_URI = os.environ.get("AUTOSOC_OIDC_CALLBACK_URI", "http://127.0.0.1:58002/callback")


def request(opener, url, data=None, token=None):
    headers = {}
    if token:
        headers["Authorization"] = "Bearer " + token
    if data is not None:
        headers["Content-Type"] = "application/x-www-form-urlencoded"
    req = Request(url, data=urlencode(data).encode() if data is not None else None, headers=headers)
    try:
        with opener.open(req,timeout=15) as response:
            return response.status, response.read().decode()
    except HTTPError as error:
        return error.code, error.read().decode()


class LoginForm(HTMLParser):
    def __init__(self):
        super().__init__()
        self.action = None
        self.fields = {}
        self._active = False

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag == "form" and values.get("id", "").startswith("kc-"):
            self.action = values.get("action")
            self._active = True
        if tag == "input" and self._active and values.get("name"):
            self.fields[values["name"]] = values.get("value", "")

    def handle_endtag(self, tag):
        if tag == "form":
            self._active = False


MFA_RUNTIME = None


def configure_mfa(runtime):
    global MFA_RUNTIME
    MFA_RUNTIME = Path(runtime)


def mfa_code(username, secret=None):
    """A client-side test authenticator; the IdP alone validates second factors."""
    import pyotp
    if MFA_RUNTIME is None:
        raise RuntimeError("MFA test runtime not configured")
    path = MFA_RUNTIME / "mfa.json"
    records = json.loads(path.read_text()) if path.exists() else {}
    item = records.setdefault(username, {})
    if secret:
        item["secret"] = secret.replace(" ", "")
    if "secret" not in item:
        raise RuntimeError("Synthetic OTP credential has not been enrolled")
    counter = int(time.time()) // 30
    if counter <= item.get("last_counter", -1):
        delay = (item["last_counter"] + 1) * 30 - time.time() + 0.2
        time.sleep(max(0, delay))
        counter = int(time.time()) // 30
    item["last_counter"] = counter
    temporary = path.with_suffix(".new")
    temporary.write_text(json.dumps(records))
    temporary.chmod(0o600)
    temporary.replace(path)
    return pyotp.TOTP(item["secret"], digits=6, interval=30, digest=hashlib.sha256).at(counter * 30)


def complete_login(opener, status, html, credentials, otp_probe=None):
    """Handle the existing Keycloak forms, including supported OTP enrollment."""
    for _ in range(5):
        form = LoginForm()
        form.feed(html)
        if status != 200 or not form.action:
            return status, html
        target = urlsplit(form.action)
        if target.scheme != "https" or target.netloc != urlsplit(ISSUER).netloc:
            raise RuntimeError("Identity form origin mismatch")
        if "username" in form.fields:
            data = {"username": credentials["username"], "password": credentials["password"], "credentialId": ""}
        elif "totpSecret" in form.fields:
            data = dict(form.fields)
            data.update(totp=mfa_code(credentials["username"], base64.b32encode(form.fields["totpSecret"].encode()).decode()),
                        userLabel="Synthetic laboratory authenticator")
        elif "otp" in form.fields:
            if otp_probe is not None:
                status, html = otp_probe(opener, form.action)
                otp_probe = None
                continue
            data = {"otp": mfa_code(credentials["username"])}
        else:
            return status, html
        status, html = request(opener, form.action, data)
    raise RuntimeError("Identity flow exceeded its bounded form transitions")


def human_token(opener, credentials, *, otp_probe=None):
    state = secrets.token_urlsafe(32)
    verifier = secrets.token_urlsafe(48)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    class Callback(BaseHTTPRequestHandler):
        code = None
        received_state = None
        def do_GET(self):
            query = parse_qs(urlsplit(self.path).query)
            Callback.code = query.get("code",[None])[0]
            Callback.received_state = query.get("state",[None])[0]
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"Laboratory authorization completed.")
        def log_message(self,*args):
            pass
    callback = urlsplit(CALLBACK_URI)
    if callback.scheme != "http" or callback.hostname != "127.0.0.1" or callback.path != "/callback":
        raise RuntimeError("OIDC callback must use the loopback callback endpoint")
    with HTTPServer(("127.0.0.1",callback.port),Callback) as server:
        thread = threading.Thread(target=server.serve_forever,daemon=True)
        thread.start()
        try:
            status, html = request(opener, ISSUER+"/protocol/openid-connect/auth?"+urlencode({
                "client_id":"autosoc-human","response_type":"code","scope":"openid",
                "redirect_uri":CALLBACK_URI,"state":state,
                "code_challenge":challenge,"code_challenge_method":"S256"}))
            form = LoginForm()
            form.feed(html)
            if status != 200 or not form.action:
                raise RuntimeError("human login form unavailable")
            target = urlsplit(form.action)
            if target.scheme != "https" or target.netloc != urlsplit(ISSUER).netloc:
                raise RuntimeError("human login form origin mismatch")
            complete_login(opener,status,html,credentials,otp_probe)
            if not Callback.code or Callback.received_state != state:
                raise RuntimeError("authorization callback invalid")
            status, body = request(opener, ISSUER+"/protocol/openid-connect/token",{
                "grant_type":"authorization_code","client_id":"autosoc-human","code":Callback.code,
                "redirect_uri":CALLBACK_URI,"code_verifier":verifier})
            if status != 200:
                raise RuntimeError("human code exchange rejected")
            return json.loads(body)
        finally:
            server.shutdown()
            thread.join()


def verify(runtime):
    configure_mfa(runtime)
    context = ssl.create_default_context(cafile=str(runtime/"ca.pem"))
    opener = build_opener(HTTPSHandler(context=context),HTTPCookieProcessor(http.cookiejar.CookieJar()))
    credentials = json.loads((runtime/"secrets.json").read_text())
    root = Path(__file__).resolve().parents[2]
    process = subprocess.Popen([sys.executable,str(Path(__file__).with_name("run_api.py")),str(runtime)],
                               cwd=root,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    try:
        for attempt in range(60):
            try:
                status,_ = request(opener,API_BASE+"/api/v1/health/live")
                if status == 200: break
            except OSError:
                pass
            if process.poll() is not None:
                raise RuntimeError("lab API process exited")
            time.sleep(1)
        else:
            raise RuntimeError("lab API did not start")
        results = {}
        tokens = {}
        for client, secret in (("autosoc-service","service_secret"),("autosoc-wrong","wrong_secret")):
            status, body = request(opener,ISSUER+"/protocol/openid-connect/token",
                                   {"grant_type":"client_credentials","client_id":client,"client_secret":credentials[secret]})
            if status != 200:
                raise RuntimeError("service token request rejected")
            tokens[client] = json.loads(body)["access_token"]
        status,body = request(opener,API,token=tokens["autosoc-service"])
        results["service"] = {"status":status,"identity_type":json.loads(body).get("identity_type")}
        results["anonymous"] = request(opener,API)[0]
        pieces = tokens["autosoc-service"].split(".")
        signature = pieces[2]
        altered = ".".join(pieces[:2]+[("A" if signature[0] != "A" else "B")+signature[1:]])
        results["altered_signature"] = request(opener,API,token=altered)[0]
        results["wrong_audience"] = request(opener,API,token=tokens["autosoc-wrong"])[0]
        human = human_token(opener,credentials)
        status,body = request(opener,API,token=human["access_token"])
        results["human"] = {"status":status,"identity_type":json.loads(body).get("identity_type")}
        results["id_token_as_access"] = request(opener,API,token=human["id_token"])[0]
        assert results == {"service":{"status":200,"identity_type":"service"},"anonymous":401,
                           "altered_signature":401,"wrong_audience":401,
                           "human":{"status":200,"identity_type":"human"},"id_token_as_access":401},results
        print(json.dumps(results,indent=2))
    finally:
        process.terminate()
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runtime",type=Path)
    args=parser.parse_args()
    verify(args.runtime)
