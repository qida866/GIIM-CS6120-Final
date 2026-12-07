"""Recover the frozen study via authenticated loopback; never modify inference code.

Transport-only continuation of cs6120_grading_evaluate. GET retries are bounded;
ambiguous POSTs are never repeated automatically. All attempts stay private.
"""

import argparse
import base64
from datetime import datetime, timezone
import http.client
import json
import os
from pathlib import Path
import time
from urllib.parse import urlsplit

from scripts import cs6120_grading_evaluate as original


class APIError(RuntimeError):
    def __init__(self, status):
        self.status = status
        super().__init__(f"API HTTP {status}")


def journal(path, event, **fields):
    with path.open("a") as stream:
        stream.write(json.dumps({"at": datetime.now(timezone.utc).isoformat(),
                                 "event": event, **fields}) + "\n")
        stream.flush()
        os.fsync(stream.fileno())


class Client:
    def __init__(self, endpoint, origin, credentials, log):
        parsed = urlsplit(endpoint)
        if (parsed.scheme != "http" or parsed.hostname != "127.0.0.1"
                or parsed.username or parsed.password or parsed.path not in {"", "/"}
                or parsed.query or parsed.fragment):
            raise ValueError("Transport must be explicit IPv4 loopback HTTP")
        public = urlsplit(origin)
        if (public.scheme != "https" or not public.hostname or public.username
                or public.password or public.path not in {"", "/"}
                or public.query or public.fragment):
            raise ValueError("Origin must be the configured public HTTPS origin")
        fields = dict(line.split(":", 1) for line in credentials.read_text().splitlines()
                      if ":" in line)
        auth = base64.b64encode((fields["Username"].strip() + ":"
                                + fields["Password"].strip()).encode()).decode()
        self.headers = {"Authorization": "Basic " + auth, "Origin": origin.rstrip("/"),
                        "Content-Type": "application/json"}
        self.host, self.port, self.log = parsed.hostname, parsed.port or 80, log
        self.connection = None

    def close(self):
        if self.connection:
            self.connection.close()
        self.connection = None

    def __call__(self, route, body=None):
        method = "GET" if body is None else "POST"
        for attempt in range(3 if method == "GET" else 1):
            try:
                if self.connection is None:
                    self.connection = http.client.HTTPConnection(self.host, self.port, timeout=10)
                self.connection.request(method, "/api/v1/cs6120/" + route,
                                        json.dumps(body) if body is not None else None,
                                        self.headers)
                response = self.connection.getresponse()
                raw = response.read()
                if response.status >= 400:
                    raise APIError(response.status)
                return json.loads(raw)
            except (OSError, http.client.HTTPException, APIError) as exc:
                self.close()
                retry = method == "GET" and attempt < 2 and (
                    not isinstance(exc, APIError) or exc.status in {502, 503, 504})
                journal(self.log, "transport_error", method=method, route=route,
                        error=type(exc).__name__, status=getattr(exc, "status", None),
                        attempt=attempt + 1, will_retry=retry)
                if not retry:
                    raise
                time.sleep(2 ** attempt)


def validate_saved(rows, saved):
    seen = {(r["pair_id"], r["mode"]) for r in saved}
    expected = {(r["pair_id"], m) for r in rows for m in original.MODES}
    labels = {r["pair_id"]: r["label"] for r in rows}
    if (len(seen) != len(saved) or not seen <= expected
            or any(r["label"] != labels.get(r["pair_id"]) for r in saved)):
        raise ValueError("Duplicate, unknown or relabeled predictions")
    if any(((r["pair_id"], original.MODES[0]) in seen)
           != ((r["pair_id"], original.MODES[1]) in seen) for r in rows):
        raise ValueError("Partial pair append needs manual evidence recovery")
    return seen


def validate_protocol(status, config, manifest):
    settings = status["ollama"]["configuration"]
    checks = {
        "context_length": "context", "max_output_tokens": "max_output_tokens",
        "temperature": "temperature", "seed": "seed",
        "keep_alive_seconds": "keep_alive_seconds", "prefill_batch_size": "prefill_batch_size",
    }
    if (status["ollama"]["active_model"] != config["model"]
            or status["evaluation_protocol"]["code_sha256"] != config["code_sha256"]
            or status["evaluation_protocol"]["corpus_sha256"] != config["corpus_sha256"]
            or manifest["dataset_sha256"] != config["dataset_sha256"]
            or manifest["corpus_sha256"] != config["corpus_sha256"]
            or any(settings[value] != config[key] for key, value in checks.items())
            or original.digest(Path(original.__file__)) != config["source_sha256"]
            or config["modes"] != original.MODES or config["top_k"] != 3
            or config["context_budget"] != 2048 or config["include_undated"] is not True):
        raise ValueError("Frozen model, corpus, dataset or inference configuration changed")


def result_from_job(record, config):
    if record["status"] == "RUNNING":
        raise ValueError("Cannot record an unfinished job")
    if record["status"] != "COMPLETED":
        failed = {"status": "ERROR", "prediction": None,
                  "error": record.get("error", "API_JOB_FAILED"), "timing": {}}
        return {"without_rag": failed, "with_rag": failed}
    result = record["result"]
    for key in ["without_rag", "with_rag"]:
        value = result[key]
        if value["status"] == "SUCCESS" and value.get("model_digest") != config["model"]["digest"]:
            raise ValueError("Result model digest changed")
    return result


def submit_available(client, row, inflight, log, stop_timestamp):
    """Only a definite 429 permits another POST. Never retry ambiguous writes."""
    for attempt in range(7):
        if time.time() + 360 >= stop_timestamp or (inflight.parent / "STOP").exists():
            return None
        with inflight.open("x") as stream:
            json.dump({"pair_id": row["pair_id"], "job_id": None}, stream)
            stream.flush()
            os.fsync(stream.fileno())
        try:
            return client("analyses", {"operation": "compare", "pair": original.public_pair(row)})
        except APIError as exc:
            if exc.status != 429:
                raise
            journal(log, "busy_not_admitted", pair_id=row["pair_id"], attempt=attempt + 1)
            inflight.unlink()
            if attempt < 6:
                time.sleep(10)
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ["frozen", "output", "credential-file"]:
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--origin", required=True)
    parser.add_argument("--endpoint", default="http://127.0.0.1:18005")
    parser.add_argument("--stop-at", required=True)
    parser.add_argument("--execute-approved-evaluation", action="store_true")
    args = parser.parse_args()
    stop = datetime.fromisoformat(args.stop_at)
    if stop.tzinfo is None:
        parser.error("Stop time requires timezone")
    rows, manifest = original.dataset(args.frozen)
    output = args.output
    if output.is_symlink():
        raise ValueError("Output symlink forbidden")
    config = json.loads((output / "evaluation_config.json").read_text())["configuration"]
    predictions = output / "predictions.jsonl"
    saved = [json.loads(line) for line in predictions.read_text().splitlines()]
    seen = validate_saved(rows, saved)
    if not args.execute_approved_evaluation:
        print(json.dumps({"status": "PLAN_ONLY", "remaining_pairs": len(rows) - len(seen)//2,
                          "transport": "loopback", "cooldown_seconds": 0, "concurrency": 1}))
        return
    log = output / "transport-attempts.jsonl"
    client = Client(args.endpoint, args.origin, args.credential_file, log)
    lock, inflight = output / ".running", output / "inflight.json"
    with lock.open("x") as stream:
        stream.write(str(os.getpid()))
    try:
        validate_protocol(client("status"), config, manifest)
        journal(log, "resume", saved_pairs=len(seen)//2, runner_sha256=original.digest(Path(__file__)),
                original_runner_sha256=config["source_sha256"], cooldown_seconds=0,
                concurrency=1, transport="persistent authenticated loopback",
                stop_at=stop.isoformat(), predictions_prefix_sha256=original.digest(predictions))
        for row in rows:
            if (row["pair_id"], original.MODES[0]) in seen:
                continue
            if (output / "STOP").exists() or time.time() + 360 >= stop.timestamp():
                break
            validate_protocol(client("status"), config, manifest)
            started = time.monotonic()
            if inflight.exists():
                pending = json.loads(inflight.read_text())
                if pending["pair_id"] != row["pair_id"] or not pending.get("job_id"):
                    raise ValueError("Ambiguous submission or mismatched pending pair: investigate")
                try:
                    record = client("analyses/" + pending["job_id"])
                except APIError as exc:
                    if exc.status != 404:
                        raise
                    # Expired output is not a prediction; retain attempt, then rerun unrecorded pair.
                    journal(log, "expired_unrecorded_job", **pending,
                            reason="HTTP 404 after API retention; outcome unknown, no selection on quality")
                    inflight.rename(output / ("expired-" + pending["job_id"] + ".json"))
            if not inflight.exists():
                job = submit_available(client, row, inflight, log, stop.timestamp())
                if job is None:
                    print("PAUSED: admission busy or deadline; no inference admitted", flush=True)
                    break
                pending = {"pair_id": row["pair_id"], "job_id": job["job_id"]}
                temporary = output / "inflight.tmp"
                with temporary.open("w") as stream:
                    json.dump(pending, stream)
                    stream.flush()
                    os.fsync(stream.fileno())
                temporary.replace(inflight)
                journal(log, "submitted", **pending)
                record = {"status": "RUNNING"}
            deadline = time.monotonic() + 320
            while record["status"] == "RUNNING":
                if time.monotonic() > deadline:
                    raise TimeoutError("Polling deadline reached; preserve pending job")
                time.sleep(1)
                record = client("analyses/" + pending["job_id"])
            result = result_from_job(record, config)
            original.append_pair(predictions, row, result)
            journal(log, "recorded", **pending, wall_seconds=time.monotonic()-started,
                    statuses={k: v["status"] for k, v in result.items() if k in {"without_rag", "with_rag"}})
            inflight.unlink()
            seen.update((row["pair_id"], mode) for mode in original.MODES)
            print(f"Recorded {len(seen)//2}/{len(rows)} pairs", flush=True)
        journal(log, "round_finished", recorded_pairs=len(seen)//2)
    finally:
        client.close()
        lock.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
