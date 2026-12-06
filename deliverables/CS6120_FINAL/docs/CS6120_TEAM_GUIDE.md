# CS6120 team handoff

Project: **Cross-lingual News Event Relationship Classification Using Retrieval-Augmented Generation**. The question is whether multilingual retrieved news context changes a self-hosted LLM's classification of two reports. It is an application and evaluation of existing NLP methods, not a new foundation model.

## People and access

Confirmed team: Qida Wang, Junnan Ye and Dongbi Jin. Accounts are `Qida` (owner), `Junnan` and `Dongbi` (reviewers); `Karl` is the professor viewer. Each has a different password. The owner shares each credential privately and manually; no emails or invitations are required. Never send credentials with source code, report screenshots, or Git commits.

On the hosting Mac, double-click **Start GIIM CS6120.command**. For other laptops, double-click **Start GIIM CS6120 External.command** and keep that Terminal and the Mac awake. Share the actual HTTPS URL printed there. Its hostname changes on a new tunnel. It uses GIIM application login, not a Cloudflare Access email policy. The stop launcher ends external access before restoring local mode and leaves databases intact.

After login, use Overview → Event Lab, Corpus, Evaluation, System status or Annotation. Event Lab sends real requests to BGE-M3, Qdrant and local Qwen. **Compare both LLM modes** uses identical weights/settings; quotes/IDs are validated but generated semantic claims can still be wrong. On System status, **Test Model Inference** executes the protected fixed-prompt Qwen probe. No raw model administration is available externally.

## Independent annotation

Assignments are frozen: Qida **187**, Junnan **187**, Dongbi **186**. There are 500 unique pairs, with **60 independently double-reviewed pairs** (20 for each reviewer pair). Suggestions are hidden. Read the [annotation guide](CS6120_ANNOTATION_GUIDE.md) before starting.

1. Open `/annotation` with your own account. Do not use another teammate's credentials.
2. Read both excerpts and their original linked articles. Titles, language and available publication dates are shown. Missing dates remain unknown.
3. Choose SAME_EVENT, FOLLOW_UP_EVENT, UNRELATED_EVENTS or UNSURE. Use notes to explain the primary actions and evidence. Outside input fields, keys 1–4 select the class.
4. **Save draft** (Ctrl/⌘+S) preserves progress. **Submit independent review** (Ctrl/⌘+Enter) finishes your vote; it does not approve ground truth. **My saved reviews** restores your own previous work. A stale edit returns a conflict instead of overwriting someone else's work.
5. Do not consult automatic suggestions or another review before submitting. If you cannot understand a language, mark UNSURE and request competent review; do not guess.
6. Qida opens **Team progress and agreement**, then **Adjudication queue**. A pair enters the queue only after all assigned reviews are submitted. Resolve disagreements from originals, record a rationale, and explicitly approve or reject. No automatic consensus approval exists. Approved/rejected pairs are frozen.
7. Approved JSON/CSV exports contain only actual final decisions. Independent votes, revisions and adjudication remain in the private SQLite ledger. Agreement reports exclude UNSURE from three-class Cohen kappa and return null when not estimable. Small overlapping subsets are descriptive, not a reliability guarantee.

## Evaluation and source work

The original GIIM already had ingestion/deduplication, BGE-M3/Qdrant retrieval, clustering, cross-lingual matching, LLM verification and Agent/MCP. The course extension adds isolated licensed corpus ingestion, pair classification, local Qwen, the comparison UI, independent annotation, formal-study tooling and protected preview. Do not attribute earlier functionality to this team without evidence.

Source is on `feature/event-intelligence-lab`. The owner will provide an authorized **private** repository URL; do not push this package to the historical public remote. Once shared, clone the private repository and use your own feature branch/PR. Do not copy `.runs`, databases or credentials. Installation, importer and frozen evaluation commands are in README and deployment/evaluation guides.

The formal study waits for all 500 candidates to be adjudicated (approved or rejected), at least 300 usable approvals, all three classes, and valid development/test separation. Previously demonstrated articles and connected chains are development-only. Do not inspect test outcomes to adjust the frozen prompt. Run/resume the documented watcher after review; failures stay in denominators. The Evaluation page currently distinguishes historical authored smoke results from the unfinished formal study.

## Suggested remaining contributions (not completed-work claims)

- Qida: owner operations, adjudication, private source delivery and final integration/demo.
- Junnan: assigned independent reviews; audit dataset methodology and language/date limitations in the report.
- Dongbi: assigned independent reviews; audit experimental tables/error analysis and rehearse the architecture explanation.
- All three: review each other's report sections, confirm actual contributions, rehearse the 5–10 minute presentation, and test login from separate laptops.

Remaining human work: independent annotation/adjudication; private remote URL/access; professor/teammate separate-device test. Formal scores and actual team contribution statements remain pending those actions. Do not claim the generated implementation or unperformed annotation as a teammate's personal work.

Submitted independent votes are immutable to prevent revision after seeing other reviewers in adjudication. Drafts remain editable; corrections after submission belong in the explicit adjudication record. My saved reviews permits viewing submitted votes.
