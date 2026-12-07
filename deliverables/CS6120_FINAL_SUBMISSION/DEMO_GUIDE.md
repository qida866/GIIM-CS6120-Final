# Professor demonstration guide

Current temporary site: https://accountability-trout-celebrate-moore.trycloudflare.com/cs6120

1. Open **Project Overview** without signing in. Point out the real corpus and **Human Annotation Completed**: 560/560 reviews, 497 approved, three rejected; completion and approval rates differ. The test/validation split is 368/129.
2. Open **Event Lab**. In **Demo examples**, select **SAME_EVENT · human-approved validation example** (Taipei travel fair, English/Chinese). Keep **Qwen3:4b**, **Compare both LLM modes**, evidence items 3 and context budget 2,048. The selector loads real articles and original links, not an answer.
3. Click **Inspect encoding** and inspect real token/chunk counts, 1,024 dimensions and cosine similarity. Then click **Analyze pair**. Wait for both model outputs and their timings; no result is hardcoded. The December 7 check returned SAME_EVENT in both modes.
4. Under **Retrieved evidence**, click an original-source citation. IDs and quoted text are validated against retrieval, but that does not prove the relationship correct. Both original input links are also clickable. Six representative original URLs returned HTTP 200 in the December 7 availability check.
5. Select **FOLLOW_UP_EVENT · human-approved validation example** (Phoenix Mars landing versus subsequent ice discovery discussion, English/German). Run the same comparison. The human label is FOLLOW_UP_EVENT; the verified December 7 run returned SAME_EVENT in both modes. Present this honestly as a reasoning error, not a successful classification.
6. Select **UNRELATED_EVENT · human-approved validation example** (Sony talent project versus Sony Fair, English/Chinese). Both modes returned UNRELATED_EVENT in the recorded run. Common brands alone do not establish identity.
7. Open **Corpus Statistics**: distinguish 14,887 articles from 15,317 chunks/vectors and the 33-language historical snapshot. The full-scan timestamp is displayed.
8. Open **Evaluation**: inspect the exact evaluated-pair count, partial/completed status, both modes' metrics, matrices, failures and paired cases. Results refresh every 30 seconds. **Historical smoke results** are explicitly separate; do not describe their scores as the formal study.
9. Open **System Status** and click **Test Model Inference** when idle. It sends a fixed bilingual prompt to the real local Qwen model. Inspect digest, usage, latency and observed GPU residency. Raw model/database access is intentionally unavailable.
10. Annotation editing is not part of anonymous access. Use **Sign In** and an existing reviewer account to inspect saved work; do not change completed labels during the demo. Credentials are shared separately and never placed on the slide.

During formal evaluation, the one-request gate may return busy. Do not repeatedly click or restart services; wait or pause the evaluator between jobs. All three examples are validation inputs and are not counted as held-out test evidence. Model outputs can vary with load/runtime; report actual displayed results.

The interface/API paths are `/cs6120`, `/event-lab`, `/corpus`, `/annotation`, `/evaluation`, `/system-status`. A new tunnel changes only the HTTPS origin. The owner confirmed anonymous Overview and Event Lab access on another physical device. Recheck immediately before grading; no second-device inference or agent-captured browser screenshot is claimed.
