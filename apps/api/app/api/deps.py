from __future__ import annotations

from fastapi import Depends
from sqlalchemy.orm import Session

from app.core.security import AuthUser, get_current_user
from app.db.session import get_db
from app.models import Profile
from app.services.profiles import get_or_create_profile


def current_profile(user: AuthUser = Depends(get_current_user), db: Session = Depends(get_db)) -> Profile:
    """The signed-in student's profile, created on first request."""
    return get_or_create_profile(db, user)
