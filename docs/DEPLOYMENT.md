# Deployment

Three hosted services, all with free tiers: **Supabase** (Postgres + Auth), **Render** (FastAPI), **Vercel** (Next.js).

## 1. Supabase

1. Create a project at supabase.com. Note the **Project URL** and the **anon public key** (Project Settings → API).
2. Database connection string: use the **Session pooler** URI (works over IPv4 from Render). Replace `[YOUR-PASSWORD]`.
3. JWT: new projects sign tokens with asymmetric keys and the API verifies them through JWKS using `SUPABASE_URL`. If the project still uses the legacy shared secret, also copy the **JWT secret** into `SUPABASE_JWT_SECRET`.
4. Authentication → URL Configuration: set the Site URL to your Vercel URL and add `https://<your-vercel-domain>/onboarding` and `https://<your-vercel-domain>/reset-password` as redirect URLs.

## 2. Render (API)

1. New → Blueprint → select the GitHub repo. Render reads `render.yaml`.
2. Fill the secret env vars:
   - `DATABASE_URL`: Supabase session pooler URI
   - `SUPABASE_URL`: e.g. `https://abcd.supabase.co`
   - `SUPABASE_JWT_SECRET`: only for legacy-secret projects
   - `CORS_ORIGINS`: `["https://<your-vercel-domain>"]`
   - `OPENAI_API_KEY`, `OPENAI_MODEL`: optional; without them the heuristic extractor is used
   - `SUPABASE_SERVICE_ROLE_KEY`: optional; lets "Delete account" also remove the Supabase sign-in record. Server-only, never in Vercel.
3. Each deploy runs `alembic upgrade head` and seeds the catalog. To add demo students once: Render Shell → `python -m scripts.seed --demo 80`.
4. Check `https://<api>.onrender.com/health`.

The free plan sleeps after 15 minutes idle. `.github/workflows/keep-warm.yml` pings `/health` and a database-backed endpoint every 10 minutes, which also keeps Supabase from pausing. Set a repository variable `API_URL` to point it elsewhere.

## 3. Vercel (web)

1. Import the repo; set **Root Directory** to `apps/web`.
2. Env vars: `NEXT_PUBLIC_API_URL` (Render URL), `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_ANON_KEY`.
3. Deploy, then add the Vercel domain to `CORS_ORIGINS` on Render if it changed.

## 4. Verify production

- Sign up with a real email, confirm, complete onboarding.
- Discover shows demo students (if seeded); open a breakdown; send a request.
- Create a group; check suggestions.
- `GET /api/v1/me` without a token returns 401.
