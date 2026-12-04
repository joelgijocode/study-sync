# Project status

**Current phase:** 8, Release 2 in progress (sessions, attendance, notifications, workspace, analytics, auto-grouping shipped)
**Deployment:** live
- Web: https://study-sync-sigma-five.vercel.app (Vercel)
- API: https://studysync-api-1u1p.onrender.com (Render, free plan; first request after idle is slow)
- Database and auth: Supabase (ECC JWT signing keys, Data API off)

## Completed and tested
- Matching engine (`packages/matching`): six components, hard filters, ranking, grounded explanations, private reliability, group quality + optimizer + baseline, synthetic UW data, benchmark. 51 tests.
- API (`apps/api`): Supabase JWT verification (JWKS + HS256) and local dev sign-in, Postgres schema with Alembic, RLS migration (verified on a Supabase-like schema), UW catalog (53 courses, 283 topics) plus student-added courses (validated, deduplicated, rate limited; enrolled students can add topics), onboarding endpoints, AI drafts (OpenAI structured outputs or heuristic fallback, evidence validation, rate limit), matches, study requests, blocks, groups, member suggestions, dashboard, demo seed. 56 integration tests on real Postgres.
- Web (`apps/web`): landing, sign-in/up, 5-step onboarding (availability grid, AI draft review, manual fallback), dashboard, Discover with course filter, match breakdown page, requests, groups and group detail with health and suggestions, settings (profile, courses, availability, learning profile, privacy, account), responsive layouts. Production build passes; lint and types clean.
- Release 2, part 1: study sessions (schedule from shared free time, RSVP, self check-in from 15 min before to 3 h after, cancel), private post-session feedback stored with the score and config version at the time, attendance feeding the engine's reliability component, in-app notifications (requests, accepts, joins, sessions) with a bell, password reset, account deletion (hands off group ownership; removes the Supabase sign-in when a service-role key is configured), privacy and terms pages, keep-warm workflow. Migration 0004.
- Release 2, part 2: group tasks with due dates and assignees (deadlines), shared notes with pinning, a dashboard deadlines card, a private Progress page (weekly study hours chart, show-up rate, tasks, confidence by course), and "Find me a group": the optimizer partitions every classmate in the course without a group, proposes yours with its health breakdown and a comparison against the naive baseline, then creates the group and invites the members. Migration 0005.
- Tests: 51 engine, 66 API integration, 12 Vitest, 12 Playwright journeys (desktop + mobile), all passing locally.
- CI workflow, Dockerfile, Render blueprint, deployment guide, README with screenshots.

## Remaining
- Release 1: verify sign-up and onboarding on the live app; confirm CI passes on GitHub.
- Release 2: feedback-tuned weights (needs real feedback volume); realtime updates; more universities; email reminders for sessions and deadlines.

## Known limitations
- Not yet verified: the OpenAI provider against the live API (needs a key), the Docker image build, and Supabase sign-up emails.
- Group invitations aren't built; owners use suggestions plus study requests.
- Heuristic extractor applies an intensifier ("really") to every topic in the same sentence.
- Benchmark planted pairs are strongly constructed.

## Owner action required
- Optional: add `SUPABASE_SERVICE_ROLE_KEY` in Render so account deletion also removes the sign-in record.
- Optional: add OPENAI_API_KEY and OPENAI_MODEL in Render to switch from the heuristic extractor to the LLM.
