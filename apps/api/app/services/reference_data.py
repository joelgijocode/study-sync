"""Idempotent upsert of reference data: university, course catalog, active matching config."""

from __future__ import annotations

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session
from studysync_matching import DEFAULT_CONFIG

from app.data.uw_catalog import UNIVERSITY, catalog_rows
from app.models import Course, MatchingConfigRow, Topic, University


def _upsert(db: Session, model, rows: list[dict], key: list[str]) -> None:
    if not rows:
        return
    stmt = insert(model).values(rows)
    update = {c: stmt.excluded[c] for c in rows[0] if c not in key}
    db.execute(stmt.on_conflict_do_update(index_elements=key, set_=update))


def seed_reference_data(db: Session) -> None:
    _upsert(db, University, [UNIVERSITY], ["id"])
    courses, topics = catalog_rows()
    _upsert(db, Course, courses, ["id"])
    _upsert(db, Topic, topics, ["id"])
    if db.get(MatchingConfigRow, DEFAULT_CONFIG.version) is None:
        db.query(MatchingConfigRow).update({MatchingConfigRow.is_active: False})
        db.add(MatchingConfigRow(version=DEFAULT_CONFIG.version,
                                 config=DEFAULT_CONFIG.model_dump(mode="json"), is_active=True))
    db.commit()
