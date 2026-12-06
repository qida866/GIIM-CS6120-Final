"""只验证引用 URL，不代替用户抓取任意远程地址。"""

import ipaddress
from urllib.parse import urlsplit


def citation_url(value: str | None) -> dict:
    if not value:
        return {"status": "MISSING", "url": None}
    try:
        url = urlsplit(value)
        host = url.hostname or ""
        if url.scheme not in {"https", "http"} or not host or url.username or url.password:
            raise ValueError
        if any(ord(c) < 33 for c in value) or host == "localhost" or "." not in host:
            raise ValueError
        try:
            if not ipaddress.ip_address(host).is_global:
                raise ValueError
        except ValueError as exc:
            if ":" in host or host.replace(".", "").isdigit():
                raise ValueError from exc
        if host.endswith((".local", ".localhost", ".internal")):
            raise ValueError
        return {"status": "UNVERIFIED_ACCESSIBILITY", "url": value}
    except ValueError:
        return {"status": "INVALID", "url": None}
