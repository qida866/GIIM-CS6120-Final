"""Render submission text from an explicitly sanitized, measured evaluation snapshot.

No network, model calls, account data or database writes. PDF rendering is a separate step.
"""

import argparse
import json
from pathlib import Path


def percent(value):
    return "Not measured" if value is None else f"{100 * value:.2f}%"


def render(snapshot: dict, output: Path):
    output.mkdir(parents=True, exist_ok=True)
    n = snapshot["paired_completed"]
    complete = n == 368 and snapshot["recorded_predictions"] == 736
    state = "COMPLETE" if complete else "PARTIAL - PROVISIONAL REPORT"
    continuation = (
        "All 368 paired outcomes are now recorded; no further held-out inference is required."
        if complete else
        "Remaining work resumes after grading with the same protocol and output directory; "
        "a new stop time does not alter model settings."
    )
    conclusion = (
        "The completed study retains all failed predictions and does not establish universal generalization."
        if complete else "The remaining study must finish before a final accuracy claim."
    )
    modes = snapshot["modes"]
    plain = modes.get("LLM_WITHOUT_RAG", {})
    rag = modes.get("LLM_WITH_RAG", {})
    rows = []
    for label, key in [("Non-RAG", "LLM_WITHOUT_RAG"), ("RAG", "LLM_WITH_RAG")]:
        m = modes.get(key, {})
        rows.append(
            f"| {label} | {m.get('count', 0)} | {m.get('completed', 0)} / {m.get('failed', 0)} "
            f"| {percent(m.get('accuracy'))} | {m.get('macro_f1', 0):.4f} |"
        )
    metric_table = "\n".join(rows)
    counts = snapshot["paired_outcomes"]
    outcomes = (
        ", ".join(f"{key}: {value}" for key, value in sorted(counts.items()))
        or "No paired results yet."
    )
    detail_sections = []
    for label, key in [("Non-RAG", "LLM_WITHOUT_RAG"), ("RAG", "LLM_WITH_RAG")]:
        m = modes.get(key, {})
        detail_sections.append(
            f"**{label}: class-specific scores**\n\n| Class | Precision | Recall | F1 | Support |\n|---|---:|---:|---:|---:|"
        )
        for name, values in m.get("per_class", {}).items():
            detail_sections.append(
                f"| {name} | {percent(values['precision'])} | {percent(values['recall'])} | {percent(values['f1'])} | {values['support']} |"
            )
        matrix = m.get("confusion_matrix", {})
        if matrix:
            columns = list(next(iter(matrix.values())))
            detail_sections.append(
                "\n**Confusion matrix: rows are human labels, columns are predictions.**\n\n| Actual / predicted | "
                + " | ".join(columns)
                + " |\n|"
                + "---|" * (len(columns) + 1)
            )
            for name, values in matrix.items():
                detail_sections.append(
                    "| " + name + " | " + " | ".join(str(values[c]) for c in columns) + " |"
                )
        detail_sections.append("\n")
    detail_sections.append(
        "**Measured latency (seconds)**\n\n| Mode | Mean total | Median total | Mean retrieval | Mean inference |\n|---|---:|---:|---:|---:|"
    )
    for label, key in [("Non-RAG", "LLM_WITHOUT_RAG"), ("RAG", "LLM_WITH_RAG")]:
        m = modes.get(key, {})
        values = [
            m.get(field, {}).get(stat)
            for field, stat in [
                ("total_ms", "mean"),
                ("total_ms", "median"),
                ("retrieval_ms", "mean"),
                ("inference_ms", "mean"),
            ]
        ]
        detail_sections.append(
            "| "
            + label
            + " | "
            + " | ".join("Not measured" if v is None else f"{v / 1000:.2f}" for v in values)
            + " |"
        )
    details = "\n".join(detail_sections)
    url = snapshot["public_origin"]
    timestamp = snapshot["snapshot_at"]
    methods = """Both modes use Qwen3:4b Q4_K_M, serving digest
`359d7dd4bcdab3d86b87d73ac27966f4dbb9f5efdfcc75d34a8764a09474fae7`,
context 16,384, temperature 0, seed 42, maximum output 1,024, prefill batch 64 and
keep-alive 300 seconds. RAG uses Top-K 3 and a 2,048-byte evidence context budget.
The two input articles and common classification instructions are unchanged between modes;
RAG adds retrieved attributed text. The current action-first schema describes the
main occurrence in each article before returning the relationship. It does not expose
hidden reasoning. Fixed non-RAG-then-RAG order can advantage the second request's cache.
Latency on this shared host is therefore descriptive, not a controlled speed comparison."""
    report = f"""# GIIM: Cross-lingual News Event Relationship Classification Using Retrieval-Augmented Generation

**CS6120 Final Project | Qida Wang, Dongbi Jin, Junnan Ye**

**{state}**. Measurement snapshot: {timestamp}. Formal paired records: **{n}/368**.
The website can contain newer results; this report describes the dated snapshot only.

## 1. Abstract

GIIM distinguishes reports about the same occurrence, directly linked later developments,
and unrelated events across languages. Its course extension integrates BGE-M3 dense encoding,
Qdrant retrieval and self-hosted Qwen3-4B with a real interactive interface and strict citation
checks. A verified corpus contains 14,887 indexed articles in 33 languages. Three reviewers
submitted all 560 assigned reviews; adjudication approved 497 of 500 pairs and rejected three.
The frozen study contains 368 test and 129 validation pairs. At this snapshot, {n} test pairs
have both model outcomes recorded. Results below include failed predictions and do not
establish that RAG necessarily improves performance.

## 2. Background and motivation

Multilingual reporting fragments the same story across languages, publication times and
editorial perspectives. Shared topic words do not establish event identity. An aggregation
system must avoid merging different incidents while preserving meaningful continuity.
GIIM's existing ingestion, clustering, event verification and Agent/MCP components are
retained. This study adds an isolated, inspectable comparison of two news articles.

## 3. Research question

How does semantically retrieved multilingual news context affect a self-hosted language
model's three-class event relationship classification? The comparison permits a negative
or null result. Operational success, syntactically valid citations and semantic correctness
are measured or discussed separately.

## 4. Task definitions

- SAME_EVENT: the same bounded occurrence and main action, with compatible participants,
  location and time. Translation or different publication dates do not create a new event.
- FOLLOW_UP_EVENT: distinct, directly linked developments within one event chain, such as
  a launch and subsequent landing. Input ordering does not change the pair relation.
- UNRELATED_EVENT: no established direct event relationship. Shared topic or entities alone
  are insufficient. The plural UNRELATED_EVENTS is an accepted alias.

UNSURE is a review state, not a fourth approved model class.

## 5. Data sources and licensing

The course corpus uses the Fumika/Wikinews-multilingual snapshot [1], curated from Wikinews
reporting with original edition URLs. Its dataset card declares CC BY 2.5; source histories
and edition-specific terms still matter. The reproducibility guide records the exact import
checksum and download URL. This delivery excludes raw datasets, paywalled publisher content,
database dumps, model weights and credentials. Existing source licensing is unchanged.

## 6. Corpus statistics

The December 6 exhaustive scan verified 14,887 unique stored and indexed articles, 15,317
valid dense vectors of dimension 1,024, 33 languages, 100% index coverage and zero missing
indexed article IDs. The additional 430 vectors are chunks, not independent articles.
December 7 checks confirmed the PostgreSQL count and Qdrant point count; they do not replace
the earlier exhaustive scan. There are 9,663 unknown/unparsed dates. This is a historical,
imbalanced corpus, not a claim of current global news coverage. The 500 candidates included
484 cross-lingual pairs; selection was heuristic and may bias task difficulty.

## 7. Human annotation methodology

Qida Wang, Junnan Ye and Dongbi Jin independently reviewed assigned pairs using an interface
that hides preliminary suggestions and other reviewers' votes. Reviewers could save drafts,
resume, mark uncertainty, inspect originals and revise with version checks. Sixty pairs were
assigned twice; the remaining 440 were assigned once. Explicit adjudication finalized each
pair. The private ledger preserves assignments, votes, revisions, rationales and rejected
records. These records were not generated or relabeled by this evaluation.

## 8. Annotation completion and split

| Quantity | Verified value |
|---|---:|
| Submitted / assigned reviews | 560 / 560 (100%) |
| Unique candidate pairs reviewed | 500 |
| Human-approved pairs | 497 (99.4%) |
| Rejected pairs | 3 |
| Independently double-reviewed pairs | 60 |
| Pending decisions / unresolved disagreements | 0 / 0 |
| Frozen held-out test / validation pairs | 368 / 129 |

Eight previously exposed development pairs were quarantined from held-out testing. Frozen
approved labels contain 158 SAME_EVENT, 111 FOLLOW_UP_EVENT and 228 UNRELATED_EVENT pairs;
test supports are 121, 75 and 172 respectively. Exact article/near-duplicate and known chain
overlap checks passed. Broader unrecorded event-chain overlap is not ruled out. Task completion
does not mean all 500 candidates were approved or that human labels are error-free.

## 9. System architecture

Wikinews import -> PostgreSQL -> BGE-M3 chunk encoder -> versioned Qdrant collection.
Anonymous browser -> bounded FastAPI job -> encoding and filtered retrieval -> the same
local Qwen model in two modes -> structured output and deterministic citation checks -> UI.
The separate authenticated review ledger -> approved-only frozen dataset -> serial paired
evaluator -> durable checkpoints -> aggregate dashboard. The existing GIIM pipeline remains
separate. Only the loopback web API is forwarded through the temporary HTTPS tunnel.

## 10. BGE-M3 encoding and retrieval

BGE-M3 [2] is retained at revision `5617a9f61b028005a4858fdac845db406aefb181`.
This implementation uses dense embeddings, not every sparse/multi-vector mode described by
the model. Text normalization, 384-token chunks, stride 320 and normalized pooled vectors
are fingerprinted. The UI exposes actual token counts, chunks, dimensions and cosine
similarity. Qdrant [5] retrieves using both input representations. Input IDs and near-duplicate
texts are excluded; known-date filters apply before bounded attributed context is supplied.
Unknown-date inclusion is explicit. Other translated versions may remain retrievable.

## 11. Self-hosted Qwen and deployment

Native Ollama serves Qwen3-4B [3] on the existing Mac. The December 7 public HTTPS model probe
completed real generation in about 1.86 seconds; a subsequent runtime observation showed
5,001,361,489 bytes resident on GPU out of the same total. Residency does not imply every
operation is GPU-executed. Raw Ollama, PostgreSQL and Qdrant administration are not exposed.
No paid cloud resource or commercial model API is used for this run. A Quick Tunnel is
temporary and depends on the Mac, internet connection and running connector.

## 12. RAG versus non-RAG methodology

{methods}

The system supplies evidence text, not dense vectors, to the language model. Citation IDs
must belong to actual retrieval results and exact quotes must occur in the attributed text.
Failures are rejected, not converted to plausible answers. These checks do not prove all
generated claims true or establish temporal/causal relationships automatically.

## 13. Experimental setup and reproducibility

The frozen approved dataset SHA-256 is
`02695c15238ffb70d06da34ee4cb40b6f52eb935822e2c6ea8d33b72113c0900`.
The evaluator records dataset, corpus, serving code, runner and model identities. Human
labels, notes and event-chain IDs never reach model requests. No prompt or model tuning is
performed against held-out answers. Validation examples are separate from the scored set.
Pairs run serially through the live shared inference gate. The initial phase used public
HTTPS and a ten-second cooldown. After 81 pairs, an HTTPS polling timeout interrupted the
runner; the unrecorded next job expired from the API's ten-minute retention. Its original
attempt was archived, and that unrecorded pair was re-executed without selecting on quality.
At 1:12 PM Pacific, an authenticated persistent loopback runner resumed with zero cooldown,
one-second polling and bounded read retries. The original 81 pairs and protocol file were
preserved byte-for-byte. Serving code, prompts, labels, retrieval and model settings did not
change. Submission timeouts are never blindly retried. This operational phase change can
affect cache warmth and contention: pooled latency is descriptive, not a controlled speed
benchmark, and increased throughput does not establish faster model inference.
Both outcomes append and fsync together; failed outcomes remain in denominators. Resume
rejects changed configurations, duplicate results or unresolved in-flight jobs. A deadline
stops admitting work six minutes before 3:15 PM Pacific to reserve the website for grading.
The experiment began December 7 at 12:06 PM Pacific. {continuation}

## 14. Actual formal results

**{state}: {n}/368 paired test records; {snapshot["recorded_predictions"]}/736 predictions.**

| Mode | Recorded N | Successful / failed | Accuracy | Macro-F1 |
|---|---:|---:|---:|---:|
{metric_table}

Paired outcomes: {outcomes}.

{details}

These statistics describe recorded pairs only; failed predictions count as incorrect,
while unprocessed pairs are not scored. Partial results are not a random final sample and
cannot justify a completed-study conclusion. Full per-class precision/recall/F1, confusion
matrices, latency and failure categories are in the adjacent aggregate JSON and live
dashboard. Historical six-pair authored smoke results are kept separately and never pooled.

## 15. Error analysis

The paired outcomes identify cases where retrieval corrects a non-RAG error and cases where
it introduces one. These categories are computed from finalized human labels, not the
model's confidence. The three December 7 validation demonstrations all executed real
inference. Both modes correctly returned SAME_EVENT for the same-event example and
UNRELATED_EVENT for the unrelated example. Both mislabeled the human-approved follow-up
example SAME_EVENT. This failure remains visible; prompts were not changed to force it
to pass. Exact citation validation can pass while the relationship prediction is wrong.

## 16. Challenges and limitations

Small-model event reasoning, incomplete dates, translated duplicates and irrelevant evidence
can defeat semantic similarity. Follow-up versus same-event distinctions are particularly
difficult. Candidate selection, language imbalance, single-reviewed majority and limited
overlap reduce generalizability. Broad answer leakage cannot be completely excluded: label
fields and target IDs are excluded, but related translations remain. Temporal eligibility
of undated documents is unknown. Fixed mode order, caches and shared Mac load confound
latency comparisons. The owner confirmed anonymous Overview and Event Lab access on another device. That confirmation does not assert second-device model inference. Partial
evaluation remains partial until all 368 pairs finish. No state-of-the-art, production uptime
or universal cross-language accuracy claim is made.

## 17. Verification, privacy and preservation

The final full backend run recorded 270 passes and five prerequisite-related failures:
three embedding integration tests had no weights in the isolated lightweight offline image;
two DeepSeek integration tests had paid-provider credentials intentionally unset. They were
not removed or weakened. The earlier focused CS6120 suite passed 76 tests; three new submission privacy tests and six frontend
tests passed. Real public encoding/retrieval/Qwen tests demonstrate the deployed dependencies,
but do not retroactively turn those five isolated test failures into passes. The owner also confirmed anonymous Overview and Event Lab access on another device; the agent did not capture a fresh browser screenshot.

Five public pages and public aggregate APIs returned HTTPS 200 without credentials. Private
review and raw internal routes denied anonymous access; cross-origin mutation was rejected.
All four existing accounts signed in with unchanged roles. Full annotation ledger logical
content and account hashes matched pre-deployment backups. PostgreSQL retained its original
named volume and 14,887 news rows; its custom backup was restored in a separate isolated
container, with nine public tables. No live data reset or password change occurred.

## 18. Conclusion and future work

GIIM demonstrates working multilingual encoding, dense retrieval, self-hosted generation,
strict evidence-reference checks, completed human review and reproducible paired evaluation.
The dated results, including errors, support a limited evaluation of retrieval's effects.
{conclusion} Future work includes broader
independent labeling, better temporal provenance and controlled retrieval ablations, without
representing those plans as implemented features.

## 19. References and project links

1. Fumika / Wikinews contributors. Wikinews-multilingual dataset card.
   https://huggingface.co/datasets/Fumika/Wikinews-multilingual
2. Chen et al. M3-Embedding. 2024. https://arxiv.org/abs/2402.03216
3. Yang et al. Qwen3 Technical Report. 2025. https://arxiv.org/abs/2505.09388
4. Lewis et al. Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks. 2020.
   https://arxiv.org/abs/2005.11401
5. Qdrant documentation. https://qdrant.tech/documentation/
6. Wikinews copyright policy. https://en.wikinews.org/wiki/Wikinews:Copyright
7. Cloudflare Quick Tunnels. https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/

Private source: https://github.com/qida866/GIIM-CS6120-Final

Public grading website: {url}/cs6120

## 20. Team contribution disclosure and submission status

All three named team members are verified reviewers; individual implementation, writing,
presentation contributions and LDAPs are not inferred. Team members should supply their
truthful contribution statement and LDAPs before submission. Existing GIIM code predates
this extension; the current engineering work used an AI coding assistant under the owner's
instructions. Google Slides, Gradescope and external grading submissions have not been
performed by this delivery process.
"""
    if complete:
        report = report.replace(
            "while unprocessed pairs are not scored. Partial results are not a random final sample and\n"
            "cannot justify a completed-study conclusion.",
            "and all frozen test pairs are included. Earlier partial snapshots are superseded by this full run.",
        ).replace(
            "Partial\nevaluation remains partial until all 368 pairs finish.",
            "All 368 paired outcomes are recorded; completion does not imply correct predictions.",
        )
        delta = rag.get("accuracy", 0) - plain.get("accuracy", 0)
        report = report.replace(
            "Paired outcomes: " + outcomes + ".",
            "Paired outcomes: " + outcomes + ".\n\n"
            f"The tested RAG configuration changed accuracy by {100 * delta:+.2f} percentage points "
            "relative to non-RAG. This is a descriptive result for the frozen dataset, "
            "not a universal claim about retrieval-augmented generation.",
        )
    (output / "FINAL_PROJECT_REPORT.md").write_text(report)
    slide = f"""# One-slide content (16:9)

Use a three-column layout with a wide title and a small references footer. This is content
for the professor's shared slide, not a claim that it has been submitted.

**GIIM - Multilingual Event Relationships with Self-hosted RAG**

**Team:** Qida Wang (LDAP: ______), Dongbi Jin (LDAP: ______), Junnan Ye (LDAP: ______)

**Why / task:** Connect multilingual reporting while distinguishing SAME_EVENT,
FOLLOW_UP_EVENT and UNRELATED_EVENT; shared topic does not mean the same occurrence.

**Data:** 14,887 indexed Wikinews articles, 33 languages. 560/560 human reviews;
497 approved pairs; 368 held-out test pairs, 129 validation.

**Architecture:** Browser -> FastAPI -> BGE-M3 (1,024D) -> Qdrant -> attributed evidence ->
local Qwen3-4B / Ollama Metal -> structured classification + citation checks.

**Demo prompt:** "Do these English and Chinese articles describe the same event,
a linked follow-up, or unrelated events? Compare with and without retrieval."

**Measured status ({timestamp}):** {n}/368 paired test records.
Non-RAG accuracy {percent(plain.get("accuracy"))}; RAG {percent(rag.get("accuracy"))}.
{"Full paired run recorded; inspect failed outputs and limitations." if complete else "PARTIAL results, not final research accuracy."}

**Challenges:** Follow-up reasoning; irrelevant evidence; unknown dates; safe citations;
shared-host latency. Validation follow-up remains SAME/SAME in both modes.

**Links / footer:**
- Source (private): https://github.com/qida866/GIIM-CS6120-Final
- Demo: {url}/cs6120
- Data: https://huggingface.co/datasets/Fumika/Wikinews-multilingual
- BGE-M3: https://arxiv.org/abs/2402.03216
- Qwen3: https://arxiv.org/abs/2505.09388
- RAG: https://arxiv.org/abs/2005.11401

Use linked short labels or QR codes for long URLs; keep the complete links in speaker notes.
"""
    (output / "ONE_SLIDE_CONTENT.md").write_text(slide)
    speech = """GIIM helps connect multilingual news without confusing a shared topic with the same event.
We classify article pairs as the same event, a linked follow-up, or unrelated events.
Our corpus contains nearly fifteen thousand Wikinews articles across thirty-three languages.
BGE-M3 creates dense embeddings, Qdrant retrieves related reports, and a self-hosted Qwen
model compares answers with and without that evidence. Three reviewers completed all five
hundred sixty assignments, producing four hundred ninety-seven approved pairs. We reserved
three hundred sixty-eight for testing. Our formal evaluation is still partial, so we do not
claim retrieval improves accuracy. Follow-up reasoning remains difficult, and valid citations
do not guarantee a correct relationship. The live interface exposes model outputs, source
links, annotation completion, and measured evaluation results."""
    if complete:
        speech = speech.replace(
            "Our formal evaluation is still partial, so we do not\nclaim retrieval improves accuracy.",
            f"Our completed evaluation measured {percent(plain.get('accuracy'))} accuracy without "
            f"retrieval and {percent(rag.get('accuracy'))} with retrieval.",
        )
    (output / "ONE_MINUTE_SCRIPT.md").write_text(
        "# One-minute presentation script\n\n" + speech + f"\n\nWord count: {len(speech.split())}. "
        + ("Complete held-out results; failures remain included.\n" if complete else
           "If the complete experiment finishes, update the partial-evaluation sentence from verified results.\n")
    )
    (output / "evaluation-aggregate.json").write_text(json.dumps(snapshot, indent=2))
    print(f"Rendered submission source: {n}/368 pairs; {len(speech.split())} script words")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    render(json.loads(args.snapshot.read_text()), args.output)
