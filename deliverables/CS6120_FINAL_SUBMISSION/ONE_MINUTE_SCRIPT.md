# One-minute presentation script

GIIM helps connect multilingual news without confusing a shared topic with the same event.
We classify article pairs as the same event, a linked follow-up, or unrelated events.
Our corpus contains nearly fifteen thousand Wikinews articles across thirty-three languages.
BGE-M3 creates dense embeddings, Qdrant retrieves related reports, and a self-hosted Qwen
model compares answers with and without that evidence. Three reviewers completed all five
hundred sixty assignments, producing four hundred ninety-seven approved pairs. We reserved
three hundred sixty-eight for testing. Our completed evaluation measured 84.51% accuracy without retrieval and 79.62% with retrieval. Follow-up reasoning remains difficult, and valid citations
do not guarantee a correct relationship. The live interface exposes model outputs, source
links, annotation completion, and measured evaluation results.

Word count: 119. Complete held-out results; failures remain included.
