# Project status

**Current phase:** 7, Release 1 deployed; verifying production journeys
**Deployment:** live
- Web: https://study-sync-sigma-five.vercel.app (Vercel)
- API: https://studysync-api-1u1p.onrender.com (Render, free plan; first request after idle is slow)
- Database and auth: Supabase (ECC JWT signing keys, Data API off)

## Completed and tested
- Matching engine (`packages/matching`): six components, hard filters, ranking, grounded explanations, private reliability, group quality + optimizer + baseline, synthetic UW data, benchmark. 51 tests.
- API (`apps/api`): Supabase JWT verification (JWKS + HS256) and local dev sign-in, Postgres schema with Alembic, RLS migration (verified on a Supabase-like schema), UW catalog (53 courses, 283 topics) plus student-added courses (validated, deduplicated, rate limited; enrolled students can add topics), onboarding endpoints, AI drafts (OpenAI structured outputs or heuristic fallback, evidence validation, rate limit), matches, study requests, blocks, groups, member suggestions, dashboard, demo seed. 56 integration tests on real Postgres.
- Web (`apps/web`): landing, sign-in/up, 5-step onboarding (availability grid, AI draft review, manual fallback), dashboard, Discover with course filter, match breakdown page, requests, groups and group detail with health and suggestions, settings (profile, courses, availability, learning profile, privacy, account), responsive layouts. Production build passes; lint and types clean.
- 8 Playwright journeys pass locally (desktop + mobile); 5 Vitest tests.
- CI workflow, Dockerfile, Render blueprint, deployment guide, README with screenshots.

## Remaining
- Release 1: verify sign-up and onboarding on the live app; confirm CI passes on GitHub.
- Release 2: sessions, attendance, tasks, deadlines, notes, analytics, realtime, advanced group optimization (auto-grouping endpoint), feedback-tuned weights, more universities.

## Known limitations
- Not yet verified: the OpenAI provider against the live API (needs a key), the Docker image build, and Supabase sign-up emails.
- Group invitations aren't built; owners use suggestions plus study requests.
- Heuristic extractor applies an intensifier ("really") to every topic in the same sentence.
- Benchmark planted pairs are strongly constructed.

## Owner action required
- Sign up on the live site and complete onboarding to verify the production journey.
- Optional: add OPENAI_API_KEY and OPENAI_MODEL in Render to switch from the heuristic extractor to the LLM.
