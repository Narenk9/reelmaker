# ADR-0010: Gemini for all AI roles, behind an adapter, with an evaluation harness
Status: Accepted (2026-12-30)

## Decision
v1 uses Gemini: 3.5 Flash-Lite (understanding, notes, self-check, refinement) and 3.8 Flash (director). A `ModelProvider` adapter, model IDs in config, Mock/Replay providers, cost ledger. A **golden-set evaluation harness** gates any model or prompt change. Paid tier only. Non-LLM CPU models handle faces, embeddings, quality and music.
## Consequences
One vendor and one set of privacy terms. Vendor swaps are evidence-based. Watch the 2027-01-01 price change and the 2027-05-07 retirement of 3.1 Flash-Lite.
