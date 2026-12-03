# Build from the repository root:  docker build -f apps/api/Dockerfile .
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app

COPY packages/matching /app/packages/matching
COPY apps/api/requirements.txt /app/apps/api/requirements.txt
WORKDIR /app/apps/api
RUN pip install -r requirements.txt

COPY apps/api /app/apps/api
RUN useradd --create-home appuser && chown -R appuser /app
USER appuser

ENV APP_ENV=production PORT=8000
EXPOSE 8000
# Apply migrations and reference data on each deploy, then serve.
# SEED_DEMO_STUDENTS=80 also adds synthetic demo students (idempotent; skips ones that exist).
CMD ["sh", "-c", "alembic upgrade head && python -m scripts.seed --demo ${SEED_DEMO_STUDENTS:-0} && uvicorn app.main:app --host 0.0.0.0 --port ${PORT} --proxy-headers"]
