"""读取已记录的预测并汇总；不执行推理，不把历史烟测冒充新实验。"""

from datetime import datetime, timezone
import json
from pathlib import Path
from statistics import mean, median

from src.event_lab.metrics import summarize


def measured(rows: list[dict]) -> dict:
    result = summarize(rows)
    result["macro_precision"] = (
        mean(v["precision"] for v in result["per_class"].values()) if rows else None
    )
    result["macro_recall"] = (
        mean(v["recall"] for v in result["per_class"].values()) if rows else None
    )
    for field in ("inference_ms", "retrieval_ms", "total_ms"):
        values = [
            r["result"]["timing"][field]
            for r in rows
            if r["result"].get("timing", {}).get(field) is not None
        ]
        result[field] = {
            "mean": mean(values) if values else None,
            "median": median(values) if values else None,
            "measurements": len(values),
        }
    result["completed"] = sum(r["result"].get("status") == "SUCCESS" for r in rows)
    result["failed"] = len(rows) - result["completed"]
    return result


def evaluation(path: Path) -> dict:
    config = json.loads((path / "evaluation_config.json").read_text())
    raw = path / "predictions.jsonl"
    rows = (
        [json.loads(line) for line in raw.read_text().splitlines()]
        if raw.exists()
        else json.loads((path / "predictions.json").read_text())
        if (path / "predictions.json").exists()
        else []
    )
    keys = [(r["pair_id"], r["mode"]) for r in rows]
    if len(set(keys)) != len(keys):
        raise ValueError("Duplicate evaluation rows")
    modes = sorted({r["mode"] for r in rows})
    paired = []
    for key in sorted({r["pair_id"] for r in rows}):
        pair = {r["mode"]: r for r in rows if r["pair_id"] == key}
        a, b = pair.get("LLM_WITHOUT_RAG"), pair.get("LLM_WITH_RAG")
        if a is None or b is None:
            continue
        if a["label"] != b["label"]:
            raise ValueError("Inconsistent paired ground truth")

        def correct(r: dict) -> bool:
            return (
                r["result"].get("status") == "SUCCESS"
                and r["result"].get("prediction") == r["label"]
            )

        ac, bc = correct(a), correct(b)
        paired.append(
            {
                "pair_id": key,
                "category": "both_correct"
                if ac and bc
                else "rag_regression"
                if ac
                else "rag_correction"
                if bc
                else "both_incorrect",
                "label": a["label"],
                "without_rag": a["result"],
                "with_rag": b["result"],
            }
        )
    expected = config.get("configuration", {}).get("expected_predictions")
    return {
        "status": "RECORDED_RESULTS",
        "loaded_at": datetime.now(timezone.utc).isoformat(),
        "provenance": config,
        "recorded_predictions": len(rows),
        "distinct_pairs": len({r["pair_id"] for r in rows}),
        "expected_predictions": expected,
        "not_recorded": max(0, expected - len(rows)) if expected is not None else None,
        "skipped": 0,
        "skipped_note": "Runner never skips failures; unrecorded count requires an expected-size manifest.",
        "modes": {m: measured([r for r in rows if r["mode"] == m]) for m in modes},
        "paired_cases": paired,
    }
