"""Integration-test fixtures: a real Postgres database, migrated with Alembic."""

from __future__ import annotations

import os
import time
import uuid

os.environ.update({
    "APP_ENV": "test",
    "DATABASE_URL": os.environ.get("TEST_DATABASE_URL",
                                   "postgresql://studysync:studysync@localhost:5432/studysync_test"),
    "DEV_AUTH_ENABLED": "true",
    "SUPABASE_URL": "https://test-project.supabase.co",
    "SUPABASE_JWT_SECRET": "test-supabase-secret-0123456789abcdef0123456789",
    "OPENAI_API_KEY": "",
    "LOG_LEVEL": "WARNING",
})

import jwt  # noqa: E402
import pytest  # noqa: E402
from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import text  # noqa: E402

from app.ai import service as ai_service  # noqa: E402
from app.db.session import _session_factory, get_engine  # noqa: E402
from app.main import create_app  # noqa: E402
from app.services.reference_data import seed_reference_data  # noqa: E402

API = "/api/v1"
SECRET = os.environ["SUPABASE_JWT_SECRET"]
ISSUER = "https://test-project.supabase.co/auth/v1"
USER_TABLES = ["group_tasks", "group_notes", "notifications", "match_feedback", "session_attendance", "study_sessions",
               "blocks", "connections", "group_members", "study_groups", "learning_profile_drafts",
               "profile_topics", "availability_slots", "enrollments", "profiles"]


@pytest.fixture(scope="session", autouse=True)
def database():
    engine = get_engine()
    with engine.begin() as conn:
        conn.execute(text("DROP SCHEMA public CASCADE; CREATE SCHEMA public;"))
    cfg = Config(os.path.join(os.path.dirname(__file__), "..", "alembic.ini"))
    cfg.set_main_option("script_location", os.path.join(os.path.dirname(__file__), "..", "alembic"))
    command.upgrade(cfg, "head")
    db = _session_factory()()
    seed_reference_data(db)
    db.close()
    yield


@pytest.fixture(autouse=True)
def clean_tables():
    yield
    ai_service.set_extractor_override(None)
    with get_engine().begin() as conn:
        # CASCADE also clears courses (student-added courses reference profiles); reseed the catalog after.
        conn.execute(text(f"TRUNCATE {', '.join(USER_TABLES)} CASCADE"))
    db = _session_factory()()
    seed_reference_data(db)
    db.close()


@pytest.fixture
def client() -> TestClient:
    return TestClient(create_app())


def make_token(user_id: uuid.UUID | None = None, *, email: str = "student@uw.edu", exp_in: int = 3600,
               aud: str = "authenticated", iss: str = ISSUER, secret: str = SECRET) -> str:
    now = int(time.time())
    return jwt.encode({"sub": str(user_id or uuid.uuid4()), "email": email, "aud": aud, "iss": iss,
                       "iat": now, "exp": now + exp_in, "role": "authenticated"}, secret, algorithm="HS256")


class Student:
    """A signed-in test user with helpers for common API calls."""

    def __init__(self, client: TestClient, name: str):
        self.client = client
        self.id = uuid.uuid4()
        self.name = name
        self.headers = {"authorization": f"Bearer {make_token(self.id, email=f'{name.lower()}@uw.edu')}"}

    def get(self, path, **kw):
        return self.client.get(API + path, headers=self.headers, **kw)

    def post(self, path, json=None, **kw):
        return self.client.post(API + path, headers=self.headers, json=json, **kw)

    def put(self, path, json=None):
        return self.client.put(API + path, headers=self.headers, json=json)

    def patch(self, path, json=None):
        return self.client.patch(API + path, headers=self.headers, json=json)

    def delete(self, path):
        return self.client.delete(API + path, headers=self.headers)

    def onboard(self, courses: dict[str, str], slots: list[tuple[int, int, int]],
                topics: dict[str, int], environments=("quiet_library",), size: int = 4,
                pref: str = "either", discoverable: bool = True) -> dict:
        r = self.patch("/me/profile", {"university_id": "uw", "display_name": self.name, "year": "sophomore",
                                       "major": "Informatics", "environments": list(environments),
                                       "preferred_group_size": size, "group_preference": pref,
                                       "discoverable": discoverable})
        assert r.status_code == 200, r.text
        r = self.put("/me/courses", [{"course_id": c, "goal": g} for c, g in courses.items()])
        assert r.status_code == 200, r.text
        r = self.put("/me/availability", [{"weekday": d, "start_min": s, "end_min": e} for d, s, e in slots])
        assert r.status_code == 200, r.text
        r = self.put("/me/topics", [{"topic_id": t, "level": lv} for t, lv in topics.items()])
        assert r.status_code == 200, r.text
        r = self.post("/me/onboarding/complete")
        assert r.status_code == 200, r.text
        return r.json()


@pytest.fixture
def make_student(client):
    def _make(name: str) -> Student:
        return Student(client, name)
    return _make


CSE123 = "uw-cse-123"
STAT311 = "uw-stat-311"
INFO340 = "uw-info-340"
H = 60  # minutes per hour, for readable slots
