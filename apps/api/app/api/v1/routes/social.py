from __future__ import annotations

import uuid
from typing import Literal

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.api.deps import current_profile
from app.db.session import get_db
from app.models import Profile
from app.schemas.social import (
    ConnectionCreate,
    ConnectionOut,
    ConnectionUpdate,
    GroupCreate,
    GroupDetail,
    GroupOut,
    PersonBrief,
    SuggestionOut,
)
from app.services import social

router = APIRouter(tags=["social"])


@router.get("/connections", response_model=list[ConnectionOut])
def list_connections(status: Literal["pending", "accepted", "declined", "cancelled"] | None = None,
                     me: Profile = Depends(current_profile), db: Session = Depends(get_db)):
    return [social.connection_out(db, c, me.id) for c in social.list_connections(db, me, status)]


@router.post("/connections", response_model=ConnectionOut, status_code=201)
def create_connection(body: ConnectionCreate, me: Profile = Depends(current_profile),
                      db: Session = Depends(get_db)):
    return social.connection_out(db, social.create_connection(db, me, body), me.id)


@router.patch("/connections/{connection_id}", response_model=ConnectionOut)
def update_connection(connection_id: uuid.UUID, body: ConnectionUpdate,
                      me: Profile = Depends(current_profile), db: Session = Depends(get_db)):
    return social.connection_out(db, social.update_connection(db, me, connection_id, body.action), me.id)


@router.get("/blocks", response_model=list[PersonBrief])
def list_blocked(me: Profile = Depends(current_profile), db: Session = Depends(get_db)):
    return social.list_blocked(db, me)


@router.put("/blocks/{profile_id}", status_code=204)
def block(profile_id: uuid.UUID, me: Profile = Depends(current_profile), db: Session = Depends(get_db)):
    social.block(db, me, profile_id)
    return Response(status_code=204)


@router.delete("/blocks/{profile_id}", status_code=204)
def unblock(profile_id: uuid.UUID, me: Profile = Depends(current_profile), db: Session = Depends(get_db)):
    social.unblock(db, me, profile_id)
    return Response(status_code=204)


@router.get("/groups", response_model=list[GroupOut])
def list_groups(course_id: str | None = None, mine: bool = False,
                me: Profile = Depends(current_profile), db: Session = Depends(get_db)):
    return [social.group_out(db, g, me) for g in social.list_groups(db, me, course_id, mine)]


@router.post("/groups", response_model=GroupDetail, status_code=201)
def create_group(body: GroupCreate, me: Profile = Depends(current_profile), db: Session = Depends(get_db)):
    g = social.create_group(db, me, body)
    return social.group_detail(db, me, g.id)


@router.get("/groups/{group_id}", response_model=GroupDetail)
def group_detail(group_id: uuid.UUID, me: Profile = Depends(current_profile), db: Session = Depends(get_db)):
    return social.group_detail(db, me, group_id)


@router.post("/groups/{group_id}/join", response_model=GroupDetail)
def join_group(group_id: uuid.UUID, me: Profile = Depends(current_profile), db: Session = Depends(get_db)):
    social.join_group(db, me, group_id)
    return social.group_detail(db, me, group_id)


@router.post("/groups/{group_id}/leave", status_code=204)
def leave_group(group_id: uuid.UUID, me: Profile = Depends(current_profile), db: Session = Depends(get_db)):
    social.leave_group(db, me, group_id)
    return Response(status_code=204)


@router.get("/groups/{group_id}/suggestions", response_model=list[SuggestionOut])
def suggestions(group_id: uuid.UUID, me: Profile = Depends(current_profile), db: Session = Depends(get_db)):
    return social.group_suggestions(db, me, group_id)
