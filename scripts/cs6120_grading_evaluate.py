"""Approved-only serial evaluation through the existing API gate; never stops services.

Default is a dry run. Private inputs/outputs must remain outside Git.
"""

import argparse
import base64
from datetime import datetime, timezone
import hashlib
import http.cookiejar
import json
import os
from pathlib import Path
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request

MODES = ["LLM_WITHOUT_RAG", "LLM_WITH_RAG"]


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dataset(frozen: Path) -> tuple[list[dict], dict]:
    manifest = json.loads((frozen / "manifest.json").read_text())
    source = frozen / "reviewed.jsonl"
    if manifest["status"] != "READY" or manifest["dataset_sha256"] != digest(source):
        raise ValueError("Frozen human-reviewed dataset changed or is not ready")
    rows = [json.loads(line) for line in source.read_text().splitlines() if line]
    if any(r["annotation_source"] != "human_reviewed" for r in rows):
        raise ValueError("Only human-approved labels are permitted")
    return [r for r in rows if r["split"] == "test"], manifest


def public_pair(row: dict) -> dict:
    # Ground truth, annotation text and event-chain IDs never reach the model.
    return {k: row[k] for k in ("article_a", "article_b", "as_of")} | {
        "model": "qwen3:4b",
        "top_k": 3,
        "context_budget": 2048,
        "include_undated": True,
    }


def append_pair(path: Path, row: dict, result: dict) -> None:
    records = []
    for mode, key in zip(MODES, ["without_rag", "with_rag"]):
        records.append(
            {
                "pair_id": row["pair_id"],
                "mode": mode,
                "label": row["label"],
                "language_pair": row["article_a"]["language"] + "-" + row["article_b"]["language"],
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "result": result[key],
            }
        )
    # One append/fsync for both modes. A partial interrupted append fails closed on resume.
    with path.open("a") as f:
        f.write("".join(json.dumps(record, ensure_ascii=False) + "\n" for record in records))
        f.flush()
        os.fsync(f.fileno())


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--frozen", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--url", required=True)
    p.add_argument("--credential-file", type=Path)
    p.add_argument(
        "--stop-at", required=True, help="ISO timestamp with timezone; reserve time for grading"
    )
    p.add_argument("--cooldown", type=float, default=10)
    p.add_argument("--max-pairs", type=int)
    p.add_argument("--execute-approved-evaluation", action="store_true")
    a = p.parse_args()
    rows, manifest = dataset(a.frozen)
    stop = datetime.fromisoformat(a.stop_at)
    if stop.tzinfo is None or a.cooldown < 5 or (a.max_pairs is not None and a.max_pairs < 1):
        p.error("Timezone, cooldown >= 5 seconds and positive pair cap are required")
    plan = {
        "status": "PLAN_ONLY",
        "test_pairs": len(rows),
        "predictions": 2 * len(rows),
        "stop_at": stop.isoformat(),
        "cooldown_seconds": a.cooldown,
        "dataset_sha256": manifest["dataset_sha256"],
        "policy": "serial compare jobs through the live shared gate; no service restart; no AI label changes",
    }
    if not a.execute_approved_evaluation:
        print(json.dumps(plan, indent=2))
        return
    parsed = urllib.parse.urlsplit(a.url)
    if (
        parsed.scheme != "https"
        or parsed.username
        or parsed.password
        or parsed.query
        or parsed.fragment
        or parsed.path not in {"", "/"}
    ):
        p.error("Use the exact HTTPS origin without credentials or path")
    if stop.timestamp() - time.time() < 360:
        p.error("Not enough time before the approved stop")
    headers = {"Content-Type": "application/json", "Origin": a.url.rstrip("/")}
    if a.credential_file:
        fields = dict(
            line.split(":", 1) for line in a.credential_file.read_text().splitlines() if ":" in line
        )
        headers["Authorization"] = (
            "Basic "
            + base64.b64encode(
                (fields["Username"].strip() + ":" + fields["Password"].strip()).encode()
            ).decode()
        )
    ca = "/etc/ssl/cert.pem" if Path("/etc/ssl/cert.pem").exists() else None
    client = urllib.request.build_opener(
        urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()),
        urllib.request.HTTPSHandler(context=ssl.create_default_context(cafile=ca)),
    )

    def api(route: str, body=None):
        request = urllib.request.Request(
            a.url.rstrip("/") + "/api/v1/cs6120/" + route,
            data=json.dumps(body).encode() if body is not None else None,
            headers=headers,
        )
        with client.open(request, timeout=30) as response:
            return json.load(response)

    a.output.mkdir(parents=True, exist_ok=True, mode=0o700)
    if a.output.is_symlink():
        raise ValueError("Output symlink is forbidden")
    lock = a.output / ".running"
    with lock.open("x") as f:
        f.write(str(os.getpid()))
    try:
        if (a.output / "inflight.json").exists():
            raise ValueError(
                "Previous job may still be running; recover its evidence before resuming"
            )
        status = api("status")
        model = status["ollama"]["active_model"]
        if model["name"] != "qwen3:4b" or status["ollama"]["configuration"]["temperature"] != 0:
            raise ValueError("Unexpected live model/settings")
        corpus = api("corpus")
        protocol = status["evaluation_protocol"]
        if protocol["corpus_sha256"] != manifest["corpus_sha256"]:
            raise ValueError("Actual serving corpus does not match the frozen dataset")
        config = {
            "dataset_sha256": manifest["dataset_sha256"],
            "corpus_sha256": manifest["corpus_sha256"],
            "model": model,
            "modes": MODES,
            "split": "test",
            "top_k": 3,
            "include_undated": True,
            "annotation_sources": ["human_reviewed"],
            "expected_predictions": len(rows) * 2,
            "temperature": 0,
            "context_length": status["ollama"]["configuration"]["context"],
            "max_output_tokens": status["ollama"]["configuration"]["max_output_tokens"],
            "seed": 42,
            "keep_alive_seconds": status["ollama"]["configuration"].get("keep_alive_seconds"),
            "prefill_batch_size": status["ollama"]["configuration"].get("prefill_batch_size"),
            "mode_order": "fixed non-RAG then RAG; warm-cache/order effects are a limitation",
            "source_sha256": digest(Path(__file__)),
            "code_sha256": protocol["code_sha256"],
            "context_budget": 2048,
            "corpus_scan_at": corpus.get("verified_at"),
            "limitations": "Human-approved held-out pairs; developer-visible examples quarantined. Input IDs/near-duplicate text excluded; other translations can remain. Unknown-date retrieval is explicitly enabled. Fixed mode order and shared-host contention confound latency. Citation validity is not factual truth.",
        }
        cfgpath = a.output / "evaluation_config.json"
        if cfgpath.exists():
            if json.loads(cfgpath.read_text())["configuration"] != config:
                raise ValueError("Frozen API model/configuration changed; refuse resume")
        else:
            with cfgpath.open("x") as f:
                json.dump(
                    {"created_at": datetime.now(timezone.utc).isoformat(), "configuration": config},
                    f,
                    indent=2,
                )
        predictions = a.output / "predictions.jsonl"
        previous = (
            [json.loads(line) for line in predictions.read_text().splitlines()]
            if predictions.exists()
            else []
        )
        seen = {(r["pair_id"], r["mode"]) for r in previous}
        expected = {(r["pair_id"], mode) for r in rows for mode in MODES}
        if len(seen) != len(previous) or not seen <= expected:
            raise ValueError("Duplicate/unknown saved predictions")
        if any(
            ((r["pair_id"], MODES[0]) in seen) != ((r["pair_id"], MODES[1]) in seen) for r in rows
        ):
            raise ValueError(
                "Interrupted partial pair; preserve file and investigate before resume"
            )
        completed = 0
        for row in rows:
            if (row["pair_id"], MODES[0]) in seen:
                continue
            if (
                (a.output / "STOP").exists()
                or time.time() + 360 >= stop.timestamp()
                or (a.max_pairs is not None and completed >= a.max_pairs)
            ):
                break
            current = api("status")
            if (
                current["ollama"]["active_model"] != model
                or current["ollama"]["configuration"] != status["ollama"]["configuration"]
                or current["evaluation_protocol"] != protocol
            ):
                raise ValueError("Live model/settings changed; stop before next pair")
            try:
                job = api("analyses", {"operation": "compare", "pair": public_pair(row)})
            except urllib.error.HTTPError as e:
                if e.code == 429:
                    # Keep the row pending; exit cleanly so the operator can resume after public traffic.
                    print("PAUSED: live API busy/rate-limited; no prediction recorded.", flush=True)
                    break
                raise
            running = a.output / "inflight.json"
            with running.open("x") as f:
                json.dump({"pair_id": row["pair_id"], "job_id": job["job_id"]}, f)
            deadline = time.monotonic() + 320
            while True:
                time.sleep(2)
                record = api("analyses/" + job["job_id"])
                if record["status"] != "RUNNING":
                    break
                if time.monotonic() > deadline:
                    raise TimeoutError("Job polling limit reached; retain inflight record")
            if record["status"] != "COMPLETED":
                failed = {
                    "status": "ERROR",
                    "prediction": None,
                    "error": record.get("error", "API_JOB_FAILED"),
                    "timing": {},
                }
                result = {"without_rag": failed, "with_rag": failed}
            else:
                result = record["result"]
                if any(
                    r.get("status") == "SUCCESS" and r.get("model_digest") != model["digest"]
                    for r in [result["without_rag"], result["with_rag"]]
                ):
                    raise ValueError("Result model changed; do not score against frozen run")
            append_pair(predictions, row, result)
            running.unlink()
            completed += 1
            print(
                "Recorded pair",
                row["pair_id"],
                "with both outcomes; labels not sent to API.",
                flush=True,
            )
            time.sleep(a.cooldown)
        print(
            "Round finished. Recorded results remain private; resume the same command/configuration."
        )
    finally:
        lock.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
