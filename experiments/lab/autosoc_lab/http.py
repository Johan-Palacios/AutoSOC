"""Bounded HTTP client for the lab adapters."""
from __future__ import annotations

import json
import ssl
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, HTTPSHandler, Request, build_opener


class RemoteError(Exception):
    def __init__(self, code: str, retryable: bool = False, retry_after: int = 0):
        super().__init__(code)
        self.retryable = retryable
        self.retry_after = retry_after


class RejectRedirects(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def endpoint(value: str, *, local_http: bool = False) -> str:
    parsed = urlsplit(value)
    allowed_http = local_http and parsed.scheme == "http" and parsed.hostname in {
        "localhost", "127.0.0.1", "::1"
    }
    if (parsed.scheme != "https" and not allowed_http) or not parsed.netloc:
        raise ValueError("invalid adapter endpoint")
    if parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise ValueError("credentials and parameters must be separate")
    return value.rstrip("/")


def exchange(url, *, method=None, payload=None, headers=None, timeout=5, ca_file=None, read=None):
    headers = {"Accept": "application/json", **(headers or {})}
    data = None
    if payload is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(payload).encode()
    request = Request(url, data=data, headers=headers, method=method)
    opener = build_opener(RejectRedirects(), HTTPSHandler(context=ssl.create_default_context(cafile=ca_file)))
    try:
        with opener.open(request, timeout=timeout) as response:
            if read is not None:
                return read(response)
            buffer = response.read(4 * 1024 * 1024 + 1)
            if len(buffer) > 4 * 1024 * 1024:
                raise RemoteError("response_too_large")
            return json.loads(buffer)
    except HTTPError as error:
        retry_after = error.headers.get("Retry-After", "")
        if error.code == 429:
            try:
                retry_after = json.loads(error.read(16384)).get("parameters", {}).get("retry_after", retry_after)
            except (ValueError, AttributeError, OSError):
                pass
        try:
            delay = max(0, int(retry_after))
        except (TypeError, ValueError):
            delay = 0
        error.close()
        raise RemoteError(f"http_{error.code}", error.code in {408, 429} or error.code >= 500, delay) from None
    except ssl.SSLCertVerificationError:
        raise RemoteError("tls_verification_failed") from None
    except URLError as error:
        if isinstance(error.reason, ssl.SSLCertVerificationError):
            raise RemoteError("tls_verification_failed") from None
        raise RemoteError("network_unavailable", True) from None
    except OSError:
        raise RemoteError("network_unavailable", True) from None
    except (ValueError, UnicodeError):
        raise RemoteError("invalid_remote_json") from None
