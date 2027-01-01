# Supabase

Migrations, row-level security tests and the local configuration. `make check-db` runs the tests.

## Try sign-in locally
1. `supabase start`, then put its `API_URL` and `PUBLISHABLE_KEY` in `apps/web/.env.local` (names in `.env.example`), with any `CONTACT_EMAIL`.
2. Invite an address in Studio's SQL editor (http://127.0.0.1:54323): `insert into allowlist (email) values ('you@example.test');`
3. Run `pnpm --filter web dev` and open http://127.0.0.1:3000. Emails arrive at http://127.0.0.1:54324, not in a real inbox.

The tests expect an empty database: run `supabase db reset` before `supabase test db`.

To make someone the owner: `update profiles set role = 'owner' where email = '…';`

## Hosted projects
`config.jsonc` covers local only. A hosted project also needs these under Authentication, or sign-in won't be invite-only or won't work:
- the "Before user created" hook set to `public.hook_require_invite`
- email confirmation on
- `templates/sign_in.html` as both the "Confirm signup" and "Magic link" emails, with our own SMTP
- the site URL, the redirect URLs and the Google provider
