# PRODUCTION READINESS ([ADR-0015](adr/0015-production-ready-definition.md))

"Production-ready" means every item below is true and demonstrable.

## 1. Reliability
- [ ] Every job is **idempotent** (`idempotency_key`), has a **timeout**, and is **retried with exponential backoff** (max attempts per type).
- [ ] Exhausted jobs → `dead` status → **admin dead-letter page** with retry.
- [ ] **Sweeper** every 5 min: stale locks re-queued, stuck projects surfaced.
- [ ] **Partial failure:** a bad file is skipped with a clear message, and the project continues.
- [ ] AI calls: retry on 429/5xx; schema-validation failure → one retry with a repair prompt → friendly error.
- [ ] **SLOs** (measured monthly on the admin dashboard):
  - ≥ 98% of projects reach a first cut
  - p95 time to notes ≤ 6 min (target 4)
  - p95 time to first cut ≤ 7 min of processing (target 5)
  - p95 refinement preview ≤ 30s (target 20)
  - p95 export ≤ 4 min (target 3)

## 2. Observability
- [ ] **Sentry** (free tier) in web + workers, with release tagging.
- [ ] **Structured JSON logs** with `project_id`, `job_id`, `version_id`, `user_id` (hashed) on every line.
- [ ] Per job: duration, outcome, cost (tokens, ₹) → `jobs` + `cost_ledger`.
- [ ] **Admin dashboard:** reels made, active users, failures by type, p50/p95 per stage, **₹ spent this month vs cap**, AI cost per reel.
- [ ] Alerts (email): cap at 80%/100%, dead-letter growth, error-rate spike, retention job failure.

## 3. Testing
- [ ] **Unit:** solver (golden EDLs + property tests), op application, music window selection, crop-path smoothing, schema validation.
- [ ] **Contract:** Gemini adapter vs recorded responses (`ReplayProvider`). No paid calls in CI.
- [ ] **Integration:** worker pipeline on fixture media with a local Supabase (CLI) + MinIO/R2 test bucket + MockProvider.
- [ ] **Evaluation harness:** golden set ([EVALUATION.md](EVALUATION.md)). CI smoke test on 1 folder (replay). Full run before release.
- [ ] **E2E:** Playwright on a mobile viewport: sign in (test user) → upload fixtures → brief → notes → first cut → refine (chat + drag) → export (mock render quality).
- [ ] Coverage: domain/engine ≥ 90%. Overall meaningful, not vanity.

## 4. Delivery
- [ ] **GitHub Actions:** lint (ruff, eslint), types (pyright, tsc), tests, schema-sync check, eval smoke test, Graphify rebuild check, `pip-audit`/`npm audit`.
- [ ] **Vercel preview deployment per PR**, connected to **staging**.
- [ ] Environments: **local** (Supabase CLI, mock AI) → **staging** (separate free Supabase project + R2 bucket + real AI with a low cap) → **production**.
- [ ] Migrations versioned in `supabase/migrations`, applied by CI to staging then production. Never manual.
- [ ] Container images built and tagged per commit. Deployed by CI. Rollback = previous tag.
- [ ] **Feature flags** (`app_settings`): drive_import, photos_import, parallax, stabilization, share_links.

## 5. Operations
- [ ] Supabase Pro **daily backups** + **one restore drill** before launch (documented).
- [ ] **Runbooks** in `docs/runbooks/`: Gemini outage/429 storm · cost cap reached · stuck/dead jobs · R2 errors · delete a user's data on request · rotate secrets · restore from backup.
- [ ] **Kill switch** for paid calls. Monthly cap. Per-user quotas and rate limits.
- [ ] Retention jobs verified (test project expires on schedule in staging).

## 6. UX quality bar
- [ ] Works on recent iOS Safari, Android Chrome and desktop browsers. Upload resumes after switching apps.
- [ ] Accessibility basics (contrast, labels, focus, keyboard on desktop).
- [ ] Every error is human-readable with a next step. No silent failure.
- [ ] Privacy page, consent and delete flows live.
