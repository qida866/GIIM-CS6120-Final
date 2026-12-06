"""生成约五百条明确未人工复核的候选对；不把跨语言链接当成人工真值。"""

import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import random

from src.cs6120.review_store import ReviewStore
from src.cs6120.candidate_matching import followup_candidates


def candidates(documents: list[dict], count: int = 500) -> list[dict]:
    groups = defaultdict(list)
    for d in documents:
        groups[d["event_chain_id"]].append(d)
    rng = random.Random(6120)
    keys = sorted(groups)
    rng.shuffle(keys)
    used, pairs = set(), []

    def cross(group: str) -> bool:
        return len({d["language"] for d in groups[group]}) > 1

    def add(a: dict, b: dict, label: str, reason: str) -> None:
        chains = sorted({a["event_chain_id"], b["event_chain_id"]})
        used.update(chains)
        pair_id = hashlib.sha256((a["article_id"] + b["article_id"]).encode()).hexdigest()[:24]

        def article(d: dict) -> dict:
            return {k: d[k] for k in ("article_id", "text", "title", "language", "published_at")}

        pairs.append(
            {
                "pair_id": pair_id,
                "article_a": article(a),
                "article_b": article(b),
                "source_urls": [a["source_url"], b["source_url"]],
                "suggested_label": label,
                "annotation_source": "automatic_candidate",
                "suggestion_reason": reason,
                "event_chain_ids": chains,
                "split": "validation" if int(pair_id[:4], 16) % 4 == 0 else "test",
                "as_of": "2023-12-31T23:59:59Z",
            }
        )

    n_same = (count + 2) // 3
    for key in keys:
        group = sorted(groups[key], key=lambda d: (d["language"] != "en", d["article_id"]))
        if not cross(key):
            continue
        a = group[0]
        b = next(d for d in group if d["language"] != a["language"])
        add(
            a,
            b,
            "SAME_EVENT",
            "Cross-language Wikinews link; provisional, requires human event-identity review.",
        )
        if len(pairs) == n_same:
            break
    english = {
        k: next((d for d in groups[k] if d["language"] == "en" and d["published_at"]), None)
        for k in keys
    }

    n_follow = (count + 1) // 3
    for key, other in followup_candidates(english, used):
        if key in used or other in used:
            continue
        a = english[key]
        b = next((d for d in groups[other] if d["language"] != "en"), english[other])
        add(
            a,
            b,
            "FOLLOW_UP_EVENT",
            "Different linked-page groups, at least two shared English title content terms, rarity-weighted ranking and 1–90 day anchor gap. Topic similarity is NOT proof of follow-up; correct or reject manually. Non-English dates are not inferred from English anchors.",
        )
        if len(pairs) == n_same + n_follow:
            break
    if len(pairs) != n_same + n_follow:
        raise ValueError("Not enough follow-up candidates; do not substitute another class")
    remaining = [k for k in keys if k not in used]
    while len(pairs) < count and len(remaining) >= 2:
        akey, bkey = remaining.pop(), remaining.pop()
        a = groups[akey][0]
        b = next((d for d in groups[bkey] if d["language"] != a["language"]), groups[bkey][0])
        add(
            a,
            b,
            "UNRELATED_EVENT",
            "Seeded random distinct linked-page groups; may still be related, requires human review.",
        )
    if len(pairs) != count:
        raise ValueError("Not enough distinct event groups for requested candidate set")
    return pairs


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--review-db", type=Path, required=True)
    args = parser.parse_args()
    docs = [json.loads(line) for line in args.corpus.read_text().splitlines()]
    rows = candidates(docs)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x") as stream:
        for row in rows:
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")
    print("Imported candidates:", ReviewStore(args.review_db).import_rows(rows))
    print(
        "Cross-lingual:",
        sum(r["article_a"]["language"] != r["article_b"]["language"] for r in rows),
    )
    print("Human-reviewed: 0 (new candidate set)")
