# CS6120 initial gap analysis — December 4, 2026

This is the pre-change audit. The existing uncommitted Event Intelligence Lab work on `feature/event-intelligence-lab` is preserved. Prior test results are historical, not a new test run: 190 backend passed (2 paid tests deselected), 175 Agent/MCP passed. Current implementation and reports were inspected alongside live databases and vectors; no original data was mutated.

| Requirement | Initial status | Evidence / gap | Action |
|---|---|---|---|
| 10,000 real multilingual indexed articles | PARTIALLY_IMPLEMENTED | Original `news`: 3,994 rows/URLs, 3,989 content hashes; Qdrant 3,983 unique article IDs and valid 1024-dimensional vectors. Lab DB: zero news rows, six synthetic vectors. | Licensed backfill into isolated lab database; resumable BGE indexing; exact vector/metadata audit. |
| Corpus/evaluation separation | PARTIALLY_IMPLEMENTED | `event_lab/dataset.py` checks splits and near duplicates; 15 authored pairs only, nine train/six test. | Explicit annotation provenance, review import and overlap diagnostics. Human annotations remain an external prerequisite. |
| Local Qwen and BGE | IMPLEMENTED_BUT_NOT_VERIFIED | Existing `llm/ollama.py`, `event_lab/encoding.py`; historical real inference. Services currently running. | Fresh controlled real inference and retrieval; report memory limits. |
| Realistic retrieval | PARTIALLY_IMPLEMENTED | `retrieval.py` loads max 500 documents/2 MB and initializes all points at once. | Bounded manifest and batched resumable indexing, preserving smoke fixtures and collection identity. |
| Clickable original citations | PARTIALLY_IMPLEMENTED | Existing frontend creates HTTP(S) links, but synthetic corpus has none and missing/invalid state is hidden. | Safe explicit link status, provenance and tests; verify real URL. |
| External access | MISSING | Lab bound to localhost:18005, no authenticated professor entry. | Fail-closed authenticated demo boundary and same-origin HTTPS deployment recipe; external login/device verification requires user setup. |
| Protected model verification | MISSING | Model catalog endpoints exist; no dedicated controlled test action or demo access boundary. | Protected fixed-prompt inference with shared concurrency gate, quotas and safe status. |
| Corpus dashboard | MISSING | No corpus route or exact unique-article accounting UI. | Verified database/vector reports plus UI and refresh procedure. |
| Evaluation dashboard | MISSING | Real historical 18 predictions in `docs/upgrade/evidence`; no UI. | Display measured metrics, provenance and errors; never call six synthetic test pairs a research benchmark. |
| Professor navigation | MISSING | Only Event Lab linked from old briefing UI. | Add `/cs6120`, `/corpus`, `/evaluation`, `/system-status`. |
| Meaningful 300–500-pair comparison | BLOCKED | No independently human-reviewed three-way dataset located. Prior no-RAG 5/6, RAG 4/6 is smoke evidence only. | Import validation and review candidates; full run only with verified labels and compute. |

Raw read-only initial counts are retained privately under `.runs/cs6120/*-audit.json`. Original sources span ten languages; publication timestamps span 2014–2026 but 779 rows have non-verified time quality. Legacy counts are not a licensing clearance. Existing publisher content will not be republished to satisfy the corpus target.

## Implementation order

1. Verify licensed multilingual source; preserve original URLs, missing date status, attribution and deduplication; import through existing News model into isolated lab DB.
2. Reuse BGE-M3, Qdrant, classification and validation; stream batches, deterministic IDs and resumable indexing without deleting collections.
3. Add read-only statistics/status/evaluation APIs, fixed model test and authenticated demo middleware. Keep raw infrastructure private.
4. Add professor pages, explicit safe citations and actual report rendering.
5. Run new and existing tests, actual corpus verification, bounded real inference and browser flow; preserve failures.
6. Finish deployment, dataset, evaluation, architecture, demo, traceability and acceptance reports. External access and human labeling must be reported honestly if blocked.

The API keeps `UNRELATED_EVENT` for compatibility; the course spelling `UNRELATED_EVENTS` is an input alias with the same semantics. No architecture replacement, paid calls, push, merge or destructive data operation is planned.
