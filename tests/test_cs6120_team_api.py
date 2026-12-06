"""团队接口使用隔离账本验证身份、盲审和裁决边界。"""

import base64
import hashlib
import json
from pathlib import Path
from typing import Any
import pytest
from src.cs6120.team_store import TeamStore
from tests.test_cs6120_team import prepared


async def test_team_api_roles_and_legacy_bypass(
    async_client: Any, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    store = prepared(tmp_path)
    salt = "cc" * 16
    password = "synthetic-test-password"
    auth = tmp_path / "auth.json"
    auth.write_text(
        json.dumps(
            {
                name: {
                    "role": role,
                    "salt": salt,
                    "hash": hashlib.pbkdf2_hmac(
                        "sha256", password.encode(), bytes.fromhex(salt), 200000
                    ).hex(),
                }
                for name, role in [
                    ("a", "reviewer"),
                    ("b", "reviewer"),
                    ("c", "owner"),
                    ("professor", "viewer"),
                ]
            }
        )
    )
    monkeypatch.setenv("CS6120_AUTH_FILE", str(auth))
    monkeypatch.setenv("CS6120_REVIEW_DB", str(store.path))

    def headers(user: str) -> dict:
        return {
            "Authorization": "Basic " + base64.b64encode((user + ":" + password).encode()).decode()
        }

    root = "/api/v1/cs6120/review"
    assert (await async_client.get(root + "/team")).status_code == 401
    assert (await async_client.get(root + "/team", headers=headers("professor"))).status_code == 403
    result = await async_client.get(root + "/team", headers=headers("a"))
    assert result.status_code == 200 and result.json()["blind"]
    pair = result.json()["rows"][0]["candidate"]["pair_id"]
    assert "suggested_label" not in result.text
    body = {"version": 0, "label": "UNSURE", "notes": "test only", "state": "draft"}
    assert (
        await async_client.post(root + "/team/vote/" + pair, headers=headers("a"), json=body)
    ).status_code == 200
    resumed = (await async_client.get(root + "/team", headers=headers("a"))).json()
    assert resumed["rows"][0]["notes"] == "test only"
    assert (
        await async_client.get(root + "/team/adjudication", headers=headers("a"))
    ).status_code == 403
    assert (
        await async_client.get(root + "/team/agreement", headers=headers("c"))
    ).status_code == 200
    assert (await async_client.get(root + "/pairs", headers=headers("a"))).status_code == 403
    assert (
        await async_client.post(
            root + "/pairs/" + pair,
            headers=headers("a"),
            json={"version": 0, "label": "SAME_EVENT", "state": "approved", "notes": ""},
        )
    ).status_code == 403
    assert (await async_client.get(root + "/export", headers=headers("a"))).json()["count"] == 0
    assert TeamStore(store.path).approved() == []
