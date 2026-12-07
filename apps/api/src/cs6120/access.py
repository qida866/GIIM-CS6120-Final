"""演示访问边界：文件凭据、角色、全局限流及同源写操作。"""

import asyncio
import base64
from collections import defaultdict, deque
import hashlib
import hmac
import json
import os
import secrets
from pathlib import Path
import time

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import JSONResponse, Response, RedirectResponse
from urllib.parse import quote
from src.cs6120.sessions import Sessions, COOKIE
from src.cs6120.public_demo import public_route

PAGES = {"/cs6120", "/event-lab", "/corpus", "/evaluation", "/system-status", "/annotation"}


def authenticate(header: str) -> tuple[str, str] | None:
    try:
        raw = base64.b64decode(header.removeprefix("Basic "), validate=True).decode()
        username, password = raw.split(":", 1)
        if not header.startswith("Basic ") or len(password) > 200 or len(username) > 80:
            return None
        users = json.loads(Path(os.environ["CS6120_AUTH_FILE"]).read_text())
        entry = users.get(username)
        if not entry:
            return None
        digest = hashlib.pbkdf2_hmac(
            "sha256", password.encode(), bytes.fromhex(entry["salt"]), 200000
        ).hex()
        if hmac.compare_digest(digest, entry["hash"]) and entry["role"] in {
            "viewer",
            "reviewer",
            "owner",
        }:
            return username, entry["role"]
    except (ValueError, KeyError, OSError, UnicodeError, TypeError, AttributeError):
        pass
    return None


class DemoAccess(BaseHTTPMiddleware):
    def __init__(self, app: object) -> None:
        super().__init__(app)
        self.buckets: dict[str, deque] = defaultdict(deque)
        self.sessions = Sessions()
        self.anonymous_sessions = Sessions()

    def limited(self, key: str, limit: int) -> bool:
        now = time.monotonic()
        bucket = self.buckets[key]
        while bucket and bucket[0] <= now - 60:
            bucket.popleft()
        if len(bucket) >= limit:
            return True
        bucket.append(now)
        return False

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        path = request.url.path.rstrip("/") or "/"
        demo = os.getenv("CS6120_PUBLIC_DEMO") == "1"
        anonymous_allowed = (
            demo
            and os.getenv("CS6120_ANONYMOUS_DEMO") == "1"
            and public_route(path, request.method)
        )
        anonymous_token = None
        lab = path.startswith("/api/v1/event-lab/")
        course = path.startswith("/api/v1/cs6120/")
        if path == "/cs6120/login" or path in {
            "/assets/styles.css",
            "/assets/cs6120.css",
            "/assets/cs6120-login.js",
        }:
            return await call_next(request)
        if request.method not in {"GET", "HEAD", "OPTIONS"}:
            body = bytearray()
            try:
                async with asyncio.timeout(10):
                    async for chunk in request.stream():
                        body.extend(chunk)
                        if len(body) > 65536:
                            return JSONResponse({"detail": "Request exceeds 64 KiB"}, 413)
            except TimeoutError:
                return JSONResponse({"detail": "Request body timeout"}, 408)
            request._body = bytes(body)
        if path == "/api/v1/cs6120/session":
            return await self.session_request(request)
        if path == "/api/v1/health" and request.method in {"GET", "HEAD"}:
            return await call_next(request)
        if (
            os.getenv("CS6120_MAINTENANCE") == "1"
            and request.method == "POST"
            and (lab or path.endswith(("/analyses", "/model-test")))
        ):
            return JSONResponse(
                {"detail": "Corpus indexing in progress; inference paused to reserve memory"}, 503
            )
        protected = (
            demo
            or path == "/annotation"
            or path.startswith("/api/v1/cs6120/review")
            or path.endswith("/model-test")
        )
        if not protected:
            return await call_next(request)
        if self.limited("auth-global", 600 if os.getenv("CS6120_ANONYMOUS_DEMO") == "1" else 120):
            return JSONResponse({"detail": "Access rate limit"}, 429, headers={"Retry-After": "60"})
        identity = self.sessions.resolve(request.cookies.get(COOKIE, "")) or authenticate(
            request.headers.get("authorization", "")
        )
        if identity is None and anonymous_allowed:
            identity = self.anonymous_sessions.resolve(request.cookies.get("giim_cs6120_demo", ""))
            if identity is None:
                identity = ("anonymous:" + secrets.token_urlsafe(24), "public")
                try:
                    anonymous_token = self.anonymous_sessions.issue(identity)
                except ValueError:
                    return JSONResponse(
                        {"detail": "Demo session capacity reached; retry later"}, 429
                    )
        if identity is None:
            if path in PAGES:
                return RedirectResponse(
                    "/cs6120/login?next=" + quote(path, safe=""), status_code=303
                )
            return JSONResponse(
                {"detail": "Demo credentials required"},
                401,
                headers={
                    "Cache-Control": "no-store",
                },
            )
        if demo and not (path in PAGES or lab or course or path.startswith("/assets/")):
            return JSONResponse({"detail": "Not available in professor demo"}, 404)
        request.state.cs6120_user, request.state.cs6120_role = identity
        if path.startswith("/api/v1/cs6120/review") and identity[1] not in {"reviewer", "owner"}:
            return JSONResponse({"detail": "Reviewer role required"}, 403)
        if request.method not in {"GET", "HEAD"}:
            origin = request.headers.get("origin")
            if request.headers.get("sec-fetch-site") == "cross-site" or (
                origin
                and origin.rstrip("/")
                != (os.getenv("CS6120_PUBLIC_ORIGIN") or str(request.base_url)).rstrip("/")
            ):
                return JSONResponse({"detail": "Cross-origin mutation rejected"}, 403)
            if request.headers.get("content-type", "").split(";")[0] != "application/json":
                return JSONResponse({"detail": "JSON required"}, 415)
            if not (lab or course):
                return JSONResponse({"detail": "Operation unavailable"}, 403)
            if (lab or path.endswith(("/model-test", "/analyses"))) and self.limited(
                "inference-global", 6
            ):
                return JSONResponse(
                    {"detail": "Inference quota exhausted"}, 429, headers={"Retry-After": "60"}
                )
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        if anonymous_token:
            response.set_cookie(
                "giim_cs6120_demo",
                anonymous_token,
                max_age=3600,
                httponly=True,
                secure=demo,
                samesite="strict",
            )
        return response

    async def session_request(self, request: Request) -> Response:
        if request.method != "POST":
            return JSONResponse({"detail": "POST required"}, 405)
        origin = request.headers.get("origin")
        expected = (os.getenv("CS6120_PUBLIC_ORIGIN") or str(request.base_url)).rstrip("/")
        if request.headers.get("sec-fetch-site") == "cross-site" or (
            origin and origin.rstrip("/") != expected
        ):
            return JSONResponse({"detail": "Cross-origin login rejected"}, 403)
        if request.headers.get("content-type", "").split(";")[0] != "application/json":
            return JSONResponse({"detail": "JSON required"}, 415)
        if self.limited("login-global", 10):
            return JSONResponse({"detail": "Login rate limit; wait a minute"}, 429)
        try:
            data = await request.json()
            if data.get("logout"):
                self.sessions.revoke(request.cookies.get(COOKIE, ""))
                response = JSONResponse({"status": "SIGNED_OUT"})
                response.delete_cookie(COOKIE)
                return response
            username, password = data["username"], data["password"]
            if (
                not isinstance(username, str)
                or not isinstance(password, str)
                or len(username) > 80
                or len(password) > 200
            ):
                raise ValueError
            header = "Basic " + base64.b64encode((username + ":" + password).encode()).decode()
            identity = authenticate(header)
            if identity is None:
                return JSONResponse(
                    {"detail": "Invalid credentials or credentials not configured"}, 401
                )
            token = self.sessions.issue(identity)
            response = JSONResponse({"status": "SIGNED_IN", "role": identity[1]})
            response.set_cookie(
                COOKIE,
                token,
                max_age=3600,
                httponly=True,
                secure=os.getenv("CS6120_PUBLIC_DEMO") == "1",
                samesite="strict",
            )
            response.headers["Cache-Control"] = "no-store"
            return response
        except (ValueError, KeyError, TypeError, AttributeError):
            return JSONResponse({"detail": "Invalid login request"}, 400)
