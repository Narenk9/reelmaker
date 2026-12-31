# GIT WORKFLOW: AI implements via PRs, you merge

The AI coding tool works on branches and opens pull requests against your **personal** GitHub repo. **You are the only one who merges.** One PR = one roadmap slice.

## 1. One-time setup (new laptop, ~30 min)
1. **Personal GitHub repo** [`reelmaker`](https://github.com/Narenk9/reelmaker) (**public**, [ADR-0019](adr/0019-public-repo.md)), under your personal account only. No work accounts on this machine.
2. **Connect the tools:**
   - `gh auth login` (GitHub CLI, personal account, HTTPS or SSH).
   - Claude Code: install its GitHub integration if you want it to read PR comments and CI status (other tools such as Codex or Cursor have equivalents). Scope access to **this repo only**.
3. **Copy repo helpers** from this pack:
   - `templates/pull_request_template.md` → `.github/pull_request_template.md`
   - `templates/dependabot.yml` → `.github/dependabot.yml`
   - CI workflow: created during M0 (see KICKOFF).
4. **Protect `main`** (Settings → Branches → rule or ruleset for `main`):
   - [ ] Require a pull request before merging
   - [ ] Require status checks: `private-files`, `web`, `worker`, `schemas-sync`, `db`, `containers`, `graphify` (add `e2e` when M1 creates it)
   - [ ] Require branches to be up to date before merging
   - [ ] Block force pushes and deletions
   - [ ] **Auto-merge disabled**
   - The AI opens PRs under your login, and GitHub won't let you approve your own PR, so required approvals stay off. Your manual merge is the approval.
5. **Secrets:**
   - GitHub Actions secrets for **CI/staging only** (e.g. staging Supabase URL/key, staging R2 test bucket). CI uses `AI_PROVIDER=mock|replay`, so it needs no Gemini key.
   - Production secrets live only in Vercel, Supabase and the worker host.
6. **Cost:** standard GitHub Actions runners are free for public repos. Everything pushed is public: no media, secrets or personal details.

## 2. AI permissions (mirrored in CLAUDE.md and AGENTS.md)
**Allowed:**
- create branches, commit, push to its own branches
- open and update PRs, reply to review comments
- re-run CI, fix failures on the same branch

**Never:**
- push to `main` or merge any PR
- force-push to shared branches
- change branch protection, repo settings, GitHub secrets or Actions permissions
- add collaborators
- commit secrets or golden-set media
- run paid AI outside explicit eval runs

## 3. Branches, commits, PRs
- **Branch names:** `feat/m<N>-<slug>`, `fix/<slug>`, `chore/<slug>`, `spike/<slug>` (spikes never merge into product code; findings go into an ADR/notes PR), `docs/<slug>`.
- **Commits:** Conventional Commits (`feat:`, `fix:`, `test:`, `refactor:`, `docs:`, `chore:`). Small and meaningful. Run `make graph` before the last commit of a PR. The git hook also rebuilds the graph after each commit, so its changes land in the next one.
- **PR scope:** one roadmap slice, ideally ≤ ~400 changed lines excluding generated files. Larger work is split.
- **PR title:** `feat(engine): extend_act preserves pins [M3.2]`.
- **PR body:** the template (what/why, plan item, tests, eval metrics if AI/engine/prompt changed, cost impact, security/privacy checklist, screenshots or video for UI, docs/ADR updates).
- **Draft PRs** for work in progress. Mark ready when `make check` passes locally.
- **Every PR updates the docs it affects:** plan checkbox, CONTEXT terms, ADR (new or superseding) if a decision changed.

## 4. The loop
```
pick slice (you) → AI: branch → failing test → code → refactor → make check
   → push → open PR (template) → CI (private files · licences · lint · types · tests · schema sync · graphify · e2e · eval smoke)
   → AI reviews its own code PR, fixes real problems, then posts a short plain-language summary with the risks
   → you review (laptop / GitHub mobile) → comments → AI fixes on same branch → CI
   → you merge (squash) → main auto-deploys to staging (Vercel + worker) → next slice from fresh main
```
- **Merge method:** squash merge (one commit per slice on `main`), with a PR title that follows Conventional Commits.
- **After merge:** the AI pulls `main` and starts the next slice. It never stacks unmerged work for more than 1–2 PRs.
- **AI review:** every PR that changes code gets an AI code review before you are asked to merge. Nothing the review found is hidden: what was not fixed is listed under risks. It helps your review; it does not replace your merge decision.
- **"Babysit" modes:** if the tool offers a mode that watches the PR and fixes CI and review comments (e.g. Claude Code `/ship` or `/steward` where available), use it. **Merging stays manual.**

## 5. Review checklist (you)
Every PR:
- [ ] Does it match the slice and the ADRs? No silent decision changes.
- [ ] Tests meaningful (golden EDL / property / RLS / contract), not just coverage.
- [ ] No secrets, no real user media, no paid calls in tests.

Extra care, every time these are touched:
- [ ] **RLS policies** and the test proving cross-user isolation
- [ ] **presigned URL** scope and expiry
- [ ] **retention/deletion jobs**
- [ ] **cost cap / kill switch / quotas**
- [ ] OAuth scopes and token handling
- [ ] prompts or model config (eval metrics attached?)

## 6. Releases
- Tag at each milestone: `v0.<M>-M<N>` (e.g. `v0.3-M3`). The production release at M6 is `v1.0.0`.
- Production deploy = merge to `main` + a manual "promote" (Vercel promote + worker image tag) after a staging check on your phone.
- `CHANGELOG.md` generated from PR titles at each tag.

## 7. Cadence (typical)
| When | What |
|---|---|
| Weeknight session (~1.5h) | 1 slice → 1 PR opened. Review the previous PR |
| Lunch (phone) | review/merge PRs, comment fixes |
| Weekend (~4h) | finish the milestone; real-AI eval run (~₹150, staging cap); `/code-review` + `/security-review`; tag |
| Weekly | merge safe Dependabot PRs in a batch; glance at the CI minutes and cost dashboard |

Expected pace: **2–4 merged PRs/week**, a milestone every 2–4 weeks, ~4–5 months to v1.
