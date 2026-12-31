# BUDGET (₹3,000/month cap; ~₹88/USD; researched 2026-12-30, verify)

## 1. Monthly cost at 30 reels/month (after launch)
| Item | Service | ₹/month |
|---|---|---|
| Web hosting | Vercel Hobby (personal/non-commercial terms; Pro if ever commercial) | 0 |
| DB + Auth + Realtime + pgvector | **Supabase Pro** ($25) | ~2,200 |
| Storage | Cloudflare R2: 10 GB free, then ~$0.015/GB-month; **no egress fees** | 0–30 |
| Workers | Cloud Run (free allowances) or Modal ($30 free credit) | 0 |
| Data transfer out of GCP (workers → R2) | ~15–30 GB if on GCP. Lower on Modal *(verify)* | 0–300 |
| **AI (Gemini paid)** | ~₹25/reel (₹20–40 range) | **600–1,200** |
| Email (magic links, "ready") | Resend free tier | 0 |
| Errors | Sentry free | 0 |
| Domain | optional | ~80 |
| **Total** | | **≈ 2,900–3,800 uncapped → held ≤ 3,000 by the ₹700 AI cap** |

**During development (M0–M5): Supabase Free + mock/replay AI + your own media → ~₹100–300/month.** Upgrade to Pro at launch (M6).

## 2. AI cost per reel (detail)
| Step | Model | Tokens (in/out) | ₹ |
|---|---|---|---|
| Media understanding | 3.5 Flash-Lite | ~105k / 15k | ~6–9 |
| Director's notes | 3.5 Flash-Lite | ~10k / 1k | ~1 |
| Story plan | 3.8 Flash ($1.50 in / $7.50 out from 2027-01-01) | ~35–60k / 4–10k | ~8–15 |
| Self-check | 3.5 Flash-Lite | ~15–35k / 1k | ~1–2 |
| 5 refinements | 3.5 Flash-Lite (cached context) | ~3–15k / 1k each | ~1–5 |
| **Total** | | | **≈ ₹20–30** |

## 3. Controls (in code)
- **₹3,000 covers everything**, including staging and evaluation runs ([ADR-0021](adr/0021-one-cap-for-all-spend.md)).
- **Monthly AI cap** (default ₹700, about 28 reels at ₹25). New AI jobs are refused with a friendly message when reached. Owner can raise it.
- **Quotas:** members 3 reels/month and 5 refinements per reel (configurable). Owner higher.
- **Analysis cache** (checksum) means refinements never re-analyse. **Pre-filter** bad or duplicate media before AI.
- **Kill switch** for all paid calls. **Budget alerts** in GCP/Modal/Cloudflare. **Prepaid / spend limits** wherever offered.
- **Retention** keeps R2 under ~10–30 GB resident.

## 4. What would raise cost (and the lever)
| Driver | Lever |
|---|---|
| More reels/users | quotas; cheaper R1 model (2.5 Flash-Lite) if eval allows |
| Gemini price changes | model config + eval harness for swaps |
| GCP egress | Modal workers, or keep working files close to compute |
| AI-generated hero shots (future) | paid add-on per reel, never default |
