# CS6120 architecture

The extension reuses GIIM's FastAPI app, News model and deduplication pipeline, BGE-M3 wrapper, Qdrant client, Ollama provider and Event Lab classifier. It adds course-facing status/evaluation pages, a licensed importer, resumable index verification, bounded inference jobs and a private annotation ledger. Existing RSS, clustering, continuity, search and ADK/MCP paths remain unchanged.

```mermaid
flowchart TD
  User[Professor or reviewer] --> Access[Free Cloudflare Quick Tunnel]
  Access --> Auth[Anonymous demo allowlist / authenticated review and admin]
  Local[Local browser] --> Auth
  Auth --> UI[CS6120 pages and Event Lab]
  UI --> Job[Bounded inference job / short polling]
  Job --> Encoder[BGE-M3 tokenizer, chunking, normalized 1024D embeddings]
  Encoder --> Qdrant[Versioned corpus collection]
  Qdrant --> Context[Rank, deduplicate, exclude inputs, bound attributed text]
  Context --> Qwen[Ollama / Qwen3-4B local transformer]
  Job --> NoRAG[Same Qwen model without retrieval]
  Qwen --> Validator[Structured output + citation ID / exact quote validation]
  NoRAG --> Validator
  Validator --> UI
  Licensed[Licensed Wikinews snapshot] --> Import[Existing GIIM deduplicate_and_insert]
  Import --> PG[Isolated PostgreSQL News]
  Licensed --> Manifest[Validated article manifest with source URLs]
  Manifest --> Index[Resumable BGE-M3 indexing]
  Index --> Qdrant
  PG --> Audit[Exact corpus verification report]
  Qdrant --> Audit
  Audit --> UI
  Reviewer[Authenticated human reviewer] --> Ledger[SQLite review ledger + versioned history]
  Manifest --> Candidates[Automatic candidate pair suggestions]
  Candidates --> Ledger
  Ledger --> Export[Approved-only evaluation export]
  Export --> Evaluation[Existing resumable evaluation runner]
  Evaluation --> Reports[Predictions / metrics / failure analysis]
  Reports --> UI
```

Dense embeddings locate natural-language reports; vectors are never inserted into Qwen's text prompt. Encoding uses the existing NFKC normalization, real tokenizer counts, bounded overlapping chunks and normalized vectors. Qdrant uses cosine similarity. Model/corpus fingerprints isolate incompatible indexes. The backfill indexes attributed title/lead excerpts (first 600 characters), retaining full available source text in PostgreSQL; this is an explicit resource/recall trade-off, not full-document retrieval.

The three-class API retains `UNRELATED_EVENT` for backward compatibility and accepts the course spelling `UNRELATED_EVENTS` as an alias. RAG and non-RAG share the same instructions, model digest and generation settings. Citation checks prove reference/quote membership, not semantic entailment.

Annotation uses standard-library SQLite in a persistent private volume, separate from the existing relational news schema. Transactions plus optimistic versions reject concurrent overwrites. Candidate import is immutable and idempotent. Revisions are preserved; only explicit approvals become exported labels. No model-generated suggestion is counted as human review.

One Uvicorn worker is required. In-process jobs are bounded to one active analysis and 32 retained results, expire after ten minutes, and do not survive restart. Results are visible only to the authenticated submitting user in demo mode. The application is designed for a controlled class demonstration, not a multi-tenant production deployment.

The CPU deployment optionally serializes model residency: BGE produces the prepared vectors and retrieval context, then its dedicated lab weights are released before Qwen generation. The encoder implementation, snapshot, vector format and model digest do not change. Reloading rechecks identity; the original application embedding client is not evicted. This mitigates shared-VM memory pressure at the cost of cold-start latency and is distinct from distributed inference or GPU serving.

## Current professor-preparation runtime (December 5)

The existing isolated API/PostgreSQL/Qdrant architecture is unchanged. Local generation now uses the same 4B Q4 weights in native Ollama 0.40.19 with Apple Metal on **127.0.0.1:11436**; the API reaches it through Docker's host bridge. `compose.cs6120.metal.yml` records this optional overlay. BGE-M3 remains the existing CPU encoder inside the API, with retained weights between requests. The CPU Ollama service remains private and available for an explicit rollback. No commercial fallback was added.

The new benchmark helper captures production prompts/retrieval and invokes the production validator. The human-review gate wraps the existing converter/evaluator with an immutable snapshot and resume checks. The optional temporary tunnel helper wraps only the course API in email PIN + existing application authentication and restores local configuration on exit. See [acceptance evidence](CS6120_ACCEPTANCE_CHECKLIST.md) and [temporary HTTPS](CS6120_TEMPORARY_HTTPS.md). An inactive prepared tunnel is not a deployed system.

## Final team review and protocol additions

`TeamStore` adds assignments, independent votes, vote history and adjudications to the existing private SQLite ledger without replacing it. Suggestions and other reviewers' votes stay hidden; the legacy direct-approval endpoints are refused when team assignments exist. All assigned submissions precede owner-only adjudication. Exported labels remain explicit human decisions. Owner configuration/assignment operations use local authenticated administration, not public database-management endpoints.

The final model schema emits factual explanation/uncertainty before prediction, preserving the same strict required fields, labels and citation validation. Prompt version `action-before-label-v3` and shared context 16,384 are frozen for the formal experiment. `protocol.py` checks drift and `cs6120_development.py` quarantines previously exposed input/article-chain groups. Known semantic failures remain separate from syntactic/citation validity.

`runtime.py` queries actual Ollama `/api/ps` internally and exposes only sanitized model/residency statistics through protected System Status. The Quick Tunnel forwards only course FastAPI. Its application-auth mode uses no email identity service; roles, secure sessions and same-origin write checks remain in the API. A STOP marker triggers connector termination before local-mode restoration. The raw model server and database/vector administration are never tunnel origins.


December 7 grading mode adds an explicit anonymous capability allowlist and isolated demo sessions. Annotation/admin still require existing roles. Aggregate progress comes from the real SQLite ledger and validated frozen split; the formal dashboard reads durable paired outputs. No Cloudflare Access account or custom domain is used for this temporary classroom deployment. See [operations](CS6120_GRADING_OPERATIONS.md).
