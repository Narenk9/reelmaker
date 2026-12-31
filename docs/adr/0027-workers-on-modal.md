# ADR-0027: Workers run on Modal
Status: Accepted (2027-01-01)

Refines [ADR-0009](0009-stack.md).

## Context
The design left the choice between Cloud Run and Modal to a spike. In [SP5](../spikes/SP5.md) both met every speed target on equal hardware. Modal's list price for a 1080p reel is about a third of Cloud Run's, and it includes $30 of compute and 1 TiB of outgoing data a month.
## Decision
- `worker-api` and `worker-batch` run on **Modal**, from the same container image that CI tests.
- Hosting code stays in a thin layer, so the image can still run on Cloud Run.
- A workspace spend limit is set in Modal before M1 deploys anything.
- The region is left to Modal unless M1 shows it is too slow from India.
## Consequences
- Jobs must survive being interrupted. They are already idempotent and retried.
- One more account and access key to protect, kept in Modal's and GitHub's secret stores.
- Wake-up time is measured again in M1 with the real image.
