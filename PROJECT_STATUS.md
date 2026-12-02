# Project status

**Current phase:** 1 — Establish the project (matching engine done; app scaffolding next)
**Deployment:** not deployed

## Completed and tested
- `packages/matching`: pure-Python matching engine (pydantic only)
  - Six scoring components, hard filters, ranking, explanations grounded in profile data
  - Reliability is private: affects ranking, never exposed in `public_components()`
  - Group formation: quality function Q(G), greedy seeding + local search, naive baseline, member suggestions
  - Synthetic UW dataset (8 real UW course codes) and benchmark CLI
  - 51 pytest tests passing (properties, golden example, filters, grouping constraints)
  - Benchmark: planted-pair recall@5 = 100% (300 students); optimized groups mean Q ≈ 0.58 vs 0.42 baseline

## Remaining (Release 1)
- Next.js app (landing, auth, onboarding, dashboard, discover, profiles, groups)
- FastAPI service, SQLAlchemy models, Alembic migrations, Supabase JWT verification
- AI extraction service (OpenAI + fake provider), confirmation UI
- Connections, groups, CI, Playwright journeys, deployment

## Known limitations
- Planted pairs in the benchmark are strongly constructed; a harder noisy benchmark is planned
- Property tests use seeded random sampling, not Hypothesis

## Owner action required
- Connect a folder on your Mac so the app can be built and run there (this cloud workspace has no network access to install packages)
- Later: Supabase project, OpenAI API key, GitHub repo, Vercel and backend-host accounts
