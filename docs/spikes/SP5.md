# SP5 findings: worker hosting (2026-12-31)

**Outcome: both hosts meet the speed targets. Modal is recommended because it costs less and includes more. The owner decides (proposed [ADR-0027](../adr/0027-workers-on-modal.md)).**

## Test
The same container and the same generated clips on both hosts, with 4 physical cores (8 vCPU) and 8 GiB of memory. No personal media was used. Cloud Run ran in `us-central1`. Modal chose its own region. Times are seen from the owner's laptop in India.

| Work | Modal | Cloud Run | Cloud Run at half size | Target |
|---|---|---|---|---|
| 9s preview at 480p, server awake | 2.0 to 2.3s | 1.9s | 2.7s | 30s |
| 9s preview at 480p, server waking up | 4.5 to 9.4s (3 tries) | 2.7 to 5.6s (4 tries) | not measured | 30s |
| 60s reel at 1080p | 24.4 to 24.8s | 22.9 to 25.8s | 46.9 to 48.8s | 180s |
| 5s 4K HDR clip to 1080p | 5.9 to 7.0s | 6.2 to 6.9s | 12.0 to 12.5s | none |

## Cost
| | Modal | Cloud Run |
|---|---|---|
| One 60s reel at 1080p (compute, list price) | about $0.0017 | about $0.0051 |
| Free each month | $30 of compute | 180,000 vCPU-seconds and 360,000 GiB-seconds |
| Data sent out | 1 TiB a month included, then $0.04 per GiB | 1 GiB a month free within North America, then charged |

Prices are from [Modal](https://modal.com/pricing) and [Cloud Run](https://cloud.google.com/run/pricing) on 2026-12-31. The Cloud Run figure uses request-based billing. Modal billed $0 for the test.

## Limits of this test
- Generated clips are easier to encode than real footage, so real reels will take longer. The comparison between hosts still holds.
- Cloud Run's wake-ups were forced by sending 5 requests at once, soon after a deployment. A server that has been idle for hours may take longer.
- The real worker image will be larger, with AI models inside, so wake-ups will be slower on both. Measure again in M1.
- Modal can interrupt a running job. Our jobs are idempotent and retried, so this costs time, not data. Avoiding interruptions costs 3 times as much.
- Choosing a Modal region, such as one near India, costs 1.15 to 1.75 times as much.
