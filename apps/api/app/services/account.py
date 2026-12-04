"""Account deletion. Removes every row tied to the student, hands off group ownership,
and (when a service-role key is configured) deletes the Supabase sign-in record too."""

from __future__ import annotations

import logging

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models import GroupMember, Profile, StudyGroup

log = logging.getLogger(__name__)


def _delete_auth_user(profile_id: str) -> bool:
    s = get_settings()
    if not (s.supabase_url and s.supabase_service_role_key):
        return False
    try:
        r = httpx.delete(f"{s.supabase_url.rstrip('/')}/auth/v1/admin/users/{profile_id}",
                         headers={"apikey": s.supabase_service_role_key,
                                  "Authorization": f"Bearer {s.supabase_service_role_key}"},
                         timeout=10)
        if r.status_code in (200, 204, 404):
            return True
        log.warning("auth user delete failed", extra={"status": r.status_code})
    except httpx.HTTPError:
        log.warning("auth user delete failed", exc_info=True)
    return False


def delete_account(db: Session, me: Profile) -> dict[str, bool]:
    pid = me.id
    group_ids = list(db.scalars(select(GroupMember.group_id).where(GroupMember.profile_id == pid)))
    for gid in group_ids:
        g = db.get(StudyGroup, gid)
        mine = next(m for m in g.members if m.profile_id == pid)
        g.members.remove(mine)
        db.flush()
        if not g.members:
            db.delete(g)
        elif mine.role == "owner":
            g.members[0].role = "owner"
    db.delete(me)
    db.commit()
    return {"deleted": True, "sign_in_removed": _delete_auth_user(str(pid))}
