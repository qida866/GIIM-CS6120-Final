# Event Intelligence Lab — initial repository audit

Audited November 30, 2026, from clean `feature/mcp-agent` at `35a553d877b6891bf28e66ae6942f598165d1ee4`. Implementation proceeds on new local `feature/event-intelligence-lab`; no merge or remote push authorized. Full tracked-file inventory inspected, including backend, frontend, migrations, scripts, independent agent/MCP packages, deployment, evaluation summaries and test suites. No AGENTS.md found in this workspace.

| Capability | Existing implementation | Verified status | Missing functionality | Required action |
|---|---|---|---|---|
| FastAPI / PostgreSQL / migrations | Existing routers, async sessions, six migration files | VERIFIED_WORKING | Pair-classification API | Add isolated router, no schema changes |
| Vanilla frontend | Existing briefing/search/detail interface | IMPLEMENTED_NOT_VERIFIED | Interactive article pair lab | Add `/event-lab` using existing assets conventions |
| BGE-M3 dense encoding | Sentence Transformers, normalization, async worker, cached CPU weights | VERIFIED_WORKING | Token/chunk metadata and model-identity enforcement for lab | Wrap existing encoder; actual tokenization and bounded chunking |
| Qdrant retrieval | Existing AsyncQdrant client, collection/schema checks | VERIFIED_WORKING | Pair retrieval, permitted text context, leakage controls | Reuse Qdrant service with dedicated versioned lab corpus collection |
| Ingestion / dedup / clustering / continuity | RSS/USGS, normalized publisher-scoped title hash, HDBSCAN, action/participant checks | VERIFIED_WORKING | None for core upgrade | Preserve existing code/data and regression tests |
| Existing LLM interface | `LLMClient.chat`, typed request/response, DeepSeek compatible endpoint | IMPLEMENTED_NOT_VERIFIED | Local provider, native JSON schema, metadata | Add explicit Ollama route preserving remote default |
| Agent/MCP | Read-only REST-backed tools; ADK Coordinator/Researcher/Writer/Verifier; strict ledger | IMPLEMENTED_NOT_VERIFIED | No changes required for core lab | Rerun independent suite; preserve historical live evidence |
| Self-hosted model | Not installed on host at audit | MISSING | Runtime/model and provider | Native Ollama with Qwen3; zero remote paid API budget |
| Pair classification | Existing story relationship review is pipeline-specific | PARTIALLY_IMPLEMENTED | Three public labels, pair UI, fair RAG comparison | Dedicated service rather than changing pipeline labels |
| Evaluation | Historic Phase 3 aggregates and synthetic fixtures; private corpus intentionally excluded | PARTIALLY_IMPLEMENTED | Three-way split-aware pair eval and resumable predictions | Authored smoke dataset, explicit provenance, import schema; no research accuracy claim |
| Deployment | Docker Compose API/DB/Qdrant, separate GCP branch not merged | PARTIALLY_IMPLEMENTED | Local inference configuration and lab initialization | Isolated local Compose overlay, native GPU instructions |
| CI | No `.github` workflow | MISSING | Automated hosted execution | Local reproducible checks first; do not imply CI exists |

Fresh backend baseline: **130 passed, 2 paid-provider tests deselected**, one existing warning, 3.75 seconds. Logs: private `.runs/event-lab-upgrade/baseline-backend.txt`. Agent baseline running; final result will be recorded in PROGRESS.md. Existing live Gemini evidence is historical, not rerun. No original data touched.

Hardware: macOS arm64, Apple M5 Pro, 48 GB unified memory, Metal supported; approximately 593 GiB free. Docker 29.4.1, arm64, approximately 8 GB VM memory. Native Ollama avoids putting the LLM alongside bge-m3 inside the constrained VM. Qwen3:8b Q4_K_M is approximately 5.2 GB per the official registry; 4b remains configurable. No dedicated CUDA device detected/required. `sysctl hw.memsize` was sandbox denied; the memory result came from filtered system_profiler output without device serial data.

Original 95→115 / 51→31 / 4→0 pair figures remain historical, not three-way Event Lab measurements. Existing code license is unchanged. Private publisher data must not be imported without appropriate rights. The lab starts with an explicitly authored corpus, stored separately from existing production collections.
