# Professor requirement traceability

Verification date: December 1, 2026 UTC. This matrix concerns the additive Event Lab, not a claim of production readiness or independent research accuracy.

| Requirement | Implementation and interface | Tests/evidence | Status and limit |
|---|---|---|---|
| End-to-end deployment | `compose.event-lab*.yml`, existing FastAPI/Postgres/Qdrant, `/event-lab` | Fresh lab volumes/migrations; browser API→BGE→Qdrant→Ollama→validator→UI | PASS locally; existing cached dependencies reused; no cloud/public deployment |
| Open foundation model | `llm/ollama.py`, Qwen3-4B Q4_K_M, catalog and structured chat | Real direct generation and bilingual browser comparison; provider fault tests | PASS CPU; native 8B/Metal BLOCKED |
| Natural language encoding | `event_lab/encoding.py`, `/encode` | Actual BGE snapshot, 1024 dimensions, 16/20 bilingual tokenizer counts; chunk/vector/cache tests | PASS EN/ZH; not a language-wide quality benchmark |
| Dense embeddings as LLM context | `retrieval.py`, `/retrieve`, service prompt | Actual vector search, bounded attributed excerpts, with/without-RAG comparison | PASS mechanics; relevance/entailment not independently labeled |
| Self-hosting | Ollama CPU service, no cloud fallback, paid keys blank | Digest/usage/timing and runtime logs, model connection tests | PASS; $0 paid API, local compute still has resource cost |
| Thin interactive UI | `frontend/event-lab.*`, same-origin API | User-selected bilingual fixture, live predictions, citations and latency visible | PARTIAL: core flow passed; JSON download automation had an in-app browser event timeout, so file-save completion remains unverified |
| Reproducible quantitative study | training-only baseline, `scripts/event_lab*.py`, authored fixture schema | Frozen settings/hashes, append-only predictions, error analysis and resume regression | PARTIAL: functional evaluation passed; meaningful research performance BLOCKED on permitted independent labels |

Detailed results, failures, commands and final status are in [FINAL_IMPLEMENTATION_REPORT.md](FINAL_IMPLEMENTATION_REPORT.md). [The live demo guide](LIVE_DEMO_GUIDE.md) identifies concrete demonstrations and limitations. Tests distinguish mocked provider behavior, actual database/vector services, real local generation and browser interaction. No historical Gemini result is relabeled as a new Ollama verification.
