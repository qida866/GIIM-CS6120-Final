# One-slide content (16:9)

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

**Measured status (2026-12-07T22:49:16.963867+00:00):** 368/368 paired test records.
Non-RAG accuracy 84.51%; RAG 79.62%.
Full paired run recorded; inspect failed outputs and limitations.

**Challenges:** Follow-up reasoning; irrelevant evidence; unknown dates; safe citations;
shared-host latency. Validation follow-up remains SAME/SAME in both modes.

**Links / footer:**
- Source (private): https://github.com/qida866/GIIM-CS6120-Final
- Demo: https://accountability-trout-celebrate-moore.trycloudflare.com/cs6120
- Data: https://huggingface.co/datasets/Fumika/Wikinews-multilingual
- BGE-M3: https://arxiv.org/abs/2402.03216
- Qwen3: https://arxiv.org/abs/2505.09388
- RAG: https://arxiv.org/abs/2005.11401

Use linked short labels or QR codes for long URLs; keep the complete links in speaker notes.
