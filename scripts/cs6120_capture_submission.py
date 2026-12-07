"""Capture public aggregate evaluation evidence, excluding article text and reviewer data."""

import argparse
from collections import Counter
from datetime import datetime, timezone
import json
from pathlib import Path
import ssl
import urllib.parse
import urllib.request


def sanitize(data: dict, origin: str) -> dict:
    parsed = urllib.parse.urlsplit(origin)
    if (
        parsed.scheme != "https"
        or parsed.username
        or parsed.password
        or parsed.path not in ("", "/")
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError("Expected a credential-free HTTPS origin")
    keys = (
        "paired_completed",
        "recorded_predictions",
        "expected_predictions",
        "not_recorded",
        "completion_status",
        "differences",
    )
    safe = {k: data[k] for k in keys}
    safe["snapshot_at"] = datetime.now(timezone.utc).isoformat()
    safe["public_origin"] = origin.rstrip("/")
    mode_keys = (
        "count",
        "accuracy",
        "macro_f1",
        "macro_precision",
        "macro_recall",
        "completed",
        "failed",
        "per_class",
        "confusion_matrix",
        "invalid_response_rate",
        "inference_ms",
        "retrieval_ms",
        "total_ms",
        "failure_categories",
    )
    safe["modes"] = {
        name: {key: mode[key] for key in mode_keys if key in mode}
        for name, mode in data["modes"].items()
    }
    cfg = data["provenance"]["configuration"]
    safe["provenance"] = {
        "created_at": data["provenance"]["created_at"],
        "configuration": {
            k: cfg[k]
            for k in (
                "dataset_sha256",
                "corpus_sha256",
                "code_sha256",
                "context_length",
                "max_output_tokens",
                "temperature",
                "seed",
                "keep_alive_seconds",
                "prefill_batch_size",
                "top_k",
                "include_undated",
                "mode_order",
                "limitations",
            )
            if k in cfg
        },
    }
    safe["provenance"]["configuration"]["model"] = {k: cfg["model"][k] for k in ("name", "digest")}
    safe["paired_outcomes"] = dict(Counter(p["category"] for p in data["paired_cases"]))
    safe["paired_cases"] = []
    examples = Counter()
    for pair in data["paired_cases"]:
        category = pair["category"]
        if examples[category] >= 3:
            continue
        examples[category] += 1
        safe["paired_cases"].append(
            {k: pair[k] for k in ("pair_id", "category", "label")}
            | {
                mode: {k: pair[mode].get(k) for k in ("status", "prediction")}
                for mode in ("without_rag", "with_rag")
            }
        )
    return safe


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--origin", required=True)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    parsed = urllib.parse.urlsplit(a.origin)
    if (
        parsed.scheme != "https"
        or parsed.username
        or parsed.password
        or parsed.path not in ("", "/")
        or parsed.query
        or parsed.fragment
    ):
        p.error("Expected a credential-free HTTPS origin")
    ca = "/etc/ssl/cert.pem" if Path("/etc/ssl/cert.pem").exists() else None
    with urllib.request.urlopen(
        a.origin.rstrip("/") + "/api/v1/cs6120/evaluation",
        context=ssl.create_default_context(cafile=ca),
        timeout=30,
    ) as response:
        result = sanitize(json.load(response), a.origin)
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(result, indent=2))
    print(
        f"Captured {result['paired_completed']}/368 paired records; text and reviewer identities excluded"
    )
