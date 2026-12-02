# StudySync

**Explainable study-partner matching for university students.** StudySync ranks classmates by
overlapping free time, complementary strengths, shared courses, goals and study preferences, and
shows exactly why each match makes sense. Launching first for the University of Washington.

![Match breakdown](docs/screenshots/match-breakdown.png)

## What it does

- **Onboarding**: courses with a goal per course, a drag-to-paint weekly availability grid, study preferences, and a learning profile.
- **AI-assisted learning profiles**: students describe strengths and struggles in their own words; an LLM maps the text onto each course's topic list. Every rating must quote the student's text, unknown topics are rejected, and nothing is saved until the student confirms. Manual entry is always available.
- **Discover**: classmates ranked by a deterministic, versioned scoring function, with a per-factor breakdown and explanations generated from the two profiles.
- **Study requests**: send, accept, decline, withdraw; block and unblock.
- **Study groups**: create or join groups of 3–5; member suggestions are ranked by how much each person improves the *whole group*, and a group-health panel flags groups with no shared time slot.

## The matching engine

`packages/matching` is a pure Python package (pydantic only: no web framework, database or network).

| Factor | Weight | How it's computed |
|---|---:|---|
| Schedule overlap | 25% | Intersects weekly availability; counts blocks of 60+ min; minutes / 180, capped at 1 |
| Complementary strengths | 20% | Topics where one student is 4–5 and the other 1–2; rewards two-way help |
| Shared courses | 15% | Shared courses / the smaller course list |
| Learning goals | 15% | Similarity of pass / solid / mastery goals in shared courses |
| Reliability | 15% | Bayesian-smoothed attendance, geometric mean; **ranks only, never shown** |
| Study preferences | 10% | Environment overlap (Jaccard) and group-size fit |

```
S(a,b)  = Σ wᵢ·sᵢ(a,b) / Σ wᵢ
c(a,b)  = min(1, (t_ab + t_ba)/K) · (0.5 + 0.5·min(t_ab,t_ba)/max(t_ab,t_ba))     K = 3, 0 when neither can help
r       = (attended + α·p) / (scheduled + α)                                       p = 0.8, α = 5
Q(G)    = 0.40·C_mean + 0.20·C_min + 0.25·W + 0.15·V                               group quality
```

Group formation uses greedy seeding (hardest-to-place students first) plus local search over moves and swaps, and is benchmarked against a naive "fill with top pairwise matches" baseline:

```
$ python -m studysync_matching.benchmark
Planted-pair recovery: 300 students, 30 planted pairs
  recall@5 = 100.0%   mean partner rank = 1.00
Course     Pool  Mean Q opt   base  Worst Q opt   base  Violations opt  base
CSE 121     103       0.583  0.409        0.428  0.225               0    21
STAT 311    117       0.604  0.423        0.462  0.284               0    25
...
```

"Violations" are groups with no shared hour-long time slot. The planted pairs in this benchmark are deliberately strong; a noisier benchmark is on the roadmap.

## Architecture

```
Browser ──► Next.js (Vercel) ──HTTPS + JWT──► FastAPI (Render) ──► Postgres (Supabase)
   │                                            ├─ matching engine (pure Python package)
   └── Supabase Auth (sign-in, JWT)             └─ AI service ──► OpenAI (server-side key only)
```

- The browser talks to Supabase only to sign in. Every read and write goes through FastAPI, which verifies the Supabase JWT (signature, expiry, audience, issuer) and enforces ownership and group membership in code.
- Row-level security is enabled on every table as a second line of defense (migration `0002`, applied only on Supabase).
- The AI service sits behind a `LearningProfileExtractor` interface with an OpenAI implementation and a deterministic heuristic fallback, so the app works and tests run without an API key.
- Frontend types are generated from FastAPI's OpenAPI spec (`openapi-typescript`), so API and UI can't drift apart.

More detail: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Tech stack

Next.js 16 (App Router) · React 19 · TypeScript · Tailwind CSS 4 · Radix UI · TanStack Query · FastAPI · Pydantic · SQLAlchemy 2 · Alembic · PostgreSQL · Supabase Auth · OpenAI structured outputs · Pytest · Vitest · Playwright · GitHub Actions

## Running locally

Requirements: Python 3.11+, Node 20+, PostgreSQL 14+.

```bash
# database
createdb studysync

# API (http://localhost:8000, docs at /docs)
cd apps/api
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
cp ../../.env.example .env            # defaults work for local development
alembic upgrade head
python -m scripts.seed --demo 80      # UW catalog + 80 synthetic students
uvicorn app.main:app --reload

# Web (http://localhost:3000)
cd apps/web
npm install
npm run dev
```

Without Supabase variables the web app uses a **local development sign-in** (email only, issued by the API when `DEV_AUTH_ENABLED=true`; refused in production).

## Tests

```bash
cd packages/matching && pytest     # 51 engine tests: properties, golden example, grouping
cd apps/api && pytest              # 40 integration tests against real Postgres
cd apps/web && npm test            # Vitest unit tests
cd apps/web && npm run e2e         # Playwright journeys (API + web running)
```

The end-to-end suite covers sign-up and onboarding, persistence after refresh, ranking and grounded explanations, study requests, group creation and joining, auth redirects, and mobile layout.

## Deployment

See [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md). Vercel hosts the frontend, Render runs the API from `apps/api/Dockerfile` (`render.yaml`), and Supabase provides Postgres and Auth.

## Screenshots

| Discover | AI learning profile review |
|---|---|
| ![Discover](docs/screenshots/discover.png) | ![AI review](docs/screenshots/ai-review.png) |
| **Availability** | **Mobile** |
| ![Availability](docs/screenshots/availability.png) | ![Mobile](docs/screenshots/mobile.png) |

## Data and privacy

All development and demo data is synthetic. Other students see name, major, year, bio, courses, preferences and strengths (topics rated 4–5); never email, weak topics or attendance. Only a student's own text and their courses' topic names are sent to the LLM.

StudySync is a student portfolio project and is not affiliated with the University of Washington. Course topics are typical course content, not official syllabi.
