"""Finish one synthetic Wazuh lab case using local inference and mock Telegram."""
import argparse
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from uuid import UUID

from autosoc_lab.cli import db, env
from autosoc_lab.ollama import Ollama
from autosoc_lab.telegram import Telegram
from autosoc_lab.worker import step


class MockTelegram(BaseHTTPRequestHandler):
    def do_POST(self):
        message = json.loads(self.rfile.read(int(self.headers["Content-Length"])))["text"]
        self.server.fields.append(len(message.splitlines()))
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(b'{"ok":true,"result":{"message_id":42}}')

    def log_message(self, *_):
        pass


def run(event_id, model_name):
    store = db()
    with ThreadingHTTPServer(("127.0.0.1", 0), MockTelegram) as listener:
        listener.fields = []
        server = threading.Thread(target=listener.serve_forever, daemon=True)
        server.start()
        try:
            mock = Telegram("f00-mock", "f00-mock", f"http://127.0.0.1:{listener.server_port}")
            model = Ollama("http://127.0.0.1:" + env("F00_OLLAMA_PORT", "51143"), model_name) if model_name else None
            step(store, "create_case", event_id=event_id)
            step(store, "notify", notification=mock, event_id=event_id)
            step(store, "analyze", model=model, event_id=event_id)
        finally:
            listener.shutdown()
            server.join()
    return {"simulator_field_counts": listener.fields, **store.summary(event_id)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("event_id", type=UUID)
    parser.add_argument("--model")
    args = parser.parse_args()
    print(json.dumps(run(args.event_id, args.model), indent=2))
