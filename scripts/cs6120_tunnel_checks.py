"""临时隧道的配置及匿名访问边界检查。"""

import json
from pathlib import Path
import re
import subprocess
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
PRIVATE = ROOT / ".runs/cs6120"
OVERRIDE = PRIVATE / "override.json"
BASE = "http://127.0.0.1:18005"
ORIGIN_PATTERN = r"https://[a-z0-9]+(?:-[a-z0-9]+)*\.trycloudflare\.com"


def allowed_emails(plan: dict) -> list[str]:
    emails = plan.get("allowed_emails", [])
    if (
        not isinstance(emails, list)
        or not emails
        or any(
            not isinstance(email, str)
            or not re.fullmatch(
                r"[A-Za-z0-9.!#$%&'+/=?^_`{|}~-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", email
            )
            for email in emails
        )
    ):
        raise ValueError("Provide exact allowed email addresses in the private access plan")
    return list(dict.fromkeys(emails))


def set_origin(config: dict, origin: str) -> dict:
    if origin != "https://pending.invalid" and not re.fullmatch(ORIGIN_PATTERN, origin):
        raise ValueError("Invalid temporary HTTPS origin")
    result = json.loads(json.dumps(config))
    env = result["services"]["api"]["environment"]
    if not env.get("CS6120_AUTH_FILE"):
        raise ValueError("Application authentication file must be configured")
    env.update(CS6120_PUBLIC_DEMO="1", CS6120_PUBLIC_ORIGIN=origin)
    # 公开模式保护详细 readiness；Docker 只读取最小存活信息。
    result["services"]["api"]["healthcheck"] = {
        "test": [
            "CMD",
            "python",
            "-c",
            "import urllib.request; urllib.request.urlopen('http://localhost:8000/api/v1/health',timeout=3)",
        ]
    }
    return result


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args: object, **kwargs: object) -> None:
        return None


def protection_check() -> list[dict]:
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    checks = [
        ("/cs6120", "GET", 303),
        ("/event-lab", "GET", 303),
        ("/api/v1/cs6120/status", "GET", 401),
        ("/api/v1/cs6120/review/pairs", "GET", 401),
        ("/api/v1/cs6120/model-test", "POST", 401),
        ("/api/v1/cs6120/analyses", "POST", 401),
        ("/api/tags", "GET", 401),
        ("/api/v1/health", "GET", 200),
    ]
    records = []
    for path, method, expected in checks:
        request = urllib.request.Request(BASE + path, method=method)
        try:
            with opener.open(request, timeout=10) as response:
                status = response.status
        except urllib.error.HTTPError as exc:
            status = exc.code
        records.append({"path": path, "method": method, "status": status})
        if status != expected:
            raise RuntimeError(f"Protection check failed: {path} returned {status}")
    return records


def preflight() -> tuple[Path, list[str], bytes]:
    binary = PRIVATE / "tools/cloudflared"
    help_text = subprocess.check_output([str(binary), "tunnel", "--help"], text=True)
    if "--allowed-mail" not in help_text:
        raise RuntimeError("Install an official cloudflared version supporting --allowed-mail")
    plan = json.loads((PRIVATE / "cloudflare-access-plan.json").read_text())
    emails = [] if plan.get("authentication") == "application" else allowed_emails(plan)
    users = json.loads((PRIVATE / "access.json").read_text())
    if not users or any(not value.get("hash") for value in users.values()):
        raise ValueError("Create private application accounts before starting a tunnel")
    original = OVERRIDE.read_bytes()
    set_origin(json.loads(original), "https://pending.invalid")
    inspected = json.loads(
        subprocess.check_output(
            [
                "docker",
                "inspect",
                "giim-event-lab-api-1",
                "giim-event-lab-postgres-1",
                "giim-event-lab-qdrant-1",
                "giim-event-lab-ollama-1",
            ]
        )
    )
    for item in inspected:
        bindings = item["HostConfig"].get("PortBindings") or {}
        expected = {"8000/tcp": [{"HostIp": "127.0.0.1", "HostPort": "18005"}]}
        if bindings != (expected if item["Name"].endswith("-api-1") else {}):
            raise RuntimeError("Unexpected host port publication; review before exposure")
    return binary, emails, original
