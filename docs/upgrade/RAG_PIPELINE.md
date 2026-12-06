# Retrieval and grounded context

The lab uses the existing Qdrant client/service with a separate `event_lab_<encoder hash>_<corpus hash>` collection. Original `news` collections and databases are untouched. Initialize only a new collection; existing collections are never deleted or overwritten.

`evaluation/event_lab/corpus.jsonl` contains six explicitly authored fictional reports. Import requires unique article IDs, title/text/language, timezone-aware publication date, source, permission (`authored_synthetic`, `licensed`, `public_domain`), provenance and event-chain ID. Source URL is optional; synthetic fixtures use null rather than fabricated publisher links. Operators are responsible for actual rights and correctness of metadata.

Two real cosine searches retrieve up to 50 candidates each. Filters enforce observation cutoff, optional lower date, language/source and encoder identity. Merge scores by article, exclude input IDs and normalized/near-identical input text, remove redundant excerpts, sort deterministically, then choose Top-K (1/3/5). Best chunk per article prevents one long article monopolizing context. Score threshold defaults to 0.25 and is configurable in the API.

The context builder serializes complete evidence items with IDs, source, date, rank, score and excerpts, retaining only items fitting the UTF-8 byte budget. This conservatively bounds tokens for the configured Qwen byte-fallback tokenizer; exact context token count is left null. Whole prompt + schema + output + overhead has a second provider-side bound. Inputs and retrieved reports are separate JSON fields under an explicit untrusted-data system instruction. Labels and chain IDs are excluded from context.

## Failure behavior

Missing collection → EMPTY_CORPUS; connection/timeout/incompatibility → UNAVAILABLE; no matching candidate → NO_EVIDENCE; no full item fits → BUDGET_EXCEEDED. Missing/unavailable/over-budget RAG does not become a silent non-RAG success. NO_EVIDENCE may classify the two supplied articles with an explicit warning and empty citations. Runtime retrieval deadline is 15 seconds.

Generation schema constrains cited IDs to actual supplied evidence (or zero citations without evidence). Post-generation validation independently rejects unknown/duplicate IDs and quotes absent from their excerpt. The response returns validated citations and marks semantic claim verification NOT_PERFORMED. Correct references alone do not prove that every generated assertion is supported. Conflicting evidence is attributed by instructions and shown for human review; no separate semantic fact-checker was added to this lab.

## Leakage limits

Event-chain-disjoint dataset splits, cross-split near-text exclusion, training-only baseline fitting, exact/near input exclusion and cutoff dates reduce leakage. They cannot detect every paraphrase or cross-lingual duplicate. Related event documents are intentionally available for RAG, but their test labels never enter context. The cutoff controls available evidence at observation time; it is not necessarily the event's first publication time. Independent annotation, source-rights review, stronger semantic duplicate checks and audited temporal splits are prerequisites for research claims.

Corpus initialization is bounded to 500 documents / 2 MB. An interrupted creation can leave a partial collection; initialization will refuse to overwrite it. Preserve that evidence and use a reviewed new corpus version. This is a small controlled lab, not a replacement ingestion system.
