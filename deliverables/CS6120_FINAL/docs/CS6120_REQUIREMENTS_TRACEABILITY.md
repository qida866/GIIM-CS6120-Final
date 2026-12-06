# Final requirements traceability

Evidence status is detailed in [the 14-test acceptance checklist](CS6120_ACCEPTANCE_CHECKLIST.md). This table maps current mechanisms to implementation files; it does not substitute for real test outcomes.

| Requirement | Implementation | Evidence / boundary |
|---|---|---|
| Large licensed corpus | `scripts/cs6120_import.py`, `cs6120_index.py`, `cs6120_verify.py`; `cs6120/corpus_audit.py` | 14,887 indexed articles, 15,317 valid vectors, 33 languages, 100% coverage; exact scan. |
| Multilingual natural language encoding | `event_lab/encoding.py`, existing embedding client | Actual BGE-M3 revision/fingerprint, 1024D, chunks/tokens and real bilingual queries. |
| Semantic retrieval and grounded context | `event_lab/retrieval.py`, `service.py` | Real Qdrant queries, time/input/near-duplicate filters, bounded attributed text; no vectors/labels in language prompt. |
| Same self-hosted model for both modes | `llm/ollama.py`, `event_lab/service.py`, `instructions.py`, `schemas.py` | Final v3 twelve development predictions; same weights/settings. Semantic failures retained. |
| GPU and latency | `compose.cs6120.metal.yml`, `scripts/cs6120_native.sh`, `cs6120/runtime.py`, benchmark scripts | Native Metal benchmarks, actual GPU residency and protected real inference. |
| Original citations | `frontend/citations.js`, `cs6120/urls.py`, strict service validator | Unit/Node tests plus actual HTTPS browser original-article navigation. |
| Independent team annotations | `team_store.py`, `team_adjudication.py`, `team_api.py`, `frontend/cs6120-team.js` | 187/187/186 assignments, 60 overlaps, hidden suggestions, versioned votes, explicit adjudication; no actual human labels yet. |
| Roles and secure sessions | `access.py`, `sessions.py`, access CLI | Four real logins; viewer/reviewer/owner boundaries, Secure/HttpOnly/SameSite expiry and origin checks. |
| External HTTPS frontend | Quick Tunnel helper/checks, external/stop launchers | Recorded real public-network and browser tests; changing temporary URLs and provisioning 429 preserved. Separate laptop remains human action. |
| Protected backend verification | `cs6120/api.py`, runtime helper, `/system-status` | Actual external model probe/usage/digest/GPU status; raw administration unavailable. |
| Formal paired research pipeline | `scripts/event_lab.py`, `cs6120_acceptance.py`, `cs6120_reviewed.py`, `cs6120_development.py`, `event_lab/protocol.py`, watcher | Human-review gate, frozen prompt/model/corpus, exposed-example quarantine, immutable resume, metrics and paired outcomes. Formal run BLOCKED by zero human approvals. |
| Actual six-page frontend | `frontend/cs6120*`, `event-lab*`, `main.py` | Browser screenshots, actual API/report data and explicit unfinished-study warning. |
| Desktop startup/stop | `scripts/cs6120_*command` | Local inference/data checks, external activation, stop-before-restore tested; no data deletion. |
| Existing GIIM preserved | Isolated course stack; additive routing/provider configuration | 243 backend + 175 Agent/MCP + 4 frontend passing; original services running/healthy where healthchecks exist. |
| Academic/source delivery | Required CS6120 docs and `deliverables/CS6120_FINAL/` | Twenty-section report, references, guides/notes/backup; private repository URL pending, no public push. |

Optional random-context/Top-K studies have not been run. The existing scalar embedding baseline is an authored-fixture mechanism, not a completed real-reviewed three-class baseline. Human labels, held-out metrics, separate-device results and actual human contribution records remain explicit pending work.
