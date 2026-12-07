"""评估数据导入与跨划分泄漏检查。"""

from collections import Counter
import hashlib
import json
from pathlib import Path
from typing import Literal

from pydantic import Field

from .encoding import LabError, normalize
from .retrieval import near_duplicate
from .schemas import Article, Label, Strict


class LabeledPair(Strict):
    pair_id: str = Field(min_length=1, max_length=100)
    split: Literal["train", "validation", "test"]
    event_chain_ids: list[str] = Field(min_length=1, max_length=5)
    article_a: Article
    article_b: Article
    label: Label
    as_of: str
    provenance: str = Field(min_length=1, max_length=500)
    annotation_source: Literal["authored_synthetic", "human_reviewed", "automatic_candidate"] = (
        "authored_synthetic"
    )


def load_dataset(path: Path) -> tuple[list[LabeledPair], str]:
    raw = path.read_bytes()
    if len(raw) > 5_000_000:
        raise LabError("dataset_too_large")
    rows = [LabeledPair.model_validate_json(line) for line in raw.splitlines() if line.strip()]
    if not rows or len({r.pair_id for r in rows}) != len(rows):
        raise LabError("duplicate_or_empty_pair_ids")
    if any(r.annotation_source == "automatic_candidate" for r in rows):
        raise LabError("unreviewed_candidates_are_not_ground_truth")
    if len(rows) > 2000:
        raise LabError("dataset_limit_2000")
    # Character multiset overlap is an upper bound on SequenceMatcher matching
    # blocks. Cache normalization/counts once; every possible duplicate still
    # goes through the existing exact predicate (including substring matches).
    texts = {article.text for row in rows for article in (row.article_a, row.article_b)}
    normalized = {text: normalize(text).casefold() for text in texts}
    counts = {text: Counter(value) for text, value in normalized.items()}

    def possible_duplicate(x: str, y: str) -> bool:
        nx, ny = normalized[x], normalized[y]
        if nx == ny:
            return True
        if min(len(nx), len(ny)) < 30:
            return False
        if nx in ny or ny in nx:
            return True
        common = sum((counts[x] & counts[y]).values())
        return 20 * common >= 9 * (len(nx) + len(ny)) and near_duplicate(x, y)

    for i, a in enumerate(rows):
        for b in rows[i + 1 :]:
            if a.split == b.split:
                continue
            if set(a.event_chain_ids) & set(b.event_chain_ids):
                raise LabError("event_chain_split_leakage")
            if any(
                possible_duplicate(x.text, y.text)
                for x in (a.article_a, a.article_b)
                for y in (b.article_a, b.article_b)
            ):
                raise LabError("article_split_leakage")
    return rows, hashlib.sha256(raw).hexdigest()


def write_exclusive(path: Path, data: dict) -> None:
    with path.open("x") as stream:
        json.dump(data, stream, indent=2, ensure_ascii=False)
        stream.write("\n")
