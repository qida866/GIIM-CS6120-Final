"""短期 HttpOnly 会话；凭据撤销即时失效，不把密码放在浏览器存储。"""

import hashlib
import json
import os
from pathlib import Path
import secrets
import time

COOKIE = "giim_cs6120_session"


def current_entry(username: str) -> dict | None:
    try:
        return json.loads(Path(os.environ["CS6120_AUTH_FILE"]).read_text()).get(username)
    except (OSError, KeyError, ValueError, AttributeError):
        return None


class Sessions:
    def __init__(self) -> None:
        self.entries: dict[str, dict] = {}

    def issue(self, identity: tuple[str, str]) -> str:
        self.entries = {k: v for k, v in self.entries.items() if v["expires"] > time.monotonic()}
        if len(self.entries) >= 100:
            raise ValueError("Session capacity reached")
        token = secrets.token_urlsafe(32)
        self.entries[hashlib.sha256(token.encode()).hexdigest()] = {
            "identity": identity,
            "credential": current_entry(identity[0]),
            "expires": time.monotonic() + 3600,
        }
        return token

    def resolve(self, token: str) -> tuple[str, str] | None:
        key = hashlib.sha256(token.encode()).hexdigest()
        entry = self.entries.get(key)
        if not entry:
            return None
        if (
            entry["expires"] <= time.monotonic()
            or current_entry(entry["identity"][0]) != entry["credential"]
        ):
            self.entries.pop(key, None)
            return None
        return entry["identity"]

    def revoke(self, token: str) -> None:
        self.entries.pop(hashlib.sha256(token.encode()).hexdigest(), None)
