# Anonymous demo repository synchronization — December 7, 2026

This update changes fresh-install defaults and documentation, not the running inference implementation. The public repository is https://github.com/qida866/GIIM-CS6120-Final; its verified default branch is `main`. The original `qida866/giim` repository is unchanged.

## Changes

- The course Compose overlay defaults `CS6120_PUBLIC_DEMO=1` and `CS6120_ANONYMOUS_DEMO=1`. The first flag retains route restrictions; the second permits only the existing public capability allowlist.
- The example environment uses matching flags. To require login everywhere, set only `CS6120_ANONYMOUS_DEMO=0` and keep public-demo protections enabled.
- Optional frozen-dataset/formal-evaluation directory variables can point to authorized private restored artifacts. Defaults are empty; a new clone does not claim the completed hosted evaluation.
- README and reproduction instructions distinguish the course stack, legacy briefing stack, public repository, optional protected accounts, private restoration and current anonymous HTTPS workflow.
- Regression coverage checks a fresh installation with no account file, the login opt-out, and denial of annotation/admin access in both configurations.

No application/inference source, prompts, model settings, retrieval logic, citation validation, evaluation artifacts or running service configuration changed. No database migration, model call, service restart or tunnel restart was performed.

## Executed checks

- Docker Compose rendering passed for default anonymous mode and explicit login opt-out. Only the API binds to loopback; PostgreSQL, Qdrant and Ollama have no published ports in this recipe.
- **34 targeted Python tests passed** in an isolated, read-only, network-disabled disposable container with temporary test files and no live database volumes. Covered public access, authentication, reviewer role boundaries, frozen protocol, evaluation handling and instruction contracts.
- **4 frontend tests passed** with `node --test tests/cs6120_frontend.test.cjs`.
- Ruff check on the changed test and `git diff --check` passed.
- The complete legacy integration suite, fresh image build/download/index and new model inference were not rerun for this configuration/documentation change. Historical test results remain separately dated.

Representative regression command (existing local API image, from repository root):

```sh
docker run --rm --network none --read-only --tmpfs /tmp \
  -e PYTHONDONTWRITEBYTECODE=1 \
  -e TEST_DATABASE_URL=postgresql+asyncpg://test:test@127.0.0.1/giim_test \
  -v "$PWD:/app:ro" giim-event-lab:local \
  python -m pytest -q -p no:cacheprovider \
  tests/test_cs6120_public_demo.py tests/test_cs6120_security.py \
  tests/test_cs6120_team_api.py tests/test_cs6120_protocol.py \
  tests/test_cs6120_evaluation.py tests/test_cs6120_instructions.py
```

The URL in that command is a deliberately nonfunctional test fixture inside a network-disabled container, not a deployment credential.

## Live read-only verification

At the existing public HTTPS origin, without Authorization headers or account cookies:

| Route | Result |
|---|---|
| `/cs6120`, `/event-lab`, `/corpus`, `/evaluation`, `/system-status` | HTTP 200 each |
| `/annotation` | HTTP 303 to sign-in |
| `/api/v1/cs6120/review/pairs`, `/api/v1/cs6120/admin`, `/api/v1/ingestion/trigger`, `/docs` | HTTP 401 each |
| Course status API | FastAPI, PostgreSQL and Qdrant ONLINE; maintenance false |
| Course evaluation API | COMPLETE, 368 distinct pairs, 736 / 736 predictions |

This verifies HTTP access and actual backend responses; it is not a new visual browser or inference benchmark. The existing public URL was not changed.

Read-only live database checks returned **14,887 PostgreSQL articles** and **15,317 Qdrant points**. The annotation ledger retained **497 approved / 3 rejected pairs**; the frozen export retained **368 test / 129 validation pairs**. Corpus, annotation SQLite, frozen dataset, evaluation configuration and predictions were checksum-identical before/after preparation. The API container start timestamp did not change.

The 736-record prediction artifact still has SHA-256 `e570f91a0a47487c7d3ad1c5a871157f211f23f204fc35a4205b5e01b967b5a4`. No failed cases were removed. Published aggregate results and final report are unchanged.

## Publication review and limitations

The prepublication scan covered 48 reachable commits / 794 historical blobs plus tracked and nonignored candidate files. It checked high-specificity provider/private-key patterns, known local nontrivial credential values in memory, prohibited runtime paths, and the exact diff. Two historical provider-pattern matches were explicit example placeholders; no known active-secret match or prohibited tracked database/weight/credential file was found. Pattern/exact-value scans cannot prove absence of every possible secret. No private reviewer records, passwords, API keys, database files, raw corpus or weights are added by this commit.

Fresh installations still require Docker, dependency/model downloads, licensed corpus import and vector indexing. The optional native runtime requires separate setup. The CPU fallback uses a different context/memory policy from the frozen Metal study and cannot reproduce its latency. Private review and prediction records must be restored separately with permission or replaced by a genuinely new study, never fabricated. Existing host-specific launchers and older operational guides may describe the former all-login setup; follow the current README reproduction recipe. Temporary tunnel URLs require a running host and may change on restart. No clean-machine full reproduction is claimed.

## Post-push external availability check

GitHub confirmed the updated commit and matching README/Compose/reproduction/report blobs. Local anonymous pages still returned 200, annotation redirected with 303, protected review/admin APIs returned 401, and formal evaluation remained COMPLETE with 368 pairs / 736 predictions. Data checksums and API start time still matched.

However, the final external check failed DNS resolution for the existing temporary hostname. The still-running connector reported `Unauthorized: Tunnel not found` after earlier network interruptions; other domains resolved successfully. Therefore the earlier HTTPS results above are a successful preparation-time snapshot, **not a claim of current external availability**. No service, tunnel or URL was changed by this repository update. Restoring external access may require a replacement Quick Tunnel URL, which was not attempted because this task explicitly requires preserving the current URL and services.
