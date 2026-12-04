"""Personal analytics and algorithmic group formation ("find me a group")."""

from __future__ import annotations

from collections import defaultdict
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session
from studysync_matching import GroupingConfig, baseline_groups, form_groups, score_pair

from app.core.errors import bad_request, conflict, not_found
from app.models import (
    Connection,
    Course,
    GroupMember,
    GroupTask,
    Profile,
    ProfileTopic,
    SessionAttendance,
    StudyGroup,
    StudySession,
    Topic,
)
from app.schemas.social import PersonBrief
from app.schemas.workspace import (
    AnalyticsOut,
    AutoGroupCreate,
    AutoGroupOut,
    CourseConfidence,
    ProposedMember,
    WeekPoint,
)

from .matching import active_config, classmates, load_catalog, to_engine_many
from .notifications import notify
from .profiles import require_onboarded
from .sessions import attendance_counts
from .social import is_blocked_between, quality_out

WEEKS = 8
GROUPING = GroupingConfig(time_limit_seconds=1.5)


def _brief(p: Profile) -> PersonBrief:
    return PersonBrief(id=p.id, display_name=p.display_name, major=p.major, year=p.year)


def analytics(db: Session, me: Profile) -> AnalyticsOut:
    now = datetime.now(UTC)
    week0 = (now - timedelta(days=now.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)
    starts = [week0 - timedelta(weeks=i) for i in range(WEEKS - 1, -1, -1)]
    attended = db.execute(
        select(StudySession.starts_at, StudySession.ends_at)
        .join(SessionAttendance, SessionAttendance.session_id == StudySession.id)
        .where(SessionAttendance.profile_id == me.id, SessionAttendance.checked_in_at.is_not(None),
               StudySession.cancelled_at.is_(None))
    ).all()
    weekly = {s: [0, 0.0] for s in starts}
    total_hours = 0.0
    for s, e in attended:
        hrs = (e - s).total_seconds() / 3600
        total_hours += hrs
        wk = (s - timedelta(days=s.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)
        if wk in weekly:
            weekly[wk][0] += 1
            weekly[wk][1] += hrs
    done, scheduled = attendance_counts(db, {me.id}).get(me.id, (0, 0))

    partners = db.scalar(select(func.count()).select_from(Connection).where(
        Connection.status == "accepted", or_(Connection.requester_id == me.id, Connection.addressee_id == me.id)))
    my_groups = select(GroupMember.group_id).where(GroupMember.profile_id == me.id)
    groups = db.scalar(select(func.count()).select_from(GroupMember).where(GroupMember.profile_id == me.id))
    tasks_done = db.scalar(select(func.count()).select_from(GroupTask).where(GroupTask.done_by == me.id))
    tasks_open = db.scalar(select(func.count()).select_from(GroupTask).where(
        GroupTask.group_id.in_(my_groups), GroupTask.done_at.is_(None),
        or_(GroupTask.assignee_id == me.id, GroupTask.assignee_id.is_(None))))

    course_ids = [e.course_id for e in me.enrollments]
    totals = dict(db.execute(select(Topic.course_id, func.count()).where(Topic.course_id.in_(course_ids))
                             .group_by(Topic.course_id)).all()) if course_ids else {}
    levels: dict[str, list[int]] = defaultdict(list)
    for cid, level in db.execute(select(Topic.course_id, ProfileTopic.level)
                                 .join(Topic, Topic.id == ProfileTopic.topic_id)
                                 .where(ProfileTopic.profile_id == me.id, Topic.course_id.in_(course_ids))):
        levels[cid].append(level)
    courses = []
    for cid in course_ids:
        c = db.get(Course, cid)
        lv = levels.get(cid, [])
        courses.append(CourseConfidence(
            course_code=c.code if c else cid, average_level=round(sum(lv) / len(lv), 2) if lv else None,
            strong_topics=sum(1 for x in lv if x >= 4), weak_topics=sum(1 for x in lv if x <= 2),
            rated_topics=len(lv), total_topics=totals.get(cid, 0)))
    return AnalyticsOut(
        sessions_attended=len(attended), hours_studied=round(total_hours, 1),
        attendance_rate=round(done / scheduled, 3) if scheduled else None, sessions_scheduled=scheduled,
        study_partners=partners or 0, groups=groups or 0, tasks_done=tasks_done or 0, tasks_open=tasks_open or 0,
        weekly=[WeekPoint(week_start=s, sessions=v[0], hours=round(v[1], 1)) for s, v in weekly.items()],
        courses=courses, weekly_free_minutes=sum(s.end_min - s.start_min for s in me.availability),
    )


def _pool(db: Session, me: Profile, course_id: str) -> list[Profile]:
    """Me plus classmates in the course who aren't in a group for it yet and haven't blocked me (or vice versa)."""
    grouped = set(db.scalars(select(GroupMember.profile_id).join(StudyGroup, StudyGroup.id == GroupMember.group_id)
                             .where(StudyGroup.course_id == course_id)))
    others = [p for p in classmates(db, me, {course_id})
              if p.id not in grouped and not is_blocked_between(db, me.id, p.id)]
    return [me, *others]


def propose_group(db: Session, me: Profile, course_id: str) -> AutoGroupOut:
    require_onboarded(me)
    if course_id not in {e.course_id for e in me.enrollments}:
        raise not_found("Course")
    course = db.get(Course, course_id)
    base = AutoGroupOut(course_id=course_id, course_code=course.code, pool_size=0, members=[], quality=None,
                        optimized_score=None, baseline_score=None)
    already = db.scalar(select(GroupMember).join(StudyGroup, StudyGroup.id == GroupMember.group_id)
                        .where(GroupMember.profile_id == me.id, StudyGroup.course_id == course_id))
    if already:
        return base.model_copy(update={"message": f"You're already in a {course.code} group."})
    pool = _pool(db, me, course_id)
    base.pool_size = len(pool)
    if len(pool) < GROUPING.min_size:
        return base.model_copy(update={
            "message": f"Not enough classmates without a {course.code} group yet. Check back as more students join."})
    engine = to_engine_many(db, pool)
    cfg, catalog = active_config(db), load_catalog(db, {course_id})
    students = list(engine.values())
    result = form_groups(students, course_id, cfg, GROUPING, catalog)
    baseline = baseline_groups(students, course_id, cfg, GROUPING, catalog)
    mine = next((g for g in result.groups if str(me.id) in g.member_ids), None)
    base.optimized_score = round(result.objective, 4)
    base.baseline_score = round(baseline.objective, 4)
    base.course_groups = len(result.groups)
    base.course_groups_workable = sum(1 for g in result.groups if not g.quality.violations)
    base.baseline_groups = len(baseline.groups)
    base.baseline_groups_workable = sum(1 for g in baseline.groups if not g.quality.violations)
    if mine is None:
        return base.model_copy(update={"message": "We couldn't place you in a strong group right now. "
                                                  "Try adding more free time to your schedule."})
    by_id = {str(p.id): p for p in pool}
    members = [ProposedMember(
        profile=_brief(by_id[mid]), is_you=mid == str(me.id),
        compatibility_percent=(None if mid == str(me.id)
                               else score_pair(engine[me.id], engine[by_id[mid].id], cfg).percent),
    ) for mid in mine.member_ids]
    members.sort(key=lambda m: (not m.is_you, -(m.compatibility_percent or 0)))
    base.members = members
    base.quality = quality_out(mine.quality)
    return base


def create_proposed_group(db: Session, me: Profile, course_id: str, body: AutoGroupCreate) -> StudyGroup:
    """Create the group with me as owner and invite the proposed classmates (they choose whether to join)."""
    proposal = propose_group(db, me, course_id)
    proposed = {m.profile.id for m in proposal.members if not m.is_you}
    if not proposed:
        raise conflict("no_proposal", proposal.message or "No group to create")
    invited = set(body.member_ids)
    if not invited <= proposed:
        raise bad_request("not_proposed", "Invite only the classmates in your proposed group")
    g = StudyGroup(course_id=course_id, name=body.name.strip(), max_size=max(4, len(proposal.members)),
                   is_open=True, formation="algorithm", created_by=me.id)
    g.members.append(GroupMember(profile_id=me.id, role="owner"))
    db.add(g)
    db.flush()
    notify(db, invited, "group_invite", f"{me.display_name} invited you to {g.name}",
           f"{proposal.course_code} · picked by StudySync's group optimizer", f"/groups/{g.id}")
    db.commit()
    db.refresh(g)
    return g

