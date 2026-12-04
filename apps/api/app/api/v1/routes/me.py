from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.ai import service as ai
from app.api.deps import current_profile
from app.db.session import get_db
from app.models import Profile
from app.schemas.ai import DraftConfirm, DraftCreate, DraftOut
from app.schemas.common import Slot
from app.schemas.profile import EnrollmentIn, MeOut, ProfileUpdate, TopicRatingIn
from app.services import account, profiles

router = APIRouter(prefix="/me", tags=["me"])


@router.get("", response_model=MeOut)
def get_me(me: Profile = Depends(current_profile), db: Session = Depends(get_db)) -> MeOut:
    return profiles.me_out(db, me)


@router.delete("", summary="Permanently delete my account and data")
def delete_me(me: Profile = Depends(current_profile), db: Session = Depends(get_db)) -> dict[str, bool]:
    return account.delete_account(db, me)


@router.patch("/profile", response_model=MeOut)
def update_profile(body: ProfileUpdate, me: Profile = Depends(current_profile),
                   db: Session = Depends(get_db)) -> MeOut:
    return profiles.me_out(db, profiles.update_profile(db, me, body))


@router.put("/courses", response_model=MeOut)
def set_courses(body: list[EnrollmentIn], me: Profile = Depends(current_profile),
                db: Session = Depends(get_db)) -> MeOut:
    return profiles.me_out(db, profiles.set_courses(db, me, body))


@router.put("/availability", response_model=MeOut)
def set_availability(body: list[Slot], me: Profile = Depends(current_profile),
                     db: Session = Depends(get_db)) -> MeOut:
    return profiles.me_out(db, profiles.set_availability(db, me, body))


@router.put("/topics", response_model=MeOut, summary="Set topic ratings manually")
def set_topics(body: list[TopicRatingIn], me: Profile = Depends(current_profile),
               db: Session = Depends(get_db)) -> MeOut:
    return profiles.me_out(db, profiles.set_topics(db, me, body, source="self"))


@router.post("/onboarding/complete", response_model=MeOut)
def complete_onboarding(me: Profile = Depends(current_profile), db: Session = Depends(get_db)) -> MeOut:
    return profiles.me_out(db, profiles.complete_onboarding(db, me))


@router.post("/learning-profile/drafts", response_model=DraftOut, status_code=201)
def create_draft(body: DraftCreate, me: Profile = Depends(current_profile),
                 db: Session = Depends(get_db)) -> DraftOut:
    return ai.draft_out(ai.create_draft(db, me, body))


@router.get("/learning-profile/drafts/{draft_id}", response_model=DraftOut)
def get_draft(draft_id: uuid.UUID, me: Profile = Depends(current_profile),
              db: Session = Depends(get_db)) -> DraftOut:
    return ai.draft_out(ai.get_own_draft(db, me, draft_id))


@router.post("/learning-profile/drafts/{draft_id}/confirm", response_model=MeOut)
def confirm_draft(draft_id: uuid.UUID, body: DraftConfirm, me: Profile = Depends(current_profile),
                  db: Session = Depends(get_db)) -> MeOut:
    return profiles.me_out(db, ai.confirm_draft(db, me, draft_id, body.ratings))
