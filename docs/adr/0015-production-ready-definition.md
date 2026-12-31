# ADR-0015: Definition of production-ready
Status: Accepted (2026-12-30)

## Decision
Production-ready = the checklist in PRODUCTION_READINESS.md:
- reliability (idempotent jobs, retries, dead letters, SLOs)
- observability (Sentry, structured logs, cost dashboard, alerts)
- testing (golden EDLs, contract, eval harness, Playwright E2E)
- delivery (CI, previews, staging, migrations, flags)
- operations (backups + restore drill, runbooks, kill switch)
- UX bar
