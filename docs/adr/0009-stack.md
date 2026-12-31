# ADR-0009: Next.js + Supabase + R2 + Python workers
Status: Accepted (2026-12-30)

## Decision
Next.js (Vercel) for UI and a thin API. Supabase (Postgres, Auth, Realtime, pgvector). Cloudflare R2 (private, presigned). Python workers in one container image: interactive `worker-api` + batch `worker-batch`. Postgres job queue. Worker host (**Cloud Run vs Modal**) is decided by spike SP5 (cold start, render time, egress): Modal, see [ADR-0027](0027-workers-on-modal.md).
## Consequences
Two languages, with schemas generated from Pydantic to TS. All components have free/cheap tiers.
