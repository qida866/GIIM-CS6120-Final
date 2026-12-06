"""候选排序只提供检索启发，不声称标题重合等于后续事件。"""

from collections import Counter, defaultdict
from datetime import datetime
from itertools import combinations
import math
import re

STOP = set(
    "after with from over news says first more year that into will killed dead death dies people world wins announces calls reports report least against about amid following before during under".split()
)


def followup_candidates(
    english: dict[str, dict | None], excluded: set[str]
) -> list[tuple[str, str]]:
    """至少两个内容词重合，按罕见词加权排序；日期仅用于英文锚点。"""
    docs = {key: doc for key, doc in english.items() if doc and key not in excluded}
    terms = {
        key: set(re.findall(r"[a-z]{4,}", doc["title"].lower())) - STOP for key, doc in docs.items()
    }
    frequencies = Counter(term for words in terms.values() for term in words)
    index: dict[str, list[str]] = defaultdict(list)
    for key, words in terms.items():
        for term in words:
            index[term].append(key)
    possible = Counter(pair for keys in index.values() for pair in combinations(sorted(keys), 2))
    dates = {key: datetime.fromisoformat(doc["published_at"]) for key, doc in docs.items()}
    ranked = []
    for (a, b), overlap in possible.items():
        if overlap < 2:
            continue
        a, b = sorted((a, b), key=lambda key: (dates[key], key))
        days = (dates[b] - dates[a]).days
        if not 1 <= days <= 90:
            continue
        shared = terms[a] & terms[b]
        score = sum(math.log((1 + len(docs)) / (1 + frequencies[word])) for word in shared)
        ranked.append((score, overlap, -days, a, b))
    return [(a, b) for _, _, _, a, b in sorted(ranked, reverse=True)]
