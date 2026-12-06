# Event Intelligence Lab — changed files

Inventory relative to base commit `35a553d877b6891bf28e66ae6942f598165d1ee4` on `feature/event-intelligence-lab`. All changes remain local and uncommitted. No files were deleted. Private runtime configuration, credentials, model weights, logs and original raw runs under `.runs/` are excluded. Reviewed evidence below contains authored fictional examples only.

55 new files; 8 modified files.

| File | Change | Purpose |
|---|---|---|
| `.env.example` | Modified | Placeholder-only local provider configuration. |
| `.gitignore` | Modified | Exclude runtime outputs while allowing authored evaluation fixtures. |
| `README.md` | Modified | Document the additive lab, verified results and usage links. |
| `apps/api/src/core/lifespan.py` | Modified | Close the local lab provider during application shutdown. |
| `apps/api/src/event_lab/__init__.py` | New | Declare the additive Event Lab package. |
| `apps/api/src/event_lab/api.py` | New | Typed API endpoints, admission control and request deadlines. |
| `apps/api/src/event_lab/baseline.py` | New | Training-only scalar similarity baseline and identity checks. |
| `apps/api/src/event_lab/dataset.py` | New | Validate pair splits, IDs and leakage boundaries. |
| `apps/api/src/event_lab/encoding.py` | New | Reuse BGE-M3 with chunking, normalization and real encoding metadata. |
| `apps/api/src/event_lab/metrics.py` | New | Failure-inclusive metrics, confusion matrices and measured latency. |
| `apps/api/src/event_lab/retrieval.py` | New | Versioned Qdrant indexing, filters, deduplication and bounded context. |
| `apps/api/src/event_lab/schemas.py` | New | Validated input, evidence and classification contracts. |
| `apps/api/src/event_lab/service.py` | New | Three-way classification, comparison and deterministic citation checks. |
| `apps/api/src/llm/client.py` | Modified | Select the local provider explicitly while retaining existing behavior. |
| `apps/api/src/llm/ollama.py` | New | Local-only structured generation, model identity, retries and safe errors. |
| `apps/api/src/llm/schema.py` | Modified | Add structured-output, provider, usage and timing metadata. |
| `apps/api/src/main.py` | Modified | Register the lab API and frontend route. |
| `compose.event-lab.cpu.yml` | New | Bounded Ollama CPU deployment with prompt cache disabled. |
| `compose.event-lab.yml` | New | Isolated local API, Postgres and Qdrant deployment. |
| `docs/upgrade/ACADEMIC_PROJECT_SUMMARY.md` | New | Academic framing, existing/new contributions and measured outcomes. |
| `docs/upgrade/ARCHITECTURE.md` | New | Diagram and description of the implemented data flow. |
| `docs/upgrade/END_TO_END_DEPLOYMENT.md` | New | Configuration, initialization, startup and evaluation commands. |
| `docs/upgrade/EVENT_CLASSIFICATION.md` | New | Label definitions, baseline, structured output and validation boundaries. |
| `docs/upgrade/FILES_CHANGED.md` | New | Complete new/modified file inventory for this upgrade. |
| `docs/upgrade/FINAL_IMPLEMENTATION_REPORT.md` | New | Final evidence-based outcome, tests, failures and limitations. |
| `docs/upgrade/IMPLEMENTATION_PLAN.md` | New | Initial implementation sequence, decisions and acceptance criteria. |
| `docs/upgrade/LIVE_DEMO_GUIDE.md` | New | Reproducible local presentation with actual observed examples. |
| `docs/upgrade/LOCAL_LLM_DEPLOYMENT.md` | New | Model/runtime setup, licenses, hardware and CPU fallback. |
| `docs/upgrade/NLP_ENCODING_AND_EMBEDDINGS.md` | New | Encoding methodology and actual multilingual vector measurements. |
| `docs/upgrade/PROFESSOR_REQUIREMENTS.md` | New | Requirement-to-implementation evidence and acceptance status. |
| `docs/upgrade/PROGRESS.md` | New | Historical progress and final continuation checkpoint. |
| `docs/upgrade/RAG_PIPELINE.md` | New | Actual retrieval, context construction and leakage protections. |
| `docs/upgrade/REPOSITORY_AUDIT.md` | New | Initial existing-system capability audit and baseline. |
| `docs/upgrade/SECURITY_AND_LIMITATIONS.md` | New | Local trust boundaries, restrictions and unverified guarantees. |
| `docs/upgrade/TESTING.md` | New | Exact commands, test scope and verification boundaries. |
| `docs/upgrade/event-lab-results.jpg` | New | Actual evidence-area screenshot from the working interface. |
| `docs/upgrade/event-lab-verified.jpg` | New | Actual full-page screenshot after live installed-image comparison. |
| `docs/upgrade/evidence/baseline.json` | New | Frozen training-fitted baseline artifact. |
| `docs/upgrade/evidence/confusion_matrix.csv` | New | Measured final confusion matrices, including invalid-output column. |
| `docs/upgrade/evidence/error_analysis.md` | New | Preserved semantic mistakes from the final evaluation. |
| `docs/upgrade/evidence/evaluation_config.json` | New | Frozen model, data, code and generation provenance. |
| `docs/upgrade/evidence/evaluation_summary.md` | New | Measured final run summary. |
| `docs/upgrade/evidence/initial-cpu-failure.json` | New | Preserved initial CPU response and validation failure evidence. |
| `docs/upgrade/evidence/metrics.json` | New | Actual aggregate, per-class and per-language metrics. |
| `docs/upgrade/evidence/native-inference-failure.json` | New | Preserved native Metal inference failure evidence. |
| `docs/upgrade/evidence/predictions.json` | New | All 18 final predictions on authored fixtures. |
| `evaluation/event_lab/README.md` | New | Authored dataset provenance, import format and limitations. |
| `evaluation/event_lab/corpus.jsonl` | New | Six fictional, authored evidence documents. |
| `evaluation/event_lab/pairs.jsonl` | New | Fifteen fictional pairs split into nine training and six test examples. |
| `frontend/event-lab.css` | New | Responsive lab layout and scoped styles. |
| `frontend/event-lab.html` | New | Interactive article, model, retrieval and comparison controls. |
| `frontend/event-lab.js` | New | Live API interaction, evidence rendering and export control. |
| `frontend/index.html` | Modified | Link the existing interface to Event Lab. |
| `scripts/event_lab.py` | New | Corpus initialization, baseline fitting and resumable evaluation. |
| `scripts/event_lab_report.py` | New | Metrics, error analysis, confusion matrix and summary exports. |
| `tests/test_event_lab.py` | New | Schema, baseline, dataset and metric regressions. |
| `tests/test_event_lab_api.py` | New | Typed API routing, core paths and concurrency handling. |
| `tests/test_event_lab_encoding.py` | New | Chunking, caching and incompatible-vector rejection. |
| `tests/test_event_lab_evaluation.py` | New | Resume, configuration drift and output-preservation regressions. |
| `tests/test_event_lab_retrieval.py` | New | Filtering, ranking, input exclusion and unavailable services. |
| `tests/test_event_lab_service.py` | New | Strict citations, missing/conflicting evidence and untrusted context handling. |
| `tests/test_ollama_provider.py` | New | Provider configuration, malformed output, retries and local-only restrictions. |
| `docs/upgrade/evidence/post-browser-recovery.json` | New | Later OOM observation and actual short-generation recovery, with unresolved limits. |
