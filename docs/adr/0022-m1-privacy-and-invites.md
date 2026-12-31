# ADR-0022: Privacy basics in M1; editing ends with the media; email invites only
Status: Accepted (2026-12-31)

Refines [ADR-0006](0006-auth.md) and [ADR-0014](0014-privacy-retention.md).

## Decision
- Consent, 7-day media deletion, delete project/account and a short privacy page ship in **M1**, when friends first upload real media.
- When media is deleted, old versions can no longer be edited or re-exported. The UI says so in advance.
- Invites are by email only. There are no invite codes in v1.
## Consequences
M1 grows slightly. The owner needs a friend's email address to invite them.
