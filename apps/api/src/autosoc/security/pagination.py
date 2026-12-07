"""Authenticated cursors, scoped to actor, organization and the exact query."""

import base64
import json
from pathlib import Path

from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

from .authorization import AuthorizationDenied


class Pagination:
    def __init__(self, path):
        raw = base64.urlsafe_b64decode(Path(path).read_bytes().strip())
        derived = HKDF(
            algorithm=hashes.SHA256(),
            length=32,
            salt=None,
            info=b"autosoc/resource-pagination/v1",
        ).derive(raw)
        self.cipher = Fernet(base64.urlsafe_b64encode(derived))

    def encode(self, scope, last):
        return self.cipher.encrypt(
            json.dumps({"scope": scope, "last": last}).encode()
        ).decode()

    def decode(self, cursor, scope):
        try:
            if len(cursor) > 4096:
                raise ValueError()
            decoded = base64.b64decode(cursor.encode(), altchars=b"-_", validate=True)
            if base64.urlsafe_b64encode(decoded).decode() != cursor:
                raise ValueError()
            value = json.loads(self.cipher.decrypt(cursor.encode(), ttl=300))
            if value["scope"] != scope or not isinstance(value["last"], str):
                raise ValueError()
            return value["last"]
        except (InvalidToken, ValueError, KeyError, TypeError):
            raise AuthorizationDenied(422, "invalid_cursor") from None
