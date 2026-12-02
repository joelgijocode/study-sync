from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import or_, select
from sqlalchemy.orm import Session, selectinload

from app.core.config import get_settings
from app.db.session import get_db
from app.models import Course, University
from app.schemas.common import CourseOut, UniversityOut

router = APIRouter(tags=["catalog"])


@router.get("/universities", response_model=list[UniversityOut])
def universities(db: Session = Depends(get_db)) -> list[University]:
    return list(db.scalars(select(University).order_by(University.name)))


@router.get("/courses", response_model=list[CourseOut])
def courses(
    q: str | None = Query(default=None, max_length=60),
    university_id: str | None = None,
    db: Session = Depends(get_db),
) -> list[Course]:
    stmt = (select(Course).options(selectinload(Course.topics))
            .where(Course.university_id == (university_id or get_settings().default_university_id))
            .order_by(Course.code))
    if q:
        like = f"%{q.strip()}%"
        stmt = stmt.where(or_(Course.code.ilike(like), Course.title.ilike(like),
                              Course.code.ilike(like.replace(" ", ""))))
    return list(db.scalars(stmt))
