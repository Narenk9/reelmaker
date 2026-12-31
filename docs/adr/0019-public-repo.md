# ADR-0019: Public GitHub repo
Status: Accepted (2026-12-31)

## Context
The design assumed a private repo with a protected `main`. GitHub offers branch protection on private repos only on paid plans.
## Decision
`reelmaker` is a **public** repo. `main` requires a PR and passing checks. Required approvals stay off, because PRs are opened under the owner's own login; the owner's manual merge is the approval.
## Consequences
Protection is free and the build log is portfolio evidence. Everything pushed is public, so media, secrets and personal details never go in.
