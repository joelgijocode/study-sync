from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel, EmailStr
from sqlalchemy.orm import Session

from app.api.deps import current_profile
from app.core.config import Settings, get_settings
from app.core.security import issue_dev_token
from app.db.session import get_db
from app.models import Profile
from app.schemas.matching import MatchOut
from app.schemas.profile import OnboardingState
from app.schemas.social import ConnectionOut, GroupOut
from app.services import matching, social
from app.services.profiles import onboarding_state

router = APIRouter(tags=["dashboard"])


class DashboardOut(BaseModel):
    display_name: str
    onboarding: OnboardingState
    course_count: int
    top_matches: list[MatchOut]
    incoming_requests: list[ConnectionOut]
    partners: list[ConnectionOut]
    groups: list[GroupOut]


@router.get("/dashboard", response_model=DashboardOut)
def dashboard(me: Profile = Depends(current_profile), db: Session = Depends(get_db)) -> DashboardOut:
    state = onboarding_state(me)
    top = matching.list_matches(db, me, limit=3) if state.completed else []
    conns = [social.connection_out(db, c, me.id) for c in social.list_connections(db, me)]
    return DashboardOut(
        display_name=me.display_name, onboarding=state, course_count=len(me.enrollments), top_matches=top,
        incoming_requests=[c for c in conns if c.direction == "incoming" and c.status == "pending"],
        partners=[c for c in conns if c.status == "accepted"],
        groups=[social.group_out(db, g, me) for g in social.list_groups(db, me, mine_only=True)],
    )


class DevTokenIn(BaseModel):
    email: EmailStr


class DevTokenOut(BaseModel):
    access_token: str
    user_id: str


dev_router = APIRouter(prefix="/dev", tags=["development"])


@dev_router.post("/token", response_model=DevTokenOut, include_in_schema=False)
def dev_token(body: DevTokenIn, settings: Settings = Depends(get_settings)) -> DevTokenOut:
    """Local sign-in without Supabase. Returns 404 unless DEV_AUTH_ENABLED and not production."""
    token, uid = issue_dev_token(body.email, settings)
    return DevTokenOut(access_token=token, user_id=str(uid))
