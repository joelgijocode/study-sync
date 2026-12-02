# Project status

**Current phase:** 7, Release 1 built and tested locally; deployment waiting on owner accounts
**Deployment:** not deployed

## Completed and tested
- Matching engine (`packages/matching`): six components, hard filters, ranking, grounded explanations, private reliability, group quality + optimizer + baseline, synthetic UW data, benchmark. 51 tests.
- API (`apps/api`): Supabase JWT verification (JWKS + HS256) and local dev sign-in, Postgres schema with Alembic, RLS migration (verified on a Supabase-like schema), UW catalog (24 courses, 130 topics), onboarding endpoints, AI drafts (OpenAI structured outputs or heuristic fallback, evidence validation, rate limit), matches, study requests, blocks, groups, member suggestions, dashboard, demo seed. 40 integration tests on real Postgres.
- Web (`apps/web`): landing, sign-in/up, 5-step onboarding (availability grid, AI draft review, manual fallback), dashboard, Discover with course filter, match breakdown page, requests, groups and group detail with health and suggestions, settings (profile, courses, availability, learning profile, privacy, account), responsive layouts. Production build passes; lint and types clean.
- 7 Playwright journeys pass locally (desktop + mobile); 5 Vitest tests.
- CI workflow, Dockerfile, Render blueprint, deployment guide, README with screenshots.

## Remaining
- Release 1: deploy and verify the live app (needs the accounts below); run CI on GitHub for the first time.
- Release 2: sessions, attendance, tasks, deadlines, notes, analytics, realtime, advanced group optimization (auto-grouping endpoint), feedback-tuned weights, more universities.

## Known limitations
- Not yet verified: the OpenAI provider against the live API (needs a key), the Docker image build, and Supabase sign-up emails.
- Group invitations aren't built; owners use suggestions plus study requests.
- Heuristic extractor applies an intensifier ("really") to every topic in the same sentence.
- Benchmark planted pairs are strongly constructed.

## Owner action required
1. Create a GitHub repo (empty) and tell me its name, so the code can be pushed.
2. Supabase project: send the Project URL and anon key (not the service-role key).
3. Render and Vercel accounts connected to GitHub (steps in docs/DEPLOYMENT.md).
4. Optional: an OpenAI API key, entered directly in Render's dashboard.
