# Event Intelligence Lab — implementation and verification report

**Verdict: CORE REQUIREMENTS VERIFIED locally.** The interactive self-hosted RAG path, multilingual encoding, actual vector retrieval, structured classification and reproducible evaluation work. This is not a production-readiness certification, independent research benchmark or proof that RAG improves accuracy.

Verified December 1, 2026 UTC (November 30 local time). Worktree branch: `feature/event-intelligence-lab`, based on `35a553d877b6891bf28e66ae6942f598165d1ee4`. Changes are local and uncommitted for review; no GitHub push, merge, history rewrite or public deployment. Local main remains `28edc62816d44254d7b5b532beaeec421762bb34`; tracked origin/main remains `651ffbc1a038c76c7c0d74be30bcc2b4538faf4d`.

## What changed

Before this upgrade, GIIM already had RSS ingestion, publisher-aware deduplication, BGE-M3 semantic retrieval, constrained HDBSCAN clustering, cross-lingual matching, LLM evidence checks, event continuity, a news briefing UI and a separate ADK/MCP analyst. Those systems remain in place. They did not provide an interactive three-way article-pair lab backed by a self-hosted LLM and a controlled with/without-RAG experiment.

Added:

- Explicit local Ollama provider alongside the existing default DeepSeek interface, with model allowlisting, metadata/digest checks, native JSON schema, bounded retry/deadline, actual usage and latency, and no cloud fallback.
- An additive typed Event Lab API and vanilla frontend for pair inputs, model selection, actual encoding diagnostics, retrieval inspection, three-way classification and side-by-side comparison.
- A BGE-M3 wrapper exposing real tokenizer counts, bounded overlapping chunks, normalized 1024-dimensional vectors, pooled cosine, small process cache and model snapshot identity.
- A separate versioned Qdrant corpus with temporal/source/language filters, duplicate/input exclusion, ranked text evidence and conservative context bounds.
- Citation schema constrained to supplied IDs, followed by independent deterministic ID/quote validation. Rejected outputs do not become successful answers. This is source-reference validation, not full semantic claim verification.
- Isolated CPU Compose deployment, persistent model/database/vector storage, training-only scalar baseline, split-aware fixture import and append-only resumable evaluation.

No relational schema, original collection, dependency lock, matching algorithm or agent workflow was replaced. No new Python dependency was introduced. [File inventory](FILES_CHANGED.md), [implemented architecture](ARCHITECTURE.md), [professor traceability](PROFESSOR_REQUIREMENTS.md).

## Actual model and deployment evidence

| Item | Verified observation |
|---|---|
| Runtime | Official Ollama 0.40.19, CPU container |
| Demonstrated model | Qwen3-4B, 4.0B parameters, Q4_K_M |
| Model digest | `359d7dd4bcdab3d86b87d73ac27966f4dbb9f5efdfcc75d34a8764a09474fae7` |
| Host | Apple M5 Pro, 18 cores, 48 GB unified RAM; Docker approximately 7.75 GiB shared memory |
| Serving limits | Four CPUs, 4 GiB memory/no extra swap, one parallel generation, one loaded model, prefill batch 64; cross-request prompt cache disabled |
| Generation | Seed 42, temperature 0, context 8192, output cap 1024, `think=false`, native schema, 120-second generation deadline |
| Direct first CPU probe | Successful JSON; 6.38 s, 18 prompt / 10 output tokens |
| First successful browser comparison | English/Chinese SAME_EVENT in both modes; 33.27 s without RAG / 92.18 s with RAG, two validated citations |
| Final evaluation | 12 actual local LLM predictions plus six embedding baseline predictions; all structured outputs valid |
| Paid inference | $0.00 external API charges; no paid request made. Hardware/electricity cost is not estimated |
| Installed-image verification | API runs current copied source/assets without source-code bind mounts; only model cache and output directory mounted |

Final installed-image browser rerun also passed: SAME_EVENT in both modes, 37.43 s / 94.08 s inference, two verified citations. [Actual full-page screenshot](event-lab-verified.jpg).

The API, Postgres and Qdrant use dedicated lab volumes/collections. Only API port 18005 is exposed to localhost. Existing application containers/data were preserved. Database migrations completed in the new lab database, and six actual corpus vectors were initialized without overwriting any collection.

Native Qwen3-8B generation **failed** during Metal command-queue/buffer initialization, including an attempted native CPU option. It is not a verified GPU path. The native test server was subsequently stopped; downloaded weights and failure evidence remain preserved.

## NLP and retrieval evidence

Model: **BAAI/bge-m3**, snapshot `5617a9f61b028005a4858fdac845db406aefb181`, dimension 1024. Encoder fingerprint `92a1f961f42d55504ff3efc81b208a4f9541ab53d5777c2a276285a257a685e1`.

The EN/ZH bridge pair produced actual token counts 16/20 and cosine **0.771905**. Other measured cosines: bridge follow-up 0.69314, bridge unrelated 0.51769, satellite same event 0.83323, satellite follow-up 0.81015 and satellite unrelated 0.52393. The high satellite follow-up similarity illustrates why semantic closeness is not event identity.

Collection `event_lab_92a1f961f42d5550_ab7978770d38211c` contains six authored documents/chunks. For the bridge comparison, real retrieval scores were approximately 0.6981 (Chinese bridge report), 0.6860 (English bridge report), and 0.4314 (unrelated satellite context). The model cited the first two. Context serialization occupied a conservative 1355-token upper bound measured as UTF-8 bytes; this is **not an exact Qwen context-token count**.

## Measured evaluation

Dataset: 15 explicitly authored fictional pairs, nine training / six test, three labels balanced within each split. Six authored corpus reports. No independent annotation, publisher coverage or real-news benchmark. Test pairs were held out from scalar-threshold fitting but used for development smoke checks; do not describe them as an untouched research test set.

The baseline fits only the nine training examples: low threshold 0.788925, high threshold 0.825687; seven of nine training labels correct. The test split was not used to tune these thresholds. Both LLM modes use the same model digest, article pairs, definitions, temperature, seed and output budget; RAG uses Top-K=3. Runtime configuration, data/code hashes and complete responses are recorded in [evidence](evidence/evaluation_config.json).

| Mode | Correct / N | Accuracy | Macro-F1 | Invalid outputs | Mean inference | P50 / P95 total |
|---|---:|---:|---:|---:|---:|---:|
| Embedding baseline | 4 / 6 | 0.6667 | 0.6667 | 0 / 6 | No LLM | 0.57 / 1.11 s |
| Qwen3-4B without RAG | 5 / 6 | 0.8333 | 0.8222 | 0 / 6 | 23.99 s | 20.50 / 35.32 s |
| Qwen3-4B with RAG | 4 / 6 | 0.6667 | 0.5556 | 0 / 6 | 70.11 s | 67.40 / 87.40 s |

Latency percentiles use nearest-rank on six observations, not a production distribution. Encoder/model caches and shared host load affect timings; fixed settings do not guarantee bit-identical outputs across hardware. Comparison panels attribute shared encoding time to each mode and should not be summed as total wall time.

Actual runtime usage for the final evaluation: **6,795 prompt + 2,641 generated = 9,436 tokens**. Six of six RAG requests retrieved evidence and returned citations passing ID/quote checks. Unsupported-citation rejection rate in this final run was zero; earlier rejected outputs are retained separately. This does not establish entailment or overall truth. Precision@K/Recall@K/MRR/nDCG are deliberately absent because relevance judgments are missing.

Full [per-class/per-language metrics](evidence/metrics.json), [confusion matrix](evidence/confusion_matrix.csv), [predictions](evidence/predictions.json), [training artifact](evidence/baseline.json) and [error analysis](evidence/error_analysis.md) are included. Failures remain in metric denominators; none occurred in this final run. A real resume executed with unchanged configuration and preserved the original predictions byte-for-byte: SHA-256 `0c69fb340f3d20526aa7b68e080f39b63ed8ad9e1d6e12eee929f73897b54196` for the original private JSONL.

### What went wrong semantically

- The scalar baseline misclassified the bilingual bridge pair and bridge follow-up as unrelated because their cosine scores fell below training-fitted thresholds. The nine short training examples do not calibrate general cross-lingual behavior.
- Without RAG, the satellite launch/first-transmission pair was incorrectly collapsed into SAME_EVENT. The explanation acknowledged sequential developments but treated a shared mission chain as one bounded event.
- With RAG, both follow-up examples became SAME_EVENT. For the bridge pair, added investigation context caused a previously correct FOLLOW_UP_EVENT response to become wrong.
- Paired RAG changes: **one regression, zero improvements**. Shared topic/chain context can reinforce over-merging. No prompt or threshold was tuned to hide these frozen-run errors.

These results demonstrate reproducible measurement and a real failure mode, not a statistically established comparison of methods. A permitted independently labeled dataset and more rigorous ablations are required before research conclusions.

## Reliability failures and targeted fixes

1. Native Metal failure: retained as blocked; used the authorized 4B CPU fallback.
2. First CPU no-RAG response invented a citation: deterministic validation rejected it. Added generation-time empty-citation constraint for no evidence and actual-ID enum for evidence, preserving strict post-validation. Initial rejection is [retained](evidence/initial-cpu-failure.json).
3. First longer CPU evaluation triggered an observed cgroup OOM kill (`oom=1`, `oom_kill=1`). The pinned runner allowed an 8192 MiB cross-request prompt cache inside a 4 GiB container. Disabled that cache and kept small prefill batches. Final 18-row run completed with zero OOM events; the partial failed evaluation remains private and untouched.
4. Two Agent/MCP subprocess tests timed out while sharing resources with inference. Isolated rerun passed all 175 without agent changes or relaxed timeouts.
5. New resume regression caught a nonexistent Compose-file path inside the API image during code hashing. Hashing now covers shipped source/configuration rather than assuming deployment files exist in the image.
6. Visual review caught inherited briefing-search form CSS breaking the lab form. Scoped lab layout overrides now pass mobile/desktop width checks.
7. A subsequent final audit found `oom_kill=1` despite `oom=0` and `max=0`, after the saved zero-counter evaluation checkpoint and successful browser run. The Ollama daemon stayed running, with no container restart. Shared Docker VM pressure is a possibility, but the cause is not established. A fresh real structured generation recovered in **3.51 s**, HTTP 200, 19 prompt / 6 output tokens; the probe then unloaded the model (`keep_alive=0`). [Preserved recovery evidence](evidence/post-browser-recovery.json). Sustained memory reliability remains unresolved; the successful evaluation does not prove OOM-free operation thereafter.

## Automated and browser verification

| Verification | Executed outcome |
|---|---|
| Original pre-change backend baseline | 130 passed; two paid-provider tests deselected |
| Original pre-change Agent/MCP baseline | 175 passed |
| Final complete backend suite | **190 passed**, two paid-provider tests deselected, one existing logging warning; 23.86 s |
| Preserved Agent/MCP suite | **175 passed**, three existing deprecation warnings; 34.00 s isolated |
| New tests | 60 additional backend/provider/lab tests; no existing tests removed/weakened |
| Static checks | Ruff check passed; new Python format/syntax and JavaScript syntax passed; Git diff whitespace check passed |
| Dependency check | `pip check`: no broken requirements in rebuilt lab image |
| Real services | Separate Postgres, Qdrant, actual BGE-M3 and Qwen3-4B; no model mocks in final evaluation |
| Browser | Actual example selection, live API comparison, predictions, evidence, citations and timings rendered; 319 px and 1280 px layouts have no horizontal overflow |
| Export/resume | CLI artifacts and actual resume verified; browser download event timed out, so browser file-save completion remains unverified |

[Exact validation commands and test boundaries](TESTING.md). Mocked tests cover provider errors/retries, malformed output, missing evidence/service, injected/conflicting context representation and unsupported citations. They do not prove universal real-model prompt-injection resistance. The installed image reused cached compatible dependencies; a clean network dependency installation was not rerun. No new live Gemini test was performed.

## Running and demonstrating

Use [END_TO_END_DEPLOYMENT.md](END_TO_END_DEPLOYMENT.md) for private environment creation, build, download, migrations, corpus initialization, baseline fitting, startup/shutdown and evaluation. Use [LIVE_DEMO_GUIDE.md](LIVE_DEMO_GUIDE.md) for the presentation, [ACADEMIC_PROJECT_SUMMARY.md](ACADEMIC_PROJECT_SUMMARY.md) for submission, and [SECURITY_AND_LIMITATIONS.md](SECURITY_AND_LIMITATIONS.md) for boundaries.

Current local UI: **http://127.0.0.1:18005/event-lab**. The model and databases have persistent isolated storage. No API credentials are needed for this lab. Never publish `.runs`, private datasets, model weights or credentials.

## Resume-ready verified accomplishments

- Extended an existing multilingual intelligence platform with a self-hosted Qwen/BGE-M3/Qdrant interactive RAG application, typed API and local CPU deployment.
- Implemented versioned retrieval, bounded untrusted context, schema-constrained three-way classification and deterministic citation-reference checks.
- Built a training-only baseline and append-only, resumable evaluation with model/data/code provenance, failure-inclusive metrics and explicit error analysis.
- Preserved 130 existing backend and 175 Agent/MCP tests, added 60 lab/provider tests, and verified actual browser and local-model execution.

Do not turn these into claims of GPU deployment, improved research accuracy, semantic truth verification, fine-tuning, global coverage or production reliability.

## Remaining work

Operationally, establish Docker VM memory headroom and repeat sustained-load checks before relying on unattended demos; do not stop unrelated services or change their allocation without authorization. Independent permitted data/annotation and professor acceptance are external prerequisites for research claims. Native Metal/8B inference, cold-install reproducibility, browser download completion, extensive long-document/multilingual quality, semantic entailment verification and production deployment are unverified. Random-context controls, Top-K ablations, hybrid retrieval, reranking and direct lab-to-agent integration are future options, not implemented accomplishments.

The most valuable next task is to define and independently annotate a small permitted event-chain-disjoint validation set, with explicit SAME_EVENT versus FOLLOW_UP_EVENT adjudication rules, before changing prompts or claiming an accuracy improvement.
