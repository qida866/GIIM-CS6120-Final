# Event Intelligence Lab implementation plan

The user authorizes implementation of the specified additive application. No branch merge, public deployment, paid inference, destructive data change or remote push is authorized.

1. Record audit and fresh baselines; preserve clean starting SHA and historical evidence.
2. Add HTTPX Ollama provider behind existing LLMClient selection, with strict local endpoint/model allowlist, native JSON schema, no paid fallback, bounded retry/time/concurrency and measured usage. Install native Ollama in ignored workspace runtime storage and download a resource-appropriate official Qwen3 model.
3. Wrap existing bge-m3 with Unicode normalization, actual tokenizer-based chunks, dimension/finite-norm checks, normalized pooled article vectors, chunk vectors and immutable encoder identity. Reuse cached weights. Avoid changing existing embedding/search semantics.
4. Use the same Qdrant service with a dedicated fingerprinted corpus collection. Corpus import accepts only explicit permission/provenance and text metadata, never labels. Search both article representations, deduplicate/rank actual scores, exclude exact/near-duplicate inputs, enforce observation cutoff and optional filters. No ingestion of arbitrary URLs.
5. Add strict pair schemas, bounded context builder, native structured classification and evidence association/quote validation. Keep semantic claim truth explicitly unverified. Compare only context conditions with one fixed model digest/decoding configuration. Implement training-only fitted embedding baseline.
6. Add FastAPI health/models/examples/encode/retrieve/classify/compare routes and same-origin responsive vanilla UI. Escape all text via DOM textContent; no hidden reasoning exposure. Expose real metadata/results/errors only.
7. Add local Compose setup, non-destructive corpus initialization and startup guide. Existing API, DB, frontend and MCP remain operational.
8. Add resumable evaluation with immutable config/dataset/corpus/model hashes, event/split leakage checks, failure denominators, three-class metrics, confusion matrices, per-language breakdown and actual error analysis. Use only labeled authored smoke data until human-adjudicated research data is supplied.
9. Execute unit/mock tests, actual bge-m3/Qdrant/Ollama integration, browser flows and original regressions. Record every failure and unverified condition, not just passes.
10. Complete required upgrade docs, professor traceability, contribution boundaries and precise final verdict.

Dependencies: reuse HTTPX, Pydantic, NumPy, Qdrant client, Sentence Transformers, FastAPI and vanilla frontend. No new Python dependency planned. Ollama is an external MIT runtime; Qwen3 weights are Apache-2.0 licensed, not proof of fully open training data. See official documentation references in LOCAL_LLM_DEPLOYMENT.md.

Risks: model output nondeterminism, prompt injection/unsupported claims, inference memory/latency, tokenizer versus LLM token budgets, stale or mislabeled corpus evidence, semantic similarity mistaken for identity, train/test leakage, existing private dataset licensing, absent human ground truth. Context uses conservative UTF-8 byte bounds (not fabricated model token counts); exact model usage is reported only when supplied by the runtime.

Acceptance: all three labels/modes and comparison callable from browser; actual local Qwen inference with paid keys unset; actual 1024-dimensional multilingual BGE-M3 encoding and real Qdrant evidence; no unsupported evidence IDs; bounded failures; executed reproducible smoke evaluation with explicit synthetic limitations; all previously passing tests preserved. Any environment/human-data blockers remain named and unresolved, never marked PASS.
