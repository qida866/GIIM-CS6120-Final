# GIIM CS6120 Final — Global Intelligence & Impact Monitor


**Current submission:** [Report and PDF](deliverables/CS6120_FINAL_SUBMISSION/) · [Demo guide](deliverables/CS6120_FINAL_SUBMISSION/DEMO_GUIDE.md) · [Grading operations](docs/CS6120_GRADING_OPERATIONS.md).

**Public CS6120 source repository:** [qida866/GIIM-CS6120-Final](https://github.com/qida866/GIIM-CS6120-Final). Start with the [clean-machine reproduction guide](docs/CS6120_REPRODUCING.md), [course report](docs/CS6120_FINAL_REPORT.md), and [professor demo guide](docs/CS6120_DEMO_GUIDE.md). This repository includes the complete backend/frontend, local RAG, blinded annotation, resumable evaluation, Docker setup, tests and prior Agent/MCP system. Runtime credentials, article databases, raw datasets and model weights are intentionally excluded. The December 7 database audit verifies all 560 assigned reviews submitted, 497 approved pairs and 3 rejected pairs, with no pending decisions or unresolved disagreements. The frozen 368-pair held-out evaluation completed December 7 at 2:48:51 PM Pacific: 736 predictions, non-RAG accuracy 84.51% / Macro-F1 0.7706, RAG accuracy 79.62% / Macro-F1 0.7287. All 14 RAG citation failures remain counted; retrieval did not improve accuracy in this configuration. Historical metrics below are not new research results. See the [grading release](docs/CS6120_GRADING_RELEASE.md).

**Multilingual reporting → coherent stories → attributable evidence.**

GIIM is an applied AI system that organizes news reporting into an event briefing. It combines local multilingual embeddings, density-based clustering, bounded story retrieval and LLM evidence checks so readers can explore what happened, how coverage evolved, and which sources support a summary.

**Historical Phase 3 status:** locally validated implementation; these original measurements are not the new public course demo or population-level accuracy claims. Story recall improved in the recorded diagnostics, but contextual over-merging remains an unresolved acceptance issue.

[Architecture](docs/architecture.md) · [Quick start](#quick-start) · [Evaluation](#measured-results) · [Engineering report](PHASE3_EVENT_RECALL_REPORT.md) · [Licensing](docs/licensing.md)

## What it does

- **Event-first briefing:** rolling 24-hour, three-day and seven-day views, source links, language/region coverage and semantic search across languages.
- **Conservative story grouping:** distinguish a bounded incident, its direct developments, and reports that merely share a topic or entity.
- **Attributable AI summaries:** structured output, exact source quotations and claim-support review; fall back to labeled source excerpts when review fails or no LLM key is configured.
- **Evolving stories:** preserve canonical events, source membership and revision history through atomic consolidation. Separate historical reporting from evidence supporting the current summary.
- **Operational safeguards:** publisher-aware deduplication, timestamp provenance, incremental embeddings, vector reconciliation, source failure isolation, advisory locking and authenticated admin routes.

The engineering focus is the recall/precision trade-off in a working retrieval-and-generation pipeline—not simply wrapping a chat API. Evaluation failures, withdrawn summaries and unsuccessful matching trials remain documented.

## Optional MCP and Google ADK analyst

Task 2 adds five read-only MCP tools over the existing REST API and a Google ADK Researcher/Coordinator/Verifier workflow, with an internal Writer for structured drafts. The analyst enforces per-request event/source associations, exact attributed excerpts, explicit uncertainty, one revision and bounded tool/model calls. Transient provider retries use bounded exponential backoff with jitter and share the request budget. A credential-free demo and 24 authored evaluation scenarios exercise real ADK and MCP with scripted models.

All five controlled live-Gemini scenarios have passing evidence across staged runs: normal research, cross-lingual retrieval, insufficient-evidence refusal, conflicting reports and deliberately corrupted citation rejection. The final A/B round on November 11, 2026 used ten model calls and an estimated $0.00785. These observations use a tiny authored corpus and different code revisions across rounds; they are not a broad retrieval/quality benchmark or production reliability claim. Real-provider retry recovery was not observed in the error-free final round; local regression tests cover it. See the [final live acceptance report and traces](docs/reports/TASK2_FINAL_LIVE_ACCEPTANCE_REPORT.md).

Fresh local verification on **November 16, 2026** passed **175 Agent/MCP tests and 130 backend tests**, plus formatting, Python syntax and dependency checks. Two existing paid-provider backend tests were excluded; no new paid calls or historical real-news evaluation runs were performed. See the [synchronization verification report](docs/reports/GITHUB_SYNC_VERIFICATION_2026-11-16.md). The original Phase 3 measurements below remain explicitly historical.

See the [installation, tool contracts and interview demo](docs/mcp-agent.md), [Task 2 report](docs/reports/mcp-agent-report.md), and [reproducible evidence](docs/evidence/mcp-agent/). Install these packages in their own environment; the existing API dependency set is preserved.

## Self-hosted Event Intelligence Lab

The additive `/event-lab` application compares two reports as **SAME_EVENT**, **FOLLOW_UP_EVENT** or **UNRELATED_EVENT**, using the existing BGE-M3 encoder, a separate versioned Qdrant corpus and local Ollama generation. It exposes actual token/chunk counts, 1,024-dimensional cosine similarity, bounded evidence, validated citation IDs/quotes and side-by-side with/without-RAG results. A training-fitted scalar baseline and resumable evaluator preserve failed predictions.

Real Qwen3-4B inference and multilingual browser comparisons are verified locally with external LLM keys unset. Native Apple Metal acceleration now works with the existing 4B Q4 model. A later native 8B trial generated outputs but failed strict citation validation on four of twelve requests; it is not the selected demo model. Earlier native startup failures remain historical evidence. The included fictional corpus and 15 authored pairs are **functional smoke fixtures, not a research benchmark**. Exact citations do not establish semantic truth. Existing ingestion, clustering, event matching and Agent/MCP functionality remain intact.

See [deployment and model setup](docs/upgrade/END_TO_END_DEPLOYMENT.md), [implemented architecture](docs/upgrade/ARCHITECTURE.md), [encoding](docs/upgrade/NLP_ENCODING_AND_EMBEDDINGS.md), [RAG controls](docs/upgrade/RAG_PIPELINE.md) and the [verification report](docs/upgrade/FINAL_IMPLEMENTATION_REPORT.md). The separate CPU Compose overlay binds only the API to localhost and requires no paid model API.

<details>
<summary>Actual self-hosted Event Lab comparison (authored fictional inputs)</summary>

![Live local Event Lab comparison](docs/upgrade/event-lab-verified.jpg)

</details>

## CS6120 research and review workspace

The course extension studies **Cross-lingual News Event Relationship Classification Using Retrieval-Augmented Generation**. Its six connected pages expose real multilingual encoding, local Qwen inference, RAG/non-RAG comparison, original citations, corpus statistics, annotation and measured evaluation artifacts.

The final full scan verifies **14,887 unique real indexed Wikinews articles**, **15,317 valid 1,024D BGE-M3 vectors**, **33 languages** and **100% indexing coverage**. Article IDs and chunk counts are distinguished. The corpus is historical and unevenly distributed; 9,663 dates are unknown/unparsed.

There are **500 automatically suggested real pairs**, including **484 cross-lingual pairs**, and **account-attributed review records**. Three individual reviewers have blinded, balanced assignments and a 60-pair double-assigned overlap, with UNSURE, save/resume, optimistic edit versions, explicit owner adjudication, agreement statistics and approved-only exports. On December 7, the live ledger verified all 560 submissions and 500 finalized decisions: 497 approved and 3 rejected. All 60 overlap pairs have both assigned reviews. Approved-only freezing yields 368 held-out test pairs and 129 validation pairs; eight earlier development exposures are quarantined from testing. The approved formal paired study ran December 7 from 12:06 PM to 2:48:51 PM Pacific through the live shared inference gate, completing all 368 pairs. The runner quarantines exposed development examples, verifies a frozen prompt/model/corpus protocol, saves intermediate predictions and resumes unchanged work.

The final local configuration uses self-hosted **Qwen3-4B Q4**, native Apple Metal, context 16,384, temperature 0 and identical settings for both modes. Twelve final development predictions completed with strict citation-ID/quote validation. Semantic failures remain: Discovery was UNRELATED without RAG and FOLLOW_UP with RAG; its earlier SAME/SAME failure is preserved. These developer-visible examples do not establish held-out accuracy or RAG improvement. The historical six authored pairs remain labeled as smoke evidence.

The December 7 free temporary HTTPS grading preview allows anonymous viewing and bounded inference, while annotation/admin actions retain existing application login. Real public HTTPS page/API checks and inference passed; a fresh visual browser check remains incomplete. Raw Ollama/database/vector administration is not exposed. The owner confirmed anonymous Overview and Event Lab access on another physical device on December 7. Temporary URLs change after restart; obtain the active URL from the external launcher, not this source README. No paid infrastructure/domain or commercial model call was required.

Historical final local regressions: **243 backend + 175 Agent/MCP + 4 frontend tests passed (422 total)**; two existing paid-provider tests were deselected. December 7 grading-change verification and its environment-related integration failures are recorded separately in the grading release report. Earlier failed intermediate runs remain recorded. See [acceptance evidence](docs/CS6120_ACCEPTANCE_CHECKLIST.md), [academic report](docs/CS6120_FINAL_REPORT.md), [data provenance](docs/CS6120_DATASET.md), [architecture](docs/CS6120_ARCHITECTURE.md), [evaluation protocol](docs/CS6120_EVALUATION.md), [deployment](docs/CS6120_DEPLOYMENT.md), [team guide](docs/CS6120_TEAM_GUIDE.md), and [presentation/demo](docs/CS6120_PRESENTATION.md).

The current Mac has separate local/start-external/stop-external Desktop launchers. On a new machine, follow the explicit dependency, corpus import, model and private account setup in the deployment guide; raw datasets, weights, credentials and local volumes are intentionally excluded from Git. The final course source is delivered in this **public** repository. The existing public `qida866/giim` repository is unchanged. See the [reproduction and collaborator instructions](docs/CS6120_REPRODUCING.md).

## December 7 grading mode

The formal study resumed after an HTTPS polling interruption using authenticated
loopback transport and no inter-pair cooldown. The original recorded predictions and
frozen inference protocol are preserved; operational speed and model latency are
reported separately. See the [recovery record](docs/CS6120_EVALUATION_RECOVERY.md).

The anonymous demo was deployed on December 7 with operator approval and verified through public HTTPS. The README course startup uses `compose.cs6120.yml`, which now defaults both `CS6120_PUBLIC_DEMO=1` and `CS6120_ANONYMOUS_DEMO=1`; no visitor account is required. Set only `CS6120_ANONYMOUS_DEMO=0` to opt into a fully login-protected preview. Public visitors can use `/cs6120`, `/event-lab`, `/corpus`, `/evaluation` and `/system-status`; optional Sign In preserves authenticated annotation and administration. Public progress is read transactionally from the SQLite annotation ledger, while news remains in PostgreSQL. No reviewer identities or individual votes are included in public totals.

The public inference gate permits one analysis at a time, with no hidden queue and shared request quotas. Anonymous job results are scoped to an opaque HttpOnly session. Do not expose Ollama, PostgreSQL or Qdrant ports. Keep the Mac awake throughout grading and obtain the current temporary HTTPS URL from the private tunnel launcher.

The formal study uses the same frozen Qwen3-4B digest, temperature, seed, context/output limits and corpus for both modes. Ground truth is never included in model inputs. Test articles and near-duplicate text are filtered from retrieval; cross-language duplication, unknown dates, fixed execution order and shared-machine latency remain explicit limitations. Failed predictions stay in accuracy denominators. Formal output is separate from historical smoke results, and incomplete runs are labeled partial. Read [methodology, safe execution and rollback](docs/CS6120_GRADING_RELEASE.md) before starting a run.

## Interface

The following images show the actual frontend running locally with **explicitly synthetic, authored demonstration reports in an isolated database**. They illustrate source-excerpt presentation, not real publisher coverage, a production deployment or benchmark outcomes. No publisher article text or private operational data is included in these screenshots.

![GIIM briefing with labeled synthetic demonstration reports](docs/images/briefing-demo.jpg)

<details>
<summary>Event detail: source attribution and current supporting evidence</summary>

![GIIM event detail with labeled synthetic source reporting](docs/images/event-demo.jpg)

</details>

## Architecture and data flow

```mermaid
flowchart TD
    A[Publisher RSS / Atom + official USGS feed] --> B[Safe fetch, parse and timestamp provenance]
    B --> C[Publisher-aware URL / title / content deduplication]
    C --> D[(PostgreSQL: reports and revisions)]
    D --> E[Local bge-m3 dense embeddings]
    E --> F[(Qdrant: semantic index)]
    D --> G[HDBSCAN + pairwise and temporal constraints]
    F --> G
    G --> H[Bounded retrieval of possible story fragments]
    H --> I[Full-member identity + headline/action audit]
    I --> J[Current evidence selection]
    J --> K[Structured LLM brief + claim-support verification]
    K --> L[Atomic event publication / consolidation]
    K --> M[Labeled source-excerpt fallback]
    M --> L
    L --> N[FastAPI + same-origin JavaScript interface]
    D --> O[Evidence fingerprints and revalidation]
    O --> I
```

| Component | Role and design choice |
|---|---|
| **bge-m3** | Local 1,024-dimensional multilingual dense vectors through Sentence Transformers. GIIM uses dense embeddings; it does not implement all sparse/multi-vector modes offered by the model. |
| **Qdrant** | Similarity retrieval and a rebuildable semantic index; PostgreSQL remains authoritative. |
| **HDBSCAN** | Initial semantic neighborhoods, constrained by complete-link pair checks and publication-time bounds. Broad retrieval generates candidates, not merge permission. |
| **LLM review** | OpenAI-compatible client, configured for DeepSeek. Full-member identity evidence, a separate headline/action check, then structured generation and claim-support verification. No fine-tuning is claimed. |
| **Continuity** | Direct-update review, stable IDs where justified, transactional consolidation, preserved prior versions and explicit current-support IDs. Material changes invalidate cached decisions on the next selected pipeline pass. |
| **Ranking** | A documented heuristic combining recency, supported impact and reporting breadth. More publishers do not establish truth or neutrality. |

Initial groups are bounded to eight reports / 72 hours. Phase 3 story unions are bounded to 24 reports / seven days, with up to eight reports used for a current brief. The pipeline samples up to 1,500 verified-time reports; consolidation inspects a limited candidate set. These bounds control cost but leave real stories fragmented. Publication time is not assumed to be incident time.

**Stack:** Python 3.11 · FastAPI / Pydantic · SQLAlchemy async / asyncpg · PostgreSQL 16 / Alembic · Qdrant · Sentence Transformers / PyTorch · scikit-learn HDBSCAN · Docker Compose · vanilla JavaScript / CSS · pytest / pytest-asyncio.

## Measured results

Recorded **September 28–29, 2026 UTC**, not continuously updated performance. Phase 3 retained bge-m3 and the initial HDBSCAN thresholds.

| Frozen 90-report diagnostic | Phase 2 | Phase 3 |
|---|---:|---:|
| Correctly grouped positive pairs | 95 | **115** |
| Missed positive pairs | 51 | **31** |
| Scored false merged pairs | 4 | **0** |
| Correctly separated negative pairs | 3,855 | **3,859** |

This net improvement includes **40 recovered pairs and 20 newly separated positives**. It must not be presented as an across-the-board improvement.

The expanded corpus contains **223 real excerpts and 74 explicitly labeled relationships**: 33 agreed positive, 21 topic-only and 20 ambiguous cases. Final review joins **28/33 positives**, separates **21/21 negatives**, and joins **five ambiguous cases**. Labels were proposed by the development agent and checked by a separate blinded model pass—not independent human adjudication. The initially held-out cases informed later iterations, so this is now a diagnostic set, not an untouched benchmark. It is English-skewed and does not measure universal global recall.

A live audit still found broad contextual reporting entering the Madrid/Barcelona continuation. Zero scored false merges therefore does **not** mean zero real errors. A separate dated eight-event discovery reference found six events; that small reference is not a global coverage estimate.

The Phase 3 suite passed **132 tests** in development and a standalone image. A stable measured pipeline pass used **zero new embeddings and zero LLM requests in 10.19 seconds** after caches warmed; new evidence, cache expiry and rule changes legitimately incur work again. These are historical observations, not performance guarantees.

See the [full methodology, failed trials and limitations](PHASE3_EVENT_RECALL_REPORT.md), [public aggregate measurements](evaluation/phase3-summary.json), and [test report](FINAL_TEST_REPORT.md). Original publisher excerpts and raw review outputs are withheld from this public release. The authored synthetic demo does not reproduce those historical measurements; see [data licensing](docs/licensing.md#news-and-evaluation-data).

## Quick start

### CS6120 anonymous demo (recommended)

Follow the complete [fresh-machine startup, corpus import and vector rebuild instructions](docs/CS6120_REPRODUCING.md). They use the isolated CS6120 Compose stack, local Qwen3-4B, and anonymous demo mode by default. No commercial API key is required. Do not run the legacy briefing commands below when setting up the course demo.

| Page | Local URL | Access |
|---|---|---|
| Overview | http://localhost:18005/cs6120 | Anonymous |
| Event Intelligence Lab | http://localhost:18005/event-lab | Anonymous, bounded inference |
| Corpus | http://localhost:18005/corpus | Anonymous |
| Evaluation | http://localhost:18005/evaluation | Anonymous |
| System Status | http://localhost:18005/system-status | Anonymous |
| Annotation | http://localhost:18005/annotation | Reviewer/owner login |

Administrative operations remain restricted. Use `localhost` for local browser access; public access requires HTTPS and the matching `CS6120_PUBLIC_ORIGIN`. Session cookies remain Secure/HttpOnly. Raw database, vector and Ollama ports are not published.

A clone includes the completed aggregate report, not the hosting Mac’s private corpus, review ledger, frozen labels or 736 per-prediction records. Import/index the licensed corpus locally, and either complete new reviews/evaluation or restore authorized private backups into a separate installation. A fresh dashboard must not be mistaken for a copy of the completed hosted study. The hosted 14,887 articles, 15,317 vectors, 497 approved pairs and 368-pair/736-prediction study are preserved separately. See [verification of this update](docs/CS6120_ANONYMOUS_RELEASE.md).

### Original GIIM briefing stack (separate workflow)

Requires Docker Engine/Desktop with Compose v2 and Python 3 for generating local configuration. Allow roughly 8 GB RAM for light CPU usage and several GB of disk for the image and model cache; capacity has not been load-tested. Initial dependency/model downloads need internet access. Feed refreshes require network access; AI review additionally needs a privately configured provider key.

From your checkout, create a new `.env` with random credentials. **This command refuses to overwrite an existing `.env`.** It is for a fresh environment; changing a password in `.env` alone does not rotate an already initialized PostgreSQL user's password.

```sh
python3 - <<'PY'
import os
import secrets
from pathlib import Path
text = Path('.env.example').read_text()
text = text.replace('REPLACE_WITH_RANDOM_HEX', secrets.token_hex(24))
text = text.replace('REPLACE_WITH_RANDOM_ADMIN_TOKEN', secrets.token_hex(32))
fd = os.open('.env', os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
with os.fdopen(fd, 'w') as stream:
    stream.write(text)
print('Created private .env; optional provider key can be configured there.')
PY

docker compose build api
docker compose up -d --wait postgres qdrant
docker compose run --rm --no-deps api alembic upgrade head
docker compose up -d api
```

Open [the application](http://localhost:8000), [API documentation](http://localhost:8000/docs), or [readiness](http://localhost:8000/api/v1/ready). A new database initially has an empty feed. To ingest and process current reporting:

```sh
docker compose exec -T api python -m scripts.pipeline --once
```

This writes to your local application database and fetches configured public feeds. With `DEEPSEEK_API_KEY` blank, generated summaries fall back to source excerpts. Set the key privately in `.env` and recreate the API (`docker compose up -d --force-recreate api`) when you want AI review; provider calls may incur charges. Do not commit `.env`.

The first embedding/search downloads `BAAI/bge-m3` to `.model_cache/`; later runs reuse it. Development service ports bind to loopback and use fixed container names: do not start a second copy with the same names/ports. Never use `docker compose down -v` on data you want to retain.

### Configuration

| Variable | Purpose |
|---|---|
| `DATABASE_URL`, `POSTGRES_*` | Application database and initial PostgreSQL user/database. Keep the URL password consistent with `POSTGRES_PASSWORD`. |
| `TEST_DATABASE_URL` | Separate migrated test database; name must end in `_test`. |
| `QDRANT_URL` | Internal vector service; leave development API key blank only while isolated. |
| `DEEPSEEK_API_KEY`, `LLM_BASE_URL`, `LLM_MODEL` | Optional generation/review provider. The implemented client reads the DeepSeek-named key variable even for a compatible endpoint. |
| `INGESTION_TRIGGER_TOKEN` | Private bearer token for ingestion/admin routes; production requires at least 32 characters. |
| `PIPELINE_MAX_LLM_CALLS` | Per-run review budget, default 20. Budget reservations and actual request counts differ. |
| `EMBEDDING_*` | Model name, cache path and device; Compose defaults to local CPU bge-m3. |
| `APP_ENV`, `CORS_ORIGINS` | Environment validation and optional explicit origins. Same-origin UI needs no CORS override. |

The other provider-key fields are retained compatibility settings, not implemented integrations. `requirements.lock` pins the tested dependency versions; `pyproject.toml` declares direct requirements. The lock is not hash-verified. Docker runs the API as a non-root user with one worker to avoid duplicating the model in memory.

## Tests and evaluation

Create and migrate an **isolated** test database once. These commands use your private configuration without printing its credentials:

```sh
docker compose exec -T postgres sh -c 'createdb -U "$POSTGRES_USER" giim_test'
docker compose exec -T api sh -c 'DATABASE_URL="$TEST_DATABASE_URL" alembic upgrade head'
# No live model/provider/vector integration tests; still requires PostgreSQL.
docker compose exec -T api pytest -q -m 'not integration'
# Full suite: requires model cache/download, Qdrant and a real configured LLM key.
docker compose exec -T api pytest -q
```

If `giim_test` already exists, skip creation; do not drop an existing database. Tests reject a database name without `_test`, use rollback isolation and temporary vector collections. No failing or xfail tests were removed to obtain the historical result.

Public synthetic evaluation is separate from regression tests and does not write to application/vector tables. It uses the same bge-m3 and story-review code, can download the model and can make billable LLM requests. This is an execution demonstration, **not a rerun of the historical Phase 3 benchmark**:

```sh
docker compose cp evaluation/. api:/app/evaluation/
docker compose exec -T api python scripts/evaluate_recall.py \
  --corpus evaluation/synthetic-demo.json --budget 20 --output /tmp/synthetic-recall.json
```

Use a fresh disposable evaluation container: the legacy evaluator reads fixed temporary vector/review cache paths, which must not be shared across unrelated corpora. Do not delete another run's cache. Full historical evaluation requires separately licensed original fixtures that are not distributed here; see [evaluation methodology](docs/evaluation.md).

Release preparation on October 19, 2026 independently passed all **132 tests** (one existing logging warning) against isolated services and a fresh migrated database. The non-integration selection passed **121 tests**, with 11 deselected. The existing model cache was reused; first-time model download was not revalidated.

The sanitized public candidate was separately revalidated: **132 passed**, one existing warning, in 5.76 seconds. Its six-report synthetic demonstration also ran successfully; see [candidate validation](docs/public-release-validation.md).

## Operations and repository map

```sh
# Process stored current evidence, without fetching new reports.
docker compose exec -T api python -m scripts.pipeline --once --no-fetch
# Inspect possible duplicate cards without mutation or LLM calls.
docker compose exec -T api python scripts/consolidate_stories.py
# Audit vector consistency; repairs require an explicit --repair.
docker compose exec -T api python -m scripts.reconcile_vectors
```

Explicit reviewed consolidation uses `--apply --budget N` and the same advisory lock as the pipeline. Legacy mutation scripts remain for historical reproduction; they are gated in development and disabled in production.

| Path | Contents |
|---|---|
| `apps/api/src/` | API, ingestion, embeddings, retrieval, grounding and story services |
| `frontend/` | Same-origin briefing, semantic search and event detail interface |
| `scripts/` | Ingestion/pipeline, consolidation, audits and evaluations |
| `tests/` | Regression, transaction, isolation and integration coverage |
| `alembic/` | Versioned PostgreSQL schema migrations |
| `config/sources.json` | Publisher identity, feed provenance and usage restrictions |
| `evaluation/` | Historical aggregate results and authored synthetic demonstration data |
| `docs/` | Design decisions, operational guides and clearly marked historical notes |

Key APIs: `GET /api/v1/events/today`, `GET /api/v1/events/{id}`, `POST /api/v1/search/events`, `GET /api/v1/coverage`, `GET /api/v1/health`, `GET /api/v1/ready`. Ingestion and detailed operations are protected admin routes. See [deployment and backup/restore instructions](docs/deployment.md) for the existing single-host production configuration; it is not evidence of a public deployment.

## Limitations and next work

- **Story boundaries remain imperfect.** Shared entities, reactions, commentary and multilingual aliases can cause both false merges and false splits. A fresh human-adjudicated continuation benchmark is the next quality gate.
- **Coverage is uneven.** Source availability, partial RSS text, publication timestamps, sampling and candidate limits constrain recall. A multilingual model is not evidence of balanced global reporting.
- **Grounding is a fallible check.** Quotations and model review do not establish truth, neutrality or independence; publisher diversity measures reporting breadth.
- **Revalidation is asynchronous.** Material changes are reviewed on a selected pipeline pass, not immediately at ingestion/read time. Deferred groups retain history while stale AI claims are withdrawn.
- **Costs and scale are bounded, not eliminated.** Cache expiry and new evidence trigger requests. High-traffic operation and sustained scheduler uptime have not been validated.
- **Reproducibility is bounded.** Restricted publisher fixtures and private operational snapshots are withheld; aggregate historical results cannot be independently rerun from the public synthetic examples alone. No project code license has yet been selected.

## License and acknowledgments

**No project code license has been selected.** Public visibility alone is not an open-source license. See [licensing decisions and third-party materials](docs/licensing.md) for MIT/Apache-2.0 implications, bge-m3's upstream license and the separate rights in news content. No license for publisher articles or model weights is granted by this repository.

Built with the open-source components named above. Development included AI-assisted implementation and evaluation. Historical Phase 3 labels were model-assisted. The final course ledger records assigned account submissions and owner adjudication; records alone do not establish human authorship or independent review. [Security guidance](SECURITY.md) · [Contribution workflow](CONTRIBUTING.md).
