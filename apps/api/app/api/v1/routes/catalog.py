from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import or_, select
from sqlalchemy.orm import Session, selectinload

from app.api.deps import current_profile
from app.core.config import get_settings
from app.db.session import get_db
from app.models import Course, Profile, University
from app.schemas.common import CourseCreate, CourseOut, TopicCreate, UniversityOut
from app.services import courses as course_service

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


@router.post("/courses", response_model=CourseOut, status_code=201,
             summary="Add a course that isn't in the catalog")
def create_course(body: CourseCreate, me: Profile = Depends(current_profile), db: Session = Depends(get_db)):
    return course_service.create_course(db, me, body.code, body.title, body.topics)


@router.post("/courses/{course_id}/topics", response_model=CourseOut, status_code=201,
             summary="Add a topic to a student-added course you're enrolled in")
def add_topic(course_id: str, body: TopicCreate, me: Profile = Depends(current_profile),
              db: Session = Depends(get_db)):
    return course_service.add_topic(db, me, course_id, body.name)
