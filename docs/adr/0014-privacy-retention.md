# ADR-0014: Privacy by design and retention
Status: Accepted (2026-12-30), refined by ADR-0022

## Decision
- Originals deleted 7 days after last activity. Reels after 90 days.
- Face data per project only.
- Gemini paid tier with downscaled media and location data stripped (place names resolved server-side).
- Private bucket + signed URLs, RLS everywhere.
- Google tokens never persisted.
- Consent checkbox, privacy page, delete project/account.
## Consequences
Credible DPDP/GDPR-aware posture for a portfolio. Retention jobs are part of operations.
