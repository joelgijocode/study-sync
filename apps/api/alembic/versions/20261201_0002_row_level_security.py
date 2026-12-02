"""Row-level security (Supabase only).

The API connects with a privileged role that bypasses RLS and enforces ownership in
code. RLS is a second line of defense: if anyone reaches these tables through
Supabase's public API with a user token, they see only reference data and their
own profile rows. Skipped on plain Postgres (no `auth` schema).

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-01
"""
from collections.abc import Sequence

from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

ALL_TABLES = [
    "universities", "courses", "topics", "matching_configs", "profiles", "enrollments",
    "profile_topics", "availability_slots", "blocks", "learning_profile_drafts",
    "connections", "study_groups", "group_members",
]
REFERENCE = ["universities", "courses", "topics"]
OWNED = {  # table -> owner column
    "profiles": "id",
    "enrollments": "profile_id",
    "profile_topics": "profile_id",
    "availability_slots": "profile_id",
    "learning_profile_drafts": "profile_id",
}


def _sql() -> str:
    stmts = [f"ALTER TABLE {t} ENABLE ROW LEVEL SECURITY;" for t in ALL_TABLES]
    stmts += [f"CREATE POLICY {t}_read ON {t} FOR SELECT TO authenticated USING (true);" for t in REFERENCE]
    stmts += [
        f"CREATE POLICY {t}_own ON {t} FOR SELECT TO authenticated USING ({col} = auth.uid());"
        for t, col in OWNED.items()
    ]
    body = "\n    ".join(stmts)
    return f"""
DO $$
BEGIN
  IF EXISTS (SELECT 1 FROM pg_namespace WHERE nspname = 'auth')
     AND EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'authenticated') THEN
    {body}
  END IF;
END $$;
"""


def upgrade() -> None:
    op.execute(_sql())


def downgrade() -> None:
    drops = [f"DROP POLICY IF EXISTS {t}_read ON {t};" for t in REFERENCE]
    drops += [f"DROP POLICY IF EXISTS {t}_own ON {t};" for t in OWNED]
    drops += [f"ALTER TABLE {t} DISABLE ROW LEVEL SECURITY;" for t in ALL_TABLES]
    op.execute("\n".join(drops))
