# Current access and handoff

> Historical December 5/6 record. For the deployed December 7 update, completed human review, fresh tests and partial formal study, use [the current delivery report](../FINAL_PROJECT_DELIVERY_REPORT.md). Earlier pending states below are preserved as history.

Verified delivery preview (temporary, December 5, 2026 local time):

**https://completion-inventory-experimental-thereafter.trycloudflare.com/cs6120**

This hostname was issued after a tested safe stop and one transient Cloudflare provisioning 429. Actual anonymous/role/cookie/origin checks, real model inference and a paired comparison passed at the new hostname; see `cs6120-evidence/final-current-external-verification.json`. The previous `demonstrates-flame-olympics-roland` hostname is stopped and appears only in historical screenshots/evidence. A separate physical laptop still needs human verification.

| Page | Local | Active external path |
|---|---|---|
| Overview | http://127.0.0.1:18005/cs6120 | `/cs6120` |
| Event Intelligence Lab | http://127.0.0.1:18005/event-lab | `/event-lab` |
| Corpus Statistics | http://127.0.0.1:18005/corpus | `/corpus` |
| Annotation and Review | http://127.0.0.1:18005/annotation | `/annotation` (reviewer/owner only) |
| Evaluation Dashboard | http://127.0.0.1:18005/evaluation | `/evaluation` |
| System Status / Qwen | http://127.0.0.1:18005/system-status | `/system-status` |

Use the HTTPS origin above plus the listed path. The temporary address stops when its connector exits or the Mac/network goes offline. After a new external start, use the URL printed in Terminal or `.runs/cs6120/quick-tunnel-active/url.txt`; do not keep sharing a stale URL. Cloudflare may temporarily return 429 while provisioning: allow cleanup, wait a few minutes, then retry. Never disable authentication or delete an active lock to work around it.

## Private credential delivery

Accounts are `Qida` (owner), `Junnan` and `Dongbi` (reviewers), and `Karl` (professor viewer). No email address is needed and no invitation was sent. On the hosting Mac, initial credentials are in mode-0600 files under the private `.runs/cs6120/` directory:

- `Qida-reviewer-credentials.txt` (existing password preserved; role is now owner).
- `Junnan-credentials.txt`.
- `Dongbi-credentials.txt`.
- `Karl-credentials.txt`.

Only the owner opens these locally and manually sends each person their own credentials through a private channel. Never attach them to the delivery folder, Git, public messages or screenshots. The shareable package contains no passwords.

## Source delivery

Source delivery repository: **https://github.com/qida866/GIIM-CS6120-Final**, private, default branch `main`. It preserves the reviewed source history from the local `feature/event-intelligence-lab` checkpoint. The historical public `qida866/giim` repository and its main branch are unchanged. See [clean-machine setup and collaborator access](CS6120_REPRODUCING.md). Website accounts and GitHub permissions are separate; no collaborator invitations have been sent.

## Message draft — send manually

> Hi Junnan and Dongbi — our CS6120 GIIM project is ready for independent team review. The current temporary website is https://completion-inventory-experimental-thereafter.trycloudflare.com/cs6120 . I will send each of you your individual username/password privately. No email login is needed. Please first test Overview, Event Lab and System Status from your own laptop, then open Annotation and read the guidelines. You have separate blinded assignments, with a shared subset for independent review. Save drafts, use UNSURE when needed, and submit only after reading the originals; do not discuss overlap labels before submitting. The 500 candidates are not yet ground truth, and formal RAG/non-RAG evaluation will run after review/adjudication. Please also review the team guide and presentation outline. The URL may change when I restart the preview; ask me for the latest link if it stops working.

The draft has not been sent. Share the professor's `Karl` credentials separately and ask Karl to verify **System status → Test Model Inference** without exposing any raw backend port.
