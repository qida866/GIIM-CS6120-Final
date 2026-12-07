"""复核导出转换与覆盖核验；不生成标签、不允许候选混入真值。"""

import argparse
from collections import Counter
import json
from pathlib import Path

from src.event_lab.dataset import load_dataset
from src.event_lab.schemas import Label
from scripts.cs6120_development import quarantine


def convert(source: Path, output: Path, corpus_path: Path) -> dict:
    data = json.loads(source.read_text())
    rows = data["pairs"]
    if not rows or any(
        r.get("annotation_source") != "human_reviewed"
        or not r.get("reviewer")
        or not r.get("reviewed_at")
        for r in rows
    ):
        raise ValueError("Only explicitly approved human-reviewed pairs can be imported")
    keep = {
        "pair_id",
        "split",
        "event_chain_ids",
        "article_a",
        "article_b",
        "as_of",
        "provenance",
        "annotation_source",
    }
    converted = [
        {**{k: v for k, v in r.items() if k in keep}, "label": Label(r["ground_truth_label"]).value}
        for r in rows
    ]
    converted, development = quarantine(converted)
    # 临时文件先验证跨划分泄漏，成功后才保留正式导出。
    temporary = output.with_suffix(".validating.jsonl")
    with temporary.open("x") as stream:
        for row in converted:
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")
    try:
        _, digest = load_dataset(temporary)
        if output.exists():
            raise ValueError("Output exists; do not overwrite evaluation evidence")
        temporary.rename(output)
    except Exception:
        temporary.unlink(missing_ok=True)
        raise
    corpus_ids = {json.loads(line)["article_id"] for line in corpus_path.read_text().splitlines()}
    return {
        "pairs": len(rows),
        "source_splits": dict(Counter(r["split"] for r in rows)),
        "splits": dict(Counter(r["split"] for r in converted)),
        "development_quarantine": development,
        "dataset_sha256": digest,
        "annotation_source": "human_reviewed",
        "labels": dict(Counter(r["label"] for r in converted)),
        "language_pairs": dict(
            Counter(r["article_a"]["language"] + "-" + r["article_b"]["language"] for r in rows)
        ),
        "input_articles_in_retrieval_corpus": len(
            {a["article_id"] for r in rows for a in (r["article_a"], r["article_b"])} & corpus_ids
        ),
        "leakage_policy": "Input IDs and near-duplicate excerpts excluded at query time. Other translations/related reports may remain; evaluate this overlap separately.",
        "review_limitation": "Inspect the frozen SQLite independent votes, adjudications and agreement report; approval count alone is not agreement.",
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--corpus", type=Path, required=True)
    a = p.parse_args()
    print(json.dumps(convert(a.source, a.output, a.corpus), indent=2))
