"""Study requests (connections), blocks and study groups. Every write checks ownership or membership."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import and_, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from studysync_matching import GroupEvaluator, score_pair, suggest_members
from studysync_matching.schedule import format_hours, total_minutes

from app.core.errors import bad_request, conflict, forbidden, not_found
from app.models import Block, Connection, Course, GroupMember, Profile, StudyGroup
from app.schemas.common import CourseBrief, Slot
from app.schemas.social import (
    ConnectionCreate,
    ConnectionOut,
    GroupCreate,
    GroupDetail,
    GroupMemberOut,
    GroupOut,
    GroupQualityOut,
    PersonBrief,
    SuggestionOut,
)

from .matching import active_config, classmates, load_catalog, to_engine_many
from .notifications import notify
from .profiles import get_visible_profile, require_onboarded


def _brief(p: Profile) -> PersonBrief:
    return PersonBrief(id=p.id, display_name=p.display_name, major=p.major, year=p.year)


def is_blocked_between(db: Session, a: uuid.UUID, b: uuid.UUID) -> bool:
    return db.scalar(select(Block).where(or_(
        and_(Block.blocker_id == a, Block.blocked_id == b),
        and_(Block.blocker_id == b, Block.blocked_id == a)))) is not None


# --- connections ------------------------------------------------------------

def connection_out(db: Session, c: Connection, viewer_id: uuid.UUID) -> ConnectionOut:
    outgoing = c.requester_id == viewer_id
    other = db.get(Profile, c.addressee_id if outgoing else c.requester_id)
    course = db.get(Course, c.course_id) if c.course_id else None
    return ConnectionOut(
        id=c.id, direction="outgoing" if outgoing else "incoming", status=c.status, other=_brief(other),
        course=CourseBrief.model_validate(course) if course else None, message=c.message,
        created_at=c.created_at, responded_at=c.responded_at,
    )


def create_connection(db: Session, me: Profile, body: ConnectionCreate) -> Connection:
    require_onboarded(me)
    other = get_visible_profile(db, me, body.addressee_id)
    if is_blocked_between(db, me.id, other.id):
        raise not_found("Student")
    if body.course_id is not None:
        mine = {e.course_id for e in me.enrollments}
        theirs = {e.course_id for e in other.enrollments}
        if body.course_id not in mine & theirs:
            raise bad_request("course_not_shared", "You can only reference a course you both take")
    conn = Connection(requester_id=me.id, addressee_id=other.id, course_id=body.course_id,
                      message=(body.message or "").strip() or None)
    db.add(conn)
    try:
        db.flush()
        notify(db, [other.id], "request_received", f"{me.display_name} sent you a study request",
               conn.message, "/requests")
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise conflict("connection_exists", "You already have a pending or active connection") from exc
    db.refresh(conn)
    return conn


def list_connections(db: Session, me: Profile, status: str | None = None) -> list[Connection]:
    q = select(Connection).where(or_(Connection.requester_id == me.id, Connection.addressee_id == me.id))
    if status:
        q = q.where(Connection.status == status)
    return list(db.scalars(q.order_by(Connection.created_at.desc())))


def update_connection(db: Session, me: Profile, conn_id: uuid.UUID, action: str) -> Connection:
    conn = db.get(Connection, conn_id)
    if conn is None or me.id not in (conn.requester_id, conn.addressee_id):
        raise not_found("Request")
    is_addressee = conn.addressee_id == me.id
    if action in ("accept", "decline"):
        if not is_addressee:
            raise forbidden("Only the person who received the request can respond")
        if conn.status != "pending":
            raise conflict("not_pending", "This request was already answered")
        conn.status = "accepted" if action == "accept" else "declined"
        if action == "accept":
            notify(db, [conn.requester_id], "request_accepted", f"{me.display_name} accepted your study request",
                   None, "/requests")
    elif action == "cancel":
        if conn.status == "pending" and is_addressee:
            raise forbidden("Decline the request instead")
        if conn.status not in ("pending", "accepted"):
            raise conflict("not_open", "This connection is already closed")
        conn.status = "cancelled"
    conn.responded_at = datetime.now(UTC)
    db.commit()
    db.refresh(conn)
    return conn


def block(db: Session, me: Profile, other_id: uuid.UUID) -> None:
    if other_id == me.id or db.get(Profile, other_id) is None:
        raise not_found("Student")
    if db.get(Block, (me.id, other_id)) is None:
        db.add(Block(blocker_id=me.id, blocked_id=other_id))
    for c in db.scalars(select(Connection).where(
            Connection.status.in_(("pending", "accepted")),
            or_(and_(Connection.requester_id == me.id, Connection.addressee_id == other_id),
                and_(Connection.requester_id == other_id, Connection.addressee_id == me.id)))):
        c.status, c.responded_at = "cancelled", datetime.now(UTC)
    db.commit()


def list_blocked(db: Session, me: Profile) -> list[PersonBrief]:
    rows = db.scalars(select(Profile).join(Block, Block.blocked_id == Profile.id)
                      .where(Block.blocker_id == me.id).order_by(Block.created_at.desc()))
    return [_brief(p) for p in rows]


def unblock(db: Session, me: Profile, other_id: uuid.UUID) -> None:
    row = db.get(Block, (me.id, other_id))
    if row is not None:
        db.delete(row)
        db.commit()


# --- groups -----------------------------------------------------------------

def _membership(group: StudyGroup, profile_id: uuid.UUID) -> GroupMember | None:
    return next((m for m in group.members if m.profile_id == profile_id), None)


def group_out(db: Session, g: StudyGroup, me: Profile, course: Course | None = None) -> GroupOut:
    course = course or db.get(Course, g.course_id)
    mine = _membership(g, me.id)
    return GroupOut(
        id=g.id, name=g.name, description=g.description, course=CourseBrief.model_validate(course),
        max_size=g.max_size, member_count=len(g.members), is_open=g.is_open, is_member=mine is not None,
        my_role=mine.role if mine else None, created_at=g.created_at,
    )


def _get_visible_group(db: Session, me: Profile, group_id: uuid.UUID) -> StudyGroup:
    g = db.get(StudyGroup, group_id)
    if g is None:
        raise not_found("Group")
    enrolled = g.course_id in {e.course_id for e in me.enrollments}
    if _membership(g, me.id) is None and not (g.is_open and enrolled):
        raise not_found("Group")
    return g


def create_group(db: Session, me: Profile, body: GroupCreate) -> StudyGroup:
    require_onboarded(me)
    if body.course_id not in {e.course_id for e in me.enrollments}:
        raise bad_request("not_enrolled", "Create groups only for courses you're taking")
    g = StudyGroup(course_id=body.course_id, name=body.name.strip(),
                   description=(body.description or "").strip() or None,
                   max_size=body.max_size, is_open=body.is_open, created_by=me.id)
    g.members.append(GroupMember(profile_id=me.id, role="owner"))
    db.add(g)
    db.commit()
    db.refresh(g)
    return g


def list_groups(db: Session, me: Profile, course_id: str | None = None, mine_only: bool = False
                ) -> list[StudyGroup]:
    enrolled = {e.course_id for e in me.enrollments}
    my_group_ids = select(GroupMember.group_id).where(GroupMember.profile_id == me.id)
    if mine_only:
        q = select(StudyGroup).where(StudyGroup.id.in_(my_group_ids))
    else:
        q = select(StudyGroup).where(or_(StudyGroup.id.in_(my_group_ids),
                                         and_(StudyGroup.is_open.is_(True), StudyGroup.course_id.in_(enrolled))))
    if course_id:
        q = q.where(StudyGroup.course_id == course_id)
    return list(db.scalars(q.order_by(StudyGroup.created_at.desc())))


def _quality(db: Session, g: StudyGroup, profiles: list[Profile]) -> GroupQualityOut | None:
    if len(profiles) < 2:
        return None
    engine = to_engine_many(db, profiles)
    catalog = load_catalog(db, {g.course_id})
    ev = GroupEvaluator(list(engine.values()), g.course_id, active_config(db), catalog=catalog)
    return quality_out(ev.evaluate([str(p.id) for p in profiles]))


def quality_out(q) -> GroupQualityOut:
    warnings = []
    if "no_shared_window" in q.violations:
        warnings.append("No time slot of an hour or more works for everyone yet.")
    if "blocked_pair" in q.violations:
        warnings.append("Some members have blocked each other.")
    return GroupQualityOut(
        quality=round(q.quality, 4), mean_compatibility=round(q.c_mean, 4), weakest_pair=round(q.c_min, 4),
        shared_window=round(q.window, 4), topic_coverage=round(q.coverage, 4),
        shared_slots=[Slot(weekday=s.weekday, start_min=s.start_min, end_min=s.end_min) for s in q.common_blocks],
        warnings=warnings,
    )


def group_detail(db: Session, me: Profile, group_id: uuid.UUID) -> GroupDetail:
    g = _get_visible_group(db, me, group_id)
    profiles = [db.get(Profile, m.profile_id) for m in g.members]
    is_member = _membership(g, me.id) is not None
    engine = to_engine_many(db, [*profiles, me] if not is_member else profiles)
    cfg = active_config(db)
    members = []
    for m, p in zip(g.members, profiles, strict=True):
        pct = None
        if p.id != me.id:
            pct = score_pair(engine[me.id], engine[p.id], cfg).percent
        members.append(GroupMemberOut(profile=_brief(p), role=m.role, compatibility_percent=pct))
    base = group_out(db, g, me)
    return GroupDetail(**base.model_dump(), members=members,
                       quality=_quality(db, g, profiles) if is_member else None)


def join_group(db: Session, me: Profile, group_id: uuid.UUID) -> StudyGroup:
    require_onboarded(me)
    g = _get_visible_group(db, me, group_id)
    if _membership(g, me.id):
        raise conflict("already_member", "You're already in this group")
    if not g.is_open:
        raise forbidden("This group isn't accepting new members")
    if len(g.members) >= g.max_size:
        raise conflict("group_full", "This group is full")
    if any(is_blocked_between(db, me.id, m.profile_id) for m in g.members):
        raise forbidden("You can't join this group")
    others = [m.profile_id for m in g.members]
    g.members.append(GroupMember(profile_id=me.id, role="member"))
    notify(db, others, "group_joined", f"{me.display_name} joined {g.name}", None, f"/groups/{g.id}")
    db.commit()
    db.refresh(g)
    return g


def leave_group(db: Session, me: Profile, group_id: uuid.UUID) -> StudyGroup | None:
    g = db.get(StudyGroup, group_id)
    mine = _membership(g, me.id) if g else None
    if g is None or mine is None:
        raise not_found("Group")
    g.members.remove(mine)
    db.flush()
    if not g.members:
        db.delete(g)
        db.commit()
        return None
    if mine.role == "owner":
        g.members[0].role = "owner"
    db.commit()
    db.refresh(g)
    return g


def group_suggestions(db: Session, me: Profile, group_id: uuid.UUID, limit: int = 8) -> list[SuggestionOut]:
    g = db.get(StudyGroup, group_id)
    if g is None or _membership(g, me.id) is None:
        raise not_found("Group")
    if len(g.members) >= g.max_size:
        return []
    member_ids = {m.profile_id for m in g.members}
    members = [db.get(Profile, pid) for pid in member_ids]
    candidates = [p for p in classmates(db, me, {g.course_id}) if p.id not in member_ids]
    if not candidates:
        return []
    engine = to_engine_many(db, [*members, *candidates])
    blocked_any = {c.id for c in candidates
                   if any(str(m) in engine[c.id].blocked or str(c.id) in engine[m].blocked for m in member_ids)}
    candidates = [c for c in candidates if c.id not in blocked_any]
    ranked = suggest_members(
        [str(m) for m in member_ids], [engine[c.id] for c in candidates], [engine[m] for m in member_ids],
        g.course_id, active_config(db), catalog=load_catalog(db, {g.course_id}), limit=limit,
    )
    by_id = {str(c.id): c for c in candidates}
    before = GroupEvaluator([engine[m] for m in member_ids], g.course_id, active_config(db),
                            catalog=load_catalog(db, {g.course_id})).evaluate([str(m) for m in member_ids])
    out = []
    for cid, gain, q in ranked:
        reasons = []
        lost_window = "no_shared_window" in q.violations and "no_shared_window" not in before.violations
        if lost_window:
            reasons.append("would remove the only time slot everyone shares")
        elif q.common_blocks:
            reasons.append(f"keeps {format_hours(total_minutes(q.common_blocks))} a week free for everyone")
        if q.coverage > before.coverage:
            reasons.append("adds strength in topics the group is missing")
        if q.c_mean >= before.c_mean:
            reasons.append("raises average compatibility")
        elif not reasons:
            reasons.append("lowers average compatibility slightly")
        out.append(SuggestionOut(
            profile=_brief(by_id[cid]), quality_gain=round(gain, 4), new_quality=round(q.quality, 4),
            shared_slots_after=[Slot(weekday=s.weekday, start_min=s.start_min, end_min=s.end_min)
                                for s in q.common_blocks],
            reason="; ".join(reasons).capitalize() + ".",
        ))
    return out

