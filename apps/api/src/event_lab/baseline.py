"""仅训练集选择阈值的可复现一维嵌入基线。"""

import hashlib
import json
import os
from pathlib import Path

from .encoding import LabError
from .schemas import Label


def classify_score(score: float, low: float, high: float) -> Label:
    return (
        Label.UNRELATED_EVENT
        if score < low
        else Label.FOLLOW_UP_EVENT
        if score < high
        else Label.SAME_EVENT
    )


def fit(rows: list[dict], fingerprint: str, dataset_hash: str) -> dict:
    if (
        not rows
        or any(r["split"] != "train" for r in rows)
        or {r["label"] for r in rows} != {x.value for x in Label}
    ):
        raise LabError("baseline_requires_training_examples_of_all_classes")
    values = sorted({float(r["similarity"]) for r in rows})
    cuts = [-1.001] + [(a + b) / 2 for a, b in zip(values, values[1:])] + [1.001]
    choices = [
        (sum(classify_score(r["similarity"], lo, hi).value == r["label"] for r in rows), lo, hi)
        for lo in cuts
        for hi in cuts
        if lo < hi
    ]
    correct, low, high = max(choices)
    return {
        "low": low,
        "high": high,
        "encoder_fingerprint": fingerprint,
        "dataset_hash": dataset_hash,
        "fit_split": "train",
        "training_count": len(rows),
        "training_correct": correct,
        "rule": "unrelated below low; follow-up below high; otherwise same",
    }


def predict(score: float, fingerprint: str) -> tuple[Label, str]:
    path = os.getenv("EVENT_LAB_BASELINE_PATH", "")
    if not path or not Path(path).is_file():
        raise LabError("embedding_baseline_not_fitted_run_evaluation_fit")
    raw = Path(path).read_bytes()
    data = json.loads(raw)
    if data["encoder_fingerprint"] != fingerprint or data["fit_split"] != "train":
        raise LabError("baseline_embedding_identity_mismatch")
    return classify_score(score, data["low"], data["high"]), hashlib.sha256(raw).hexdigest()
