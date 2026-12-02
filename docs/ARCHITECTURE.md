# Architecture

## Repository layout

```
packages/matching/       pure-Python engine: models, schedule math, components, scoring, grouping, synthetic data, benchmark
apps/api/                FastAPI service
  app/core/              config, JWT verification, error envelope, JSON logging
  app/models/            SQLAlchemy models (profiles.id = Supabase auth user id)
  app/schemas/           Pydantic request/response models
  app/services/          business logic: profiles, matching bridge, connections, groups
  app/ai/                extractor interface, OpenAI provider, heuristic provider, validation
  app/api/v1/routes/     thin HTTP layer
  alembic/               migrations (0001 schema, 0002 RLS on Supabase)
  scripts/               seed (catalog + demo data), OpenAPI export
apps/web/                Next.js App Router frontend
  src/app/               routes: landing, auth, onboarding, (app)/dashboard|discover|students|groups|requests|settings
  src/components/        design-system primitives and the app shell
  src/features/          matching, profile editors, groups, requests
  src/lib/               auth (Supabase or dev), typed API client + React Query hooks, formatting
  e2e/                   Playwright journeys
```

## Key decisions

| Decision | Why |
|---|---|
| Matching is deterministic code, not an LLM | Scores must be explainable, testable and reproducible. The LLM only structures self-descriptions. |
| Explanations are generated from component evidence | Every sentence traces back to profile data; nothing is invented. |
| Weights live in `matching_configs` and each result carries `config_version` | Weights can be tuned and compared without code changes. |
| Reliability is a private component | It improves ranking but is never returned by the API (`public_components()`). |
| Group quality includes the weakest pair and a shared window | Avoids groups built from one great pair plus a poor fit, or groups that can't meet. |
| All app reads and writes go through FastAPI | One place for authorization. The API connects with a privileged role, so it never relies on RLS alone; RLS is defense in depth. |
| AI evidence must be a substring of the student's text | Cheap, strong guard against hallucinated ratings. |
| Heuristic extractor as fallback | The product works without an API key, and tests never call a paid service. |
| Availability stored as weekly wall-clock minutes in the university's timezone | Recurring free time doesn't shift with DST; concrete datetimes are only needed when scheduling a session. |
| Scores computed on request, no cache table yet | Per-course pools at one university are small (milliseconds). `match_scores` caching is planned for scale. |
| Local development sign-in | The full app runs and is end-to-end tested without a Supabase project. Disabled in production by config validation. |

## Request flow: Discover

1. The browser sends `GET /api/v1/matches?course_id=…` with the Supabase access token.
2. FastAPI verifies the token and loads the viewer's profile.
3. SQL selects onboarded, discoverable classmates at the same university who share a course.
4. Profiles and blocks are converted to engine `Student` objects; the active config is loaded.
5. `rank_matches` applies hard filters, scores each pair and sorts.
6. The response includes public components, reasons, shared courses, overlapping slots and help topics.

## Security checklist

- JWT signature, expiry, audience and issuer verified on every request (JWKS for asymmetric keys, shared secret for legacy HS256).
- Ownership checks on drafts and connections; membership checks on group details and suggestions; 404 instead of 403 where existence would leak.
- Hidden, other-university and blocked students are unreachable through every endpoint.
- Secrets only in environment variables; `.env*` git-ignored; the OpenAI key exists only on the API.
- Input validation with Pydantic (and DB check constraints); one error envelope; no stack traces to clients.
- AI: rate limited per user, timeouts with one retry, prompt version recorded, only the user's own text sent.
