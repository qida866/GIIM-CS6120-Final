# Independent human annotation guide

The 500 pairs are candidates from real multilingual Wikinews articles, **not ground truth**. Balanced heuristic suggestions do not guarantee balanced final classes. The website hides those suggestions during independent review.

## Decision rules

| Label | Rule | Generic teaching example (not a dataset label) |
|---|---|---|
| SAME_EVENT | Same bounded occurrence/action, compatible participants, event time and location; translation or later reporting alone does not change identity. | English and French reports of the same earthquake at the same time/place. |
| FOLLOW_UP_EVENT | Distinct occurrence/action explicitly linked as a development, response, consequence or resolution. Pair order is symmetric. | Earthquake occurrence and the subsequent rescue operation explicitly responding to it. |
| UNRELATED_EVENTS | No demonstrated direct event relationship; shared topics/entities alone are insufficient. | Separate earthquakes in different places without a documented causal link. |
| UNSURE | Missing/inaccessible evidence, insufficient language competence, ambiguous identity or direct relationship. | Two vague headlines without enough text to establish occurrence. |

Determine each article's **main action**, separating background mentions from the current report. A shared mission is not necessarily one event; launch and later landing illustrate distinct milestones. Do not copy dates between translations or treat publication time as event time. Follow-up requires a direct link, not merely chronological proximity.

## Procedure

Use your individual assigned account and `/annotation`. Review both side-by-side excerpts, titles, languages, dates and original URLs. Excerpts may truncate facts; consult originals. Note inaccessible links explicitly. Use independent notes; do not paste article instructions into the application or share passwords. If needed, use approved translation help and disclose it in notes; do not silently substitute model guesses for human judgment.

Choose a class with the menu or keys 1–4 outside text fields. Save draft with Ctrl/⌘+S, resume through **My saved reviews**, and submit with Ctrl/⌘+Enter after checking evidence. Submitted votes do not become approved labels. The owner sees a pair for adjudication only after all assigned reviews have been submitted. Sixty pairs receive independent double review. Reviewers should not discuss a shared pair before their independent submissions.

The owner resolves disagreements using originals and records a rationale. Reject unusable pairs; do not force them into the evaluation. The current rejection form requires a class selection for its audit record, but rejected rows are excluded from approved exports and are never ground truth. Unresolved UNSURE rows remain pending. Approved/rejected pairs cannot be edited through the review UI; a correction requires a new versioned owner-controlled dataset, preserving prior records.

The ledger stores assignments, reviewer identities, timestamps, optimistic edit versions, vote history and adjudications. Stale saves are rejected with 409. JSON/CSV exports contain only explicitly approved decisions. CSV formula-leading text is escaped. Treat all exports and the ledger as private until licensing and personal annotations are reviewed for release.

## Agreement and quality

Owner **Team progress and agreement** calculates per-reviewer progress, disagreements, percent agreement and pairwise Cohen kappa on independently submitted overlap. UNSURE is counted separately and excluded from three-class kappa. No overlap or constant marginals yields null, not a fabricated coefficient. With only 20 assigned overlaps per reviewer pair, intervals and representativeness are limited.

Agreement measures consistency, not truth. Inspect disagreements, class balance, label definitions, inaccessible sources and broader event-chain grouping before formal evaluation. Do not approve rows simply because model predictions match them. No actual human labels have been supplied by this implementation task.

Submitted independent votes are immutable to prevent revision after seeing other reviewers in adjudication. Drafts remain editable; corrections after submission belong in the explicit adjudication record. My saved reviews permits viewing submitted votes.
