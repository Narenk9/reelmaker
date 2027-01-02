# PRIVACY AND SECURITY ([ADR-0014](adr/0014-privacy-retention.md))

## 1. Retention
| Data | Retention |
|---|---|
| Originals (uploads, Drive/Photos copies) | **deleted 7 days after the last project activity** (user can extend once by 7 days, or delete now) |
| Proxies, thumbnails, analyses, embeddings, faces, people names, segment cache | deleted with the originals. **Editing and re-export end here**; finished exports stay |
| Final exported reels + cover | **90 days** after export, then deleted (email reminder 7 days before) |
| Uploaded audio (modes B/C) and its analysis | deleted with the originals |
| Chat messages, versions (EDL JSON without media) | deleted with the project |
| Account, profile, audit log | while the account exists. **Delete account → everything purged within 24h** (the audit log keeps a minimal tombstone) |
| Backups (Supabase Pro daily) | rolling window per Supabase plan. Deleted data ages out of backups |

Retention runs as a scheduled job (`retention_sweep`) with an audit entry per deletion.

## 2. AI data handling
- **Gemini paid tier only.** The paid tier isn't used for training. Prompts are logged for a limited period for abuse monitoring *(verify the period)*.
- Send **proxies/downscaled images only**. **Strip EXIF/GPS.** Send resolved place **names**, never coordinates.
- **Finding faces for the framing happens locally** (YuNet, [ADR-0040](adr/0040-keep-faces-in-the-frame.md)). Only their positions are stored. Nobody is recognised.
- **Identity matching happens locally** (SFace clustering). During media understanding the AI sees face crops labelled "Person A", "Person B". User-given names are used only from the story plan onwards ([ADR-0020](adr/0020-cluster-before-ai.md)). It is never asked to identify real people.
- Files API uploads are deleted right after the call.

## 3. Security controls
- **Auth:** Supabase Auth (Google OAuth + magic link via custom SMTP, e.g. Resend). Allow-list enforced in the database: a sign-up hook refuses uninvited emails, and `is_allowlisted()` guards every read and action except your own profile row, so removing an invite works at once. An account keeps the email it was invited with. No passwords: any sent to the Auth API are dropped. Roles `owner`/`member`.
- **Row-level security on every table.** Workers use the service role, never exposed to the browser.
- **Storage:** private R2 bucket. Access only via **short-lived presigned URLs** (PUT for upload parts, GET for previews and exports, ≤ 15 min, export downloads ≤ 1h). Keys are namespaced by `project_id`.
- **Upload validation:** size and count limits, real-format detection, decoding only in sandboxed workers, ffmpeg/ImageMagick-style inputs never touched by the web tier.
- **Google tokens (Drive/Photos):** requested only when the user chooses that source (incremental consent). **Never persisted.** For Google Photos the token stays in the page and goes along with each request to copy a file ([ADR-0034](adr/0034-google-photos-page-open.md)). Scopes: `drive.file` and `photospicker.mediaitems.readonly` only.
- **Secrets:** Vercel env, Supabase secrets, GCP/Modal secret stores. Never in the repo. Rotated quarterly.
- **Rate limits:** per user on API routes (upload presigns, refinements, exports). Quotas per month.
- **Share links:** random 128-bit token, stored hashed, 7-day expiry, revocable, preview quality only.
- **Audit log:** invites, role changes, rights checkboxes, deletions, admin actions, kill-switch changes.
- **Dependencies:** Dependabot/Renovate. `pip-audit`/`npm audit` in CI. Pinned container base images.
- **Review:** run `/security-review` before each milestone merge.

## 4. User-facing
- **Privacy page** in plain language: what's stored, for how long, which services process it (Supabase, Cloudflare R2, Google Gemini, Vercel, worker host), how to delete.
- **Consent** on the first project: permission from the people in the files, and being 18 or older. Stored with its date and logged.
- **Delete project** (one tap) and **delete account**.
- Fits DPDP (India) / GDPR basics: purpose limitation, minimisation, deletion rights. Legal review is needed only if it goes public.
