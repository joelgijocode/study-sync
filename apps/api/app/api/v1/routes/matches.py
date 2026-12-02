from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import current_profile
from app.db.session import get_db
from app.models import Profile
from app.schemas.matching import MatchList, MatchOut
from app.services import matching

router = APIRouter(prefix="/matches", tags=["matching"])


@router.get("", response_model=MatchList)
def list_matches(
    course_id: str | None = None,
    limit: int = Query(default=20, ge=1, le=50),
    me: Profile = Depends(current_profile),
    db: Session = Depends(get_db),
) -> MatchList:
    items = matching.list_matches(db, me, course_id, limit)
    return MatchList(items=items, total=len(items), course_id=course_id)


@router.get("/{profile_id}", response_model=MatchOut)
def match_detail(profile_id: uuid.UUID, me: Profile = Depends(current_profile),
                 db: Session = Depends(get_db)) -> MatchOut:
    return matching.match_detail(db, me, profile_id)
