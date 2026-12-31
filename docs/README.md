# reelmaker: AI music-driven reel editor (design pack)

> Turn a trip's photos and clips into a polished **60-second Instagram Reel / YouTube Short**, edited to the beat of one song. **The AI is the editor; you are the creative director.**

This folder is a **self-contained design pack**. Copy it into an empty repo on a new machine, open Claude Code, and paste the prompt from [`KICKOFF.md`](KICKOFF.md). Every decision and its reasoning is recorded here, so the original design conversation is not needed.

Status: **design complete (2026-12-30); M0 in progress.**

## The product in 30 seconds
1. Sign in (Google or magic link; invite-only).
2. Bring media: upload from the device, or pick from **Google Drive** / **Google Photos**.
3. Pick a song (a royalty-free library by default) and answer a 5-part brief (mood, story style, who to feature, pacing, anything else).
4. Optional **director's notes**: "I found 4 people (who's who?), 3 places, best moments: sunset, boat ride. Plan: arrival → adventure → sunset finale." Tweak it or skip.
5. Get a **first cut in about a minute**. Refine with **plain sentences** ("make the beach part longer") or by **dragging a photo into the story strip**. Every change is a new version, with undo and A/B comparison.
6. **Export**: 1080×1920 MP4 (with or without audio depending on the music mode), a cover frame, and a credit line. Share via the phone's share sheet.

## Read in this order
| # | Document | What it answers |
|---|---|---|
| 1 | [PRD.md](PRD.md) | What, for whom, scope, definition of done |
| 2 | [CONTEXT.md](CONTEXT.md) | Glossary (use these terms in code) |
| 3 | [ARCHITECTURE.md](ARCHITECTURE.md) | Components, deployment, key flows |
| 4 | [ERD.md](ERD.md) | Supabase schema + row-level security |
| 5 | [EDIT_ENGINE.md](EDIT_ENGINE.md) | Director plan → constraint solver → EDL; edit operations |
| 6 | [AI_MODELS.md](AI_MODELS.md) | Gemini roles, adapter, prompts, evaluation harness |
| 7 | [MEDIA_PIPELINE.md](MEDIA_PIPELINE.md) | Ingest, formats, proxies, analysis, render |
| 8 | [MUSIC.md](MUSIC.md) | Library, 3 music modes, analysis, licensing |
| 9 | [UX.md](UX.md) | Screens and interactions |
| 10 | [PRIVACY_SECURITY.md](PRIVACY_SECURITY.md) | Retention, AI data handling, security controls |
| 11 | [PRODUCTION_READINESS.md](PRODUCTION_READINESS.md) | SLOs, observability, CI/CD, runbooks |
| 12 | [BUDGET.md](BUDGET.md) | ₹3,000/month cost model and caps |
| 13 | [EVALUATION.md](EVALUATION.md) | Quality metrics, golden set |
| 14 | [ROADMAP.md](ROADMAP.md) | Milestones M0–M6 |
| 15 | [DEV_PROCESS.md](DEV_PROCESS.md) | Claude Code workflow, skills, Graphify, testing |
| 15a | [GIT_WORKFLOW.md](GIT_WORKFLOW.md) | Personal GitHub repo, AI opens PRs per slice, you merge; branch protection; PR template |
| 16 | [RISKS.md](RISKS.md) | Risks and mitigations |
| 17 | [RESOURCES.md](RESOURCES.md) | Repos, models, docs |
| 18 | [adr/](adr/) | Architecture Decision Records |
| — | [CLAUDE.md](CLAUDE.md), [AGENTS.md](AGENTS.md) | Rules for coding agents (copy to repo root) |
| — | [KICKOFF.md](KICKOFF.md) | First prompt for Claude Code on the new machine |

## Stack at a glance
Next.js (Vercel) · Supabase (Postgres, Auth, Realtime, pgvector) · Cloudflare R2 · Python workers (Cloud Run or Modal; a spike decides) · Gemini (3.5 Flash-Lite + 3.8 Flash) behind a `ModelProvider` adapter · SigLIP2 + YuNet/SFace + Beat This! + All-In-One on CPU · ffmpeg · Graphify knowledge graph for agents.

## Note on prices, models and APIs
Prices, model names, free tiers and Google API rules were researched on **2026-12-30**, partly from third-party pages. **Re-verify them on official pages before building or spending money.** Items marked *(verify)* are known to be uncertain.
