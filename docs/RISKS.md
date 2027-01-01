# RISKS

| # | Risk | L | I | Mitigation |
|---|---|---|---|---|
| R1 | **Edit quality feels generic** | M | H | Director/solver split; editing principles checklist; golden-set eval; 👍/👎 loop; small vocabulary done well |
| R2 | **Refinement misunderstands requests** | M | H | Typed ops; selected-slot context; `find_media` retrieval; clarifying question; golden refinement tests ≥ 90% |
| R3 | **Refinement latency > 20s** (cold starts) | M | M | Warm interactive worker on Modal; segment cache; wake-ups took 4 to 9s in SP5, measure again in M1 with the real image |
| R4 | **Budget overrun** | M | H | Monthly AI cap, quotas, kill switch, analysis cache, pre-filter, retention; dev on mocks |
| R5 | **Gemini price changes / model retirement** | H | M | Model IDs in config; eval harness; avoid 3.1 Flash-Lite; budget headroom |
| R6 | **Phone media edge cases** (HEIC, HEVC, HDR, variable fps, rotation, huge files) | H | M | Robust ingest with ffprobe; proxies; fixture library of weird files in tests |
| R7 | **Mobile upload failures** | M | M | Uppy multipart + retries when the page or connection returns; "keep this page open" note ([SP6](spikes/SP6.md)); iPhone test before inviting friends; Drive/Photos server-side import |
| R8 | **Google OAuth/Picker policy changes** | M | M | `drive.file` + Photos Picker only; testing mode ≤ 100 users; adapters behind flags |
| R9 | **Music licensing confusion** | M | M | Mode C by default, recommending the no-audio export; clear warnings; licence snapshots for library tracks; never claim platform songs are free |
| R10 | **Privacy incident** (friends' photos) | L | H | RLS, private bucket, signed URLs, retention, location stripped, paid AI tier, audit log, security review |
| R11 | **Face-model licensing** | M | L | YuNet (MIT) + SFace (Apache-2.0); avoid InsightFace weights; recheck SFace data terms |
| R12 | **Supabase Free limits during dev** (pause, 50 MB file cap) | H | L | Files in R2 anyway; keep-alive; Pro at launch |
| R13 | **Scope creep** | H | H | PRD non-goals; milestone exits; ADR required for scope changes |
