"""Explicit public capability list. Private records and arbitrary API routes stay protected."""

import re

PUBLIC_PAGES = {"/cs6120", "/event-lab", "/corpus", "/evaluation", "/system-status"}
PUBLIC_READS = {
    "/api/v1/cs6120/corpus",
    "/api/v1/cs6120/progress",
    "/api/v1/cs6120/evaluation",
    "/api/v1/cs6120/status",
    "/api/v1/cs6120/examples",
    "/api/v1/cs6120/evaluation/export",
    "/api/v1/event-lab/health",
    "/api/v1/event-lab/models",
    "/api/v1/event-lab/examples",
}
PUBLIC_POSTS = {"/api/v1/cs6120/analyses", "/api/v1/cs6120/model-test"} | {
    "/api/v1/event-lab/" + action for action in ["encode", "retrieve", "classify", "compare"]
}


def public_route(path: str, method: str) -> bool:
    if method in {"GET", "HEAD"}:
        return (
            path in PUBLIC_PAGES | PUBLIC_READS
            or path.startswith("/assets/")
            or bool(re.fullmatch(r"/api/v1/cs6120/analyses/[0-9a-f-]{36}(?:/export)?", path))
        )
    return method == "POST" and path in PUBLIC_POSTS
