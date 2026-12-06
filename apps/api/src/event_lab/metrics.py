"""失败保留在分母中的三类评估指标。"""

import math
from statistics import mean, median
from collections import Counter

from .schemas import Label


def summarize(rows: list[dict]) -> dict:
    labels = [label.value for label in Label]
    matrix = {label: {p: 0 for p in labels + ["INVALID"]} for label in labels}
    for row in rows:
        result = row["result"]
        pred = result.get("prediction") if result.get("status") == "SUCCESS" else None
        matrix[row["label"]][pred if pred in labels else "INVALID"] += 1
    per = {}
    for label in labels:
        tp = matrix[label][label]
        predicted = sum(matrix[actual][label] for actual in labels)
        support = sum(matrix[label].values())
        precision = tp / predicted if predicted else 0
        recall = tp / support if support else 0
        per[label] = {
            "precision": precision,
            "recall": recall,
            "f1": 2 * precision * recall / (precision + recall) if precision + recall else 0,
            "support": support,
        }
    n = len(rows)
    latencies = sorted(
        r["result"]["timing"]["total_ms"]
        for r in rows
        if r["result"].get("timing", {}).get("total_ms") is not None
    )
    measured = len(latencies)
    retrieval = [r for r in rows if r["mode"] == "LLM_WITH_RAG"]
    return {
        "count": n,
        "accuracy": sum(matrix[entry][entry] for entry in labels) / n if n else None,
        "macro_f1": sum(per[entry]["f1"] for entry in labels) / 3 if n else None,
        "macro_precision": sum(per[entry]["precision"] for entry in labels) / 3 if n else None,
        "macro_recall": sum(per[entry]["recall"] for entry in labels) / 3 if n else None,
        "completed": sum(r["result"].get("status") == "SUCCESS" for r in rows),
        "failed": sum(r["result"].get("status") != "SUCCESS" for r in rows),
        "skipped": 0,
        "inference_latency_ms": latency(rows, "inference_ms"),
        "retrieval_latency_ms": latency(rows, "retrieval_ms"),
        "per_class": per,
        "confusion_matrix": matrix,
        "invalid_response_rate": sum(matrix[entry]["INVALID"] for entry in labels) / n
        if n
        else None,
        "retrieval_success_rate": sum(
            r["result"].get("retrieval_status") == "SUCCESS" for r in retrieval
        )
        / len(retrieval)
        if retrieval
        else None,
        "p50_total_ms": latencies[max(0, math.ceil(measured * 0.5) - 1)] if measured else None,
        "p95_total_ms": latencies[max(0, math.ceil(measured * 0.95) - 1)] if measured else None,
        "latency_measurements": measured,
        "failure_categories": dict(
            Counter(
                r["result"].get("error") for r in rows if r["result"].get("status") != "SUCCESS"
            )
        ),
        "retrieval_relevance_metrics": None,
    }


def latency(rows: list[dict], field: str) -> dict:
    values = [
        r["result"]["timing"][field]
        for r in rows
        if r["result"].get("timing", {}).get(field) is not None
    ]
    return {
        "mean": mean(values) if values else None,
        "median": median(values) if values else None,
        "measurements": len(values),
    }
