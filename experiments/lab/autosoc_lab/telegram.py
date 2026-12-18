"""Sanitized, synthetic lab notifications."""
from __future__ import annotations

from urllib.parse import quote

from .http import RemoteError, endpoint, exchange

SEVERITIES = {"INFO", "LOW", "MEDIUM", "HIGH", "CRITICAL"}
STATES = {"analysis_pending", "analysis_complete", "analysis_unavailable"}


class Telegram:
    def __init__(self, token, chat_id, base_url="https://api.telegram.org"):
        self.base_url = endpoint(base_url, local_http=True)
        self.token = token
        self.chat_id = chat_id

    def send(self, notice_id, severity, status):
        if severity not in SEVERITIES or status not in STATES:
            raise ValueError("invalid lab notification")
        text = "\n".join((
            f"Incidente F00-{notice_id}", f"Severidad {severity}", "Categoría alerta de laboratorio",
            "Resumen evento sintético procesado", f"Estado {status}",
        ))
        result = exchange(
            self.base_url + "/bot" + quote(self.token, safe=":") + "/sendMessage",
            payload={"chat_id": self.chat_id, "text": text}, timeout=10,
        )
        if not result.get("ok"):
            raise RemoteError("telegram_send_rejected")
        return result["result"]["message_id"]
