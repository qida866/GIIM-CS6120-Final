"""临时隧道必须限制邮箱、原点及未认证请求。"""

import json
from pathlib import Path

import pytest

from scripts.cs6120_tunnel_checks import allowed_emails, protection_check, set_origin


def test_tunnel_requires_exact_emails_and_auth() -> None:
    for emails in ([], ["*@example.org"], ["a@example.org\n--url"], "a@example.org"):
        with pytest.raises(ValueError):
            allowed_emails({"allowed_emails": emails})
    assert allowed_emails({"allowed_emails": ["a@example.org"]}) == ["a@example.org"]
    with pytest.raises(ValueError):
        set_origin({"services": {"api": {"environment": {}}}}, "https://pending.invalid")


def test_tunnel_origin_is_exact_and_preserves_original() -> None:
    original = {"services": {"api": {"environment": {"CS6120_AUTH_FILE": "/private/auth"}}}}
    for origin in (
        "http://x.trycloudflare.com",
        "https://x.trycloudflare.com.evil.org",
        "https://x.trycloudflare.com/path",
    ):
        with pytest.raises(ValueError):
            set_origin(original, origin)
    changed = set_origin(original, "https://test-demo.trycloudflare.com")
    assert changed["services"]["api"]["environment"]["CS6120_PUBLIC_DEMO"] == "1"
    assert "/api/v1/health" in changed["services"]["api"]["healthcheck"]["test"][-1]
    assert "healthcheck" not in original["services"]["api"]
    assert "CS6120_PUBLIC_DEMO" not in original["services"]["api"]["environment"]


def test_tunnel_refuses_unprotected_application(monkeypatch: pytest.MonkeyPatch) -> None:
    class Response:
        status = 200

        def __enter__(self) -> "Response":
            return self

        def __exit__(self, *args: object) -> None:
            pass

    class Opener:
        def open(self, *args: object, **kwargs: object) -> Response:
            return Response()

    monkeypatch.setattr("urllib.request.build_opener", lambda *args: Opener())
    with pytest.raises(RuntimeError, match="Protection check failed"):
        protection_check()


def test_tunnel_closes_before_restoring_local_mode(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from scripts import cs6120_quick_tunnel as runner

    original = {"services": {"api": {"environment": {"CS6120_AUTH_FILE": "/private/auth"}}}}
    raw = json.dumps(original).encode()
    override = tmp_path / "override.json"
    override.write_bytes(raw)
    (tmp_path / "acceptance").mkdir()
    actions = []
    monkeypatch.setattr(runner, "PRIVATE", tmp_path)
    monkeypatch.setattr(runner, "OVERRIDE", override)
    monkeypatch.setattr(runner, "preflight", lambda: (Path("cloudflared"), ["a@example.org"], raw))
    monkeypatch.setattr(runner, "protection_check", lambda: [])
    monkeypatch.setattr(runner.os, "umask", lambda value: 0)

    def restart(log: object) -> None:
        config = json.loads(override.read_text())
        actions.append(config["services"]["api"]["environment"].get("CS6120_PUBLIC_DEMO", "local"))

    class Connector:
        stopped = False

        def __init__(self, *args: object, **kwargs: object) -> None:
            (tmp_path / "quick-tunnel-active/run.log").write_text(
                "https://test-demo.trycloudflare.com"
            )
            actions.append("start")

        def poll(self) -> int | None:
            return 0 if self.stopped else None

        def terminate(self) -> None:
            self.stopped = True
            actions.append("stop")

        def wait(self, timeout: int | None = None) -> int:
            if not self.stopped:
                raise RuntimeError("simulated connector failure")
            return 0

    monkeypatch.setattr(runner, "restart", restart)
    monkeypatch.setattr(runner.subprocess, "Popen", Connector)
    with pytest.raises(RuntimeError, match="simulated connector failure"):
        runner.run(start=True, verify=False)
    assert actions == ["1", "start", "1", "stop", "local"]
    assert override.read_bytes() == raw
