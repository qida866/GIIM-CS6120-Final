"""教授入口身份、权限、请求边界及引用 URL 的回归。"""

import base64
import hashlib
import json
from pathlib import Path

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from src.cs6120.access import DemoAccess
from src.cs6120.urls import citation_url


@pytest.mark.parametrize(
    "url",
    [
        None,
        "",
        "javascript:alert(1)",
        "https://u:p@news.org/a",
        "https://127.0.0.1/a",
        "http://10.1.2.3/a",
        "https://localhost/a",
        "https://x.internal/a",
        "https://news.org/\nunsafe",
    ],
)
def test_reject_unsafe_citation(url: str | None) -> None:
    assert citation_url(url)["url"] is None


def test_valid_citation_does_not_claim_accessibility() -> None:
    assert citation_url("https://en.wikinews.org/wiki/Article") == {
        "status": "UNVERIFIED_ACCESSIBILITY",
        "url": "https://en.wikinews.org/wiki/Article",
    }


def auth_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> dict:
    salt = "ab" * 16
    path = tmp_path / "access.json"
    digest = hashlib.pbkdf2_hmac("sha256", b"test-only-password", bytes.fromhex(salt), 200000).hex()
    path.write_text(
        json.dumps(
            {
                "reader": {"salt": salt, "hash": digest, "role": "viewer"},
                "editor": {"salt": salt, "hash": digest, "role": "reviewer"},
            }
        )
    )
    monkeypatch.setenv("CS6120_AUTH_FILE", str(path))
    monkeypatch.setenv("CS6120_PUBLIC_DEMO", "1")
    return {
        u: {
            "Authorization": "Basic "
            + base64.b64encode((u + ":test-only-password").encode()).decode()
        }
        for u in ("reader", "editor")
    }


async def test_demo_auth_roles_origin_and_private_routes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    headers = auth_file(tmp_path, monkeypatch)
    app = FastAPI()

    @app.api_route("/{path:path}", methods=["GET", "POST"])
    async def route(path: str) -> dict:
        return {"ok": True}

    app.add_middleware(DemoAccess)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        assert (await c.get("/cs6120")).status_code == 303
        assert (await c.get("/cs6120", headers=headers["reader"])).status_code == 200
        assert (
            await c.get("/api/v1/ingestion/trigger", headers=headers["reader"])
        ).status_code == 404
        assert (
            await c.get("/api/v1/cs6120/review/pairs", headers=headers["reader"])
        ).status_code == 403
        assert (
            await c.get("/api/v1/cs6120/review/pairs", headers=headers["editor"])
        ).status_code == 200
        assert (
            await c.post(
                "/api/v1/cs6120/model-test",
                headers={**headers["reader"], "Origin": "https://evil.example"},
                json={},
            )
        ).status_code == 403
        for _ in range(6):
            assert (
                await c.post("/api/v1/cs6120/model-test", headers=headers["reader"], json={})
            ).status_code == 200
        assert (
            await c.post("/api/v1/cs6120/model-test", headers=headers["editor"], json={})
        ).status_code == 429


async def test_protected_probe_fails_closed_without_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("CS6120_AUTH_FILE", raising=False)
    monkeypatch.delenv("CS6120_PUBLIC_DEMO", raising=False)
    app = FastAPI()
    app.add_middleware(DemoAccess)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        assert (await c.post("/api/v1/cs6120/model-test", json={})).status_code == 401
        assert (await c.get("/api/v1/cs6120/review/pairs")).status_code == 401


def test_local_model_keep_alive_bound(monkeypatch: pytest.MonkeyPatch) -> None:
    from src.llm.ollama import OllamaClient

    monkeypatch.setenv("OLLAMA_KEEP_ALIVE_SECONDS", "601")
    with pytest.raises(ValueError, match="KEEP_ALIVE"):
        OllamaClient()


async def test_browser_session_is_secure_and_revocable(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    auth_file(tmp_path, monkeypatch)
    app = FastAPI()

    @app.get("/cs6120")
    async def protected() -> dict:
        return {"ok": True}

    app.add_middleware(DemoAccess)
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="https://course.example.org"
    ) as c:
        response = await c.post(
            "/api/v1/cs6120/session", json={"username": "editor", "password": "test-only-password"}
        )
        assert response.status_code == 200
        cookie = response.headers["set-cookie"]
        assert "HttpOnly" in cookie and "Secure" in cookie and "SameSite=strict" in cookie
        assert "test-only-password" not in response.text + cookie
        assert (await c.get("/cs6120")).status_code == 200
        (tmp_path / "access.json").write_text("{}")
        assert (await c.get("/cs6120")).status_code == 303
        assert (
            await c.post(
                "/api/v1/cs6120/session",
                json={"username": "editor", "password": "test-only-password"},
            )
        ).status_code == 401


async def test_health_probe_and_maintenance_do_not_start_inference(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("CS6120_PUBLIC_DEMO", "1")
    monkeypatch.setenv("CS6120_MAINTENANCE", "1")
    app = FastAPI()

    @app.get("/api/v1/health")
    async def health() -> dict:
        return {"status": "ok"}

    app.add_middleware(DemoAccess)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        assert (await c.get("/api/v1/health")).status_code == 200
        assert (await c.post("/api/v1/cs6120/analyses", json={})).status_code == 503
        assert (
            await c.post(
                "/api/v1/cs6120/session", headers={"Origin": "https://attacker.example"}, json={}
            )
        ).status_code == 403
