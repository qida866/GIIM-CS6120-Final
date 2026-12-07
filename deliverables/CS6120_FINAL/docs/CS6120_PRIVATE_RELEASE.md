# Private repository publication verification

Date: December 6, 2026 (America/Los_Angeles).

Destination: `qida866/GIIM-CS6120-Final`, private, default branch `main`. Publication uses a separate checkout descended from source checkpoint `cc08cc4447e88f5636f78289237a2eefb52c0c63`. All 606 tracked baseline files are retained. The 295 implementation/test/fixture files under apps, frontend, scripts, tests, alembic, config and evaluation are byte-identical to that checkpoint. Only documentation is updated for private delivery and clean-machine reproduction. Existing public GIIM refs and the running course checkout are not modified.

## Security review

Gitleaks v8.30.1 scanned all reachable local Git history. One generic-key finding was a SHA-256 value in the delivery MANIFEST; its digest was recomputed against the referenced document and confirmed to be a checksum, not a credential. No other Gitleaks finding was detected in that history scan.

A separate exact-value scan checked 952 historical blobs against 14 known private secret values/auth hashes/salts obtained without printing them from 10 local private configuration files. No match was found. Short classroom passwords were checked as credential assignments rather than arbitrary numeric substrings, with no history match. Tracked and historical path checks found no private credential files, runtime `.runs` state, environment secrets, database dumps or model weights. The complete runtime corpus and review ledger are excluded. Historical screenshots and licensed/attributed development evidence remain documented; original restricted publisher datasets are not part of the source distribution.

Security scanning is bounded evidence, not proof that every possible unknown secret can be detected. No secret values or credential scan inputs are saved in this report. Generated traces, private scans and the consistent annotation backup remain outside Git.

## Fresh verification

- Backend: **243 passed, 2 paid-provider tests deselected**, one existing structlog warning; 5.75 seconds in the existing isolated test services. The implementation is identical to the publication checkout. No live provider was called.
- Agent/MCP: first network-disabled run passed **173 tests** and failed two because the test checkout was mounted read-only and their default trace writer needs `.runs`. With a writable isolated publication checkout, the **two affected tests passed** in 2.01 seconds. No source/test assertion was changed. Thus all 175 selected Agent/MCP tests passed across these two runs; three existing dependency deprecation warnings were recorded in the initial run.
- Frontend: **4 passed**; three course JavaScript files passed `node --check`.
- **250 tracked Python files** parsed successfully.
- CPU/course Compose and native Metal overlay passed `docker compose config --quiet` with a temporary private validation value. No services were created by these configuration checks.
- `git diff --check` passed.

Total: **422 distinct selected tests passed**, two paid-provider tests excluded. No full corpus re-index, new real-model experiment or formal human-reviewed evaluation was run during publication. Clean network dependency installation and an end-to-end fresh-machine deployment remain unexecuted; the reproduction guide distinguishes those steps from verified regression results.

## Data and uptime preservation

A consistent SQLite backup was made locally before publication. Existing assignments, saved votes and version history remain on the hosting Mac and are not uploaded. Publication does not read/write application annotations through the website. The current HTTPS liveness endpoint returned 200; no website container or tunnel was restarted. Independent human annotation, adjudication, held-out evaluation and professor-device verification remain separate acceptance work.

## Commands and follow-up

Backend was run with the existing isolated `giim-mcp-test` Compose project, `--no-deps`, external keys empty, and `python -m pytest -q -p no:cacheprovider -k 'not test_chat_basic and not test_chat_with_system_message'`. Agent/MCP used `giim-agent-task2-ab-ready:local`, `--network none`, and `python -m pytest -q -p no:cacheprovider -c apps/agent/pyproject.toml apps/agent/tests apps/mcp_server/tests`; only the two affected `test_structured_tool.py` tests were rerun. Frontend used `node --test tests/cs6120_frontend.test.cjs`.

After the normal initial push, verify private visibility, default branch, commit/tree equality and README accessibility through GitHub. Preserve the public repository's original main commit. Invite collaborators manually via Settings; personal private repository collaborators receive write access. The repository itself does not deploy the application.
