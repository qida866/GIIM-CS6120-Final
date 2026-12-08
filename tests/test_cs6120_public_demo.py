"""Anonymous grading capability and aggregate-only progress regression tests."""

import json
import sqlite3

import pytest
from fastapi import FastAPI, Request
from httpx import ASGITransport, AsyncClient
from src.cs6120.access import DemoAccess
from src.cs6120.progress import annotation_progress
from src.cs6120.public_demo import public_route
from src.cs6120.team_store import TeamStore
import base64
import hashlib


def auth_file(tmp_path, monkeypatch):
    salt = "ab" * 16
    digest = hashlib.pbkdf2_hmac("sha256", b"test-only-password", bytes.fromhex(salt), 200000).hex()
    path = tmp_path / "access.json"
    path.write_text(
        json.dumps(
            {
                u: {"salt": salt, "hash": digest, "role": role}
                for u, role in [("reader", "viewer"), ("editor", "reviewer")]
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


async def test_public_routes_do_not_grant_annotation_or_admin_access(tmp_path, monkeypatch):
    headers = auth_file(tmp_path, monkeypatch)
    monkeypatch.setenv("CS6120_ANONYMOUS_DEMO", "1")
    app = FastAPI()
    calls = []

    @app.api_route("/{path:path}", methods=["GET", "POST", "DELETE"])
    async def endpoint(path: str, request: Request):
        calls.append(path)
        return {
            "owner": getattr(request.state, "cs6120_user", None),
            "role": getattr(request.state, "cs6120_role", None),
        }

    app.add_middleware(DemoAccess)
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="https://course.test"
    ) as visitor:
        for path in [
            "/cs6120",
            "/event-lab",
            "/corpus",
            "/evaluation",
            "/system-status",
            "/api/v1/cs6120/progress",
        ]:
            response = await visitor.get(path)
            assert response.status_code == 200 and response.json()["role"] == "public"
        owner = response.json()["owner"]
        assert owner.startswith("anonymous:")
        for path in [
            "/api/v1/cs6120/review/pairs",
            "/api/v1/cs6120/review/team/agreement",
            "/api/v1/ingestion/trigger",
            "/api/v1/cs6120/admin",
            "/docs",
        ]:
            assert (await visitor.get(path)).status_code == 401
            assert (await visitor.post(path, json={})).status_code == 401
        assert (await visitor.get("/annotation")).status_code == 303
        assert not any("review" in p or "admin" in p for p in calls)
        assert (await visitor.post("/api/v1/cs6120/analyses", json={})).json()["owner"] == owner
        assert (await visitor.post("/api/v1/cs6120/model-test", json={})).status_code == 200
        assert (
            await visitor.post(
                "/api/v1/cs6120/model-test", json={}, headers={"Origin": "https://evil.test"}
            )
        ).status_code == 403
        assert (
            await visitor.get("/api/v1/cs6120/review/pairs", headers=headers["editor"])
        ).status_code == 200
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="https://course.test"
    ) as second:
        r = await second.get("/cs6120")
        assert r.json()["owner"] != owner
        assert "Secure" in r.headers["set-cookie"] and "HttpOnly" in r.headers["set-cookie"]


async def test_body_bound_and_global_inference_cap(tmp_path, monkeypatch):
    auth_file(tmp_path, monkeypatch)
    monkeypatch.setenv("CS6120_ANONYMOUS_DEMO", "1")
    app = FastAPI()

    @app.post("/api/v1/cs6120/model-test")
    async def inference():
        return {"status": "SUCCESS"}

    app.add_middleware(DemoAccess)
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="https://course.test"
    ) as client:

        async def chunks():
            yield b"x" * 40000
            yield b"x" * 40000

        assert (await client.post("/api/v1/cs6120/model-test", content=chunks())).status_code == 413
        for _ in range(6):
            client.cookies.clear()
            assert (await client.post("/api/v1/cs6120/model-test", json={})).status_code == 200
        client.cookies.clear()
        assert (await client.post("/api/v1/cs6120/model-test", json={})).status_code == 429


@pytest.mark.parametrize(
    "path",
    [
        "/annotation",
        "/api/v1/cs6120/review",
        "/api/v1/cs6120/review/team/vote/1",
        "/api/v1/ingestion/trigger",
        "/api/v1/cs6120/admin",
    ],
)
def test_allowlist_does_not_expand_to_sensitive_routes(path):
    assert not public_route(path, "GET") and not public_route(path, "POST")


def test_live_progress_distinguishes_submitted_approved_rejected_and_disagreement(tmp_path):
    path = tmp_path / "review.sqlite3"
    store = TeamStore(path)
    with store.connect() as db:
        for pair, state, label, reviewer, stamp in [
            ("a", "approved", "SAME_EVENT", "private-owner", "2026-12-07"),
            ("b", "rejected", "UNRELATED_EVENT", "private-owner", "2026-12-07"),
            ("c", "pending", None, None, None),
        ]:
            db.execute(
                "INSERT INTO pairs(id,data,state,label,reviewer,reviewed_at) VALUES (?,?,?,?,?,?)",
                (pair, "{}", state, label, reviewer, stamp),
            )
        for pair, user, label in [
            ("a", "private-a", "SAME_EVENT"),
            ("b", "private-b", "UNRELATED_EVENT"),
            ("c", "private-a", "SAME_EVENT"),
            ("c", "private-b", "FOLLOW_UP_EVENT"),
        ]:
            db.execute("INSERT INTO assignments VALUES (?,?,?)", (pair, user, "batch"))
            db.execute(
                "INSERT INTO votes VALUES (?,?,?,?,?,?,?)",
                (pair, user, label, "PRIVATE NOTE", "submitted", 1, "now"),
            )
        db.execute("INSERT INTO adjudications VALUES (?,?,?)", ("a", 1, "{}"))
        db.execute("INSERT INTO adjudications VALUES (?,?,?)", ("b", 1, "{}"))
    before = path.read_bytes()
    p = annotation_progress(path)
    assert p["completed_reviewer_assignments"] == 4
    assert p["human_approved_pairs"] == p["rejected_pairs"] == p["pending_pairs"] == 1
    assert p["double_reviewed_pairs"] == p["unresolved_disagreements"] == 1
    assert p["completion_percentage"] == 33.33 and not p["all_pairs_human_approved"]
    assert "private-" not in json.dumps(p) and "PRIVATE NOTE" not in json.dumps(p)
    assert path.read_bytes() == before


def test_progress_missing_database_does_not_create_one(tmp_path):
    with pytest.raises(sqlite3.OperationalError):
        annotation_progress(tmp_path / "missing.db")
    assert not (tmp_path / "missing.db").exists()


async def test_outer_middleware_bounds_slow_body(monkeypatch):
    import asyncio
    import src.core.security as security

    monkeypatch.setattr(security, "REQUEST_BODY_TIMEOUT", 0.01)
    app = FastAPI()

    @app.post("/test")
    async def route():
        pytest.fail("Incomplete body reached handler")

    app.add_middleware(security.PublicLimits)

    async def slow_body():
        yield b"{"
        await asyncio.sleep(0.1)
        yield b"}"

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        assert (await c.post("/test", content=slow_body())).status_code == 408


def test_public_corpus_counts_preserve_legacy_ledger_without_schema_writes(tmp_path):
    from src.cs6120.progress import annotation_state_counts

    path = tmp_path / "legacy.sqlite3"
    with sqlite3.connect(path) as db:
        db.execute("CREATE TABLE pairs(state TEXT)")
        db.execute("INSERT INTO pairs VALUES ('approved')")
    before = path.read_bytes()
    assert annotation_state_counts(path) == {"approved": 1}
    assert path.read_bytes() == before


@pytest.mark.parametrize("anonymous", ["1", "0"])
async def test_fresh_install_without_accounts_keeps_sensitive_routes_closed(
    tmp_path, monkeypatch, anonymous
):
    """Course defaults permit visitors, never an implicit reviewer/admin account."""
    monkeypatch.setenv("CS6120_PUBLIC_DEMO", "1")
    monkeypatch.setenv("CS6120_ANONYMOUS_DEMO", anonymous)
    missing = tmp_path / "not-created-access.json"
    monkeypatch.setenv("CS6120_AUTH_FILE", str(missing))
    app = FastAPI()

    @app.api_route("/{path:path}", methods=["GET", "POST"])
    async def endpoint(path: str):
        return {"status": "ok"}

    app.add_middleware(DemoAccess)
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="https://course.test"
    ) as visitor:
        for path in ["/cs6120", "/event-lab", "/corpus", "/evaluation", "/system-status"]:
            assert (await visitor.get(path)).status_code == (200 if anonymous == "1" else 303)
        assert (await visitor.get("/annotation")).status_code == 303
        for path in [
            "/api/v1/cs6120/review/pairs",
            "/api/v1/cs6120/admin",
            "/api/v1/ingestion/trigger",
        ]:
            assert (await visitor.get(path)).status_code == 401
            assert (await visitor.post(path, json={})).status_code == 401
    assert not missing.exists()
