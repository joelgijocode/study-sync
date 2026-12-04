"""Group tasks and deadlines, notes, personal analytics, and algorithmic group formation."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from .conftest import CSE123, STAT311, H
from .test_activity import future, group_of, shift_session

SLOT = (2, 13 * H, 16 * H)


def onboard(make_student, name, courses=None, topics=None, slots=None):
    s = make_student(name)
    s.onboard(courses or {CSE123: "solid"}, slots or [SLOT], topics or {f"{CSE123}:recursion": 3})
    return s


def iso(dt: datetime) -> str:
    return dt.isoformat()


def test_tasks_deadlines_and_permissions(make_student):
    a, b, c, outsider = (onboard(make_student, n) for n in ("Amy", "Bo", "Cal", "Dee"))
    g = group_of(a, b, c)
    soon = datetime.now(UTC) + timedelta(days=2)
    r = a.post(f"/groups/{g['id']}/tasks", {"title": "Finish HW 4 Q1-3", "due_at": iso(soon), "assignee_id": str(b.id)})
    assert r.status_code == 201, r.text
    t = r.json()
    assert t["assignee"]["display_name"] == "Bo" and not t["done"] and not t["overdue"] and t["can_delete"]
    n = b.get("/notifications").json()["items"][0]
    assert n["kind"] == "task_assigned" and n["title"] == "Amy assigned you “Finish HW 4 Q1-3”"
    # Unassigned task with a past due date shows as overdue for everyone; no date = not a deadline.
    yesterday = iso(datetime.now(UTC) - timedelta(days=1))
    past = a.post(f"/groups/{g['id']}/tasks", {"title": "Read ch. 5", "due_at": yesterday}).json()
    a.post(f"/groups/{g['id']}/tasks", {"title": "Someday"})
    assert past["overdue"]
    assert [x["title"] for x in b.get("/me/deadlines").json()] == ["Read ch. 5", "Finish HW 4 Q1-3"]
    assert [x["title"] for x in c.get("/me/deadlines").json()] == ["Read ch. 5"]  # Bo's task isn't Cal's
    # Validation and membership.
    assert a.post(f"/groups/{g['id']}/tasks", {"title": "x", "assignee_id": str(outsider.id)}).status_code == 400
    assert outsider.get(f"/groups/{g['id']}/tasks").status_code == 404
    assert outsider.patch(f"/tasks/{t['id']}", {"done": True}).status_code == 404
    # Any member can complete; ordering puts open, soonest-due first and done last.
    done = c.patch(f"/tasks/{t['id']}", {"done": True}).json()
    assert done["done"] and done["done_at"]
    order = [x["title"] for x in a.get(f"/groups/{g['id']}/tasks").json()]
    assert order == ["Read ch. 5", "Someday", "Finish HW 4 Q1-3"]
    assert c.patch(f"/tasks/{t['id']}", {"done": False}).json()["done"] is False
    # Reassigning notifies the new assignee.
    c.patch(f"/tasks/{t['id']}", {"assignee_id": str(c.id)})
    assert c.get("/notifications").json()["unread"] == 0  # assigning yourself is silent
    b_unread = b.get("/notifications").json()["unread"]
    c.patch(f"/tasks/{t['id']}", {"assignee_id": str(b.id)})
    assert b.get("/notifications").json()["unread"] == b_unread + 1
    # Delete: creator or owner only.
    assert b.delete(f"/tasks/{t['id']}").status_code == 403
    own = b.post(f"/groups/{g['id']}/tasks", {"title": "Bo's task"}).json()
    assert own["can_delete"] and b.delete(f"/tasks/{own['id']}").status_code == 204
    assert a.delete(f"/tasks/{t['id']}").status_code == 204


def test_notes(make_student):
    a, b, outsider = (onboard(make_student, n) for n in ("Amy", "Bo", "Dee"))
    g = group_of(a, b)
    n1 = a.post(f"/groups/{g['id']}/notes", {"title": "Exam topics", "body": "Recursion, linked lists"}).json()
    n2 = b.post(f"/groups/{g['id']}/notes", {"title": "Zoom link", "body": "https://zoom.us/j/1"}).json()
    assert n1["is_author"] and n1["author"]["display_name"] == "Amy"
    assert [n["title"] for n in a.get(f"/groups/{g['id']}/notes").json()] == ["Zoom link", "Exam topics"]
    assert a.patch(f"/notes/{n2['id']}", {"body": "hijack"}).status_code == 403
    assert a.patch(f"/notes/{n1['id']}", {"pinned": True}).json()["pinned"]
    assert b.patch(f"/notes/{n1['id']}", {"pinned": False}).status_code == 200  # any member can pin/unpin
    a.patch(f"/notes/{n1['id']}", {"pinned": True})
    assert [n["title"] for n in b.get(f"/groups/{g['id']}/notes").json()] == ["Exam topics", "Zoom link"]
    edited = a.patch(f"/notes/{n1['id']}", {"body": "Recursion, linked lists, trees"}).json()
    assert edited["body"].endswith("trees")
    assert outsider.get(f"/groups/{g['id']}/notes").status_code == 404
    assert b.delete(f"/notes/{n1['id']}").status_code == 403
    assert a.delete(f"/notes/{n2['id']}").status_code == 204  # owner can delete any note


def test_analytics(make_student):
    a, b, c = (onboard(make_student, n, courses={CSE123: "solid", STAT311: "pass"},
                       topics={f"{CSE123}:recursion": 5, f"{CSE123}:inheritance": 2, f"{STAT311}:probability": 4})
               for n in ("Amy", "Bo", "Cal"))
    empty = a.get("/me/analytics").json()
    assert empty["sessions_attended"] == 0 and empty["attendance_rate"] is None and len(empty["weekly"]) == 8
    g = group_of(a, b, c)
    now = datetime.now(UTC)
    for hours_ago, check_in in ((50, True), (26, False)):
        s = a.post(f"/groups/{g['id']}/sessions", future()).json()
        shift_session(s["id"], now - timedelta(minutes=5), now + timedelta(hours=1, minutes=55))
        if check_in:
            a.post(f"/sessions/{s['id']}/check-in")
        shift_session(s["id"], now - timedelta(hours=hours_ago), now - timedelta(hours=hours_ago - 2))
    a.post(f"/groups/{g['id']}/tasks", {"title": "Do it"})
    t = a.post(f"/groups/{g['id']}/tasks", {"title": "Done it"}).json()
    a.patch(f"/tasks/{t['id']}", {"done": True})
    stats = a.get("/me/analytics").json()
    assert stats["sessions_attended"] == 1 and stats["hours_studied"] == 2.0
    assert stats["sessions_scheduled"] == 2 and stats["attendance_rate"] == 0.5
    assert stats["groups"] == 1 and stats["tasks_done"] == 1 and stats["tasks_open"] == 1
    assert sum(w["sessions"] for w in stats["weekly"]) == 1
    cse = next(c for c in stats["courses"] if c["course_code"] == "CSE 123")
    assert cse == {"course_code": "CSE 123", "average_level": 3.5, "strong_topics": 1, "weak_topics": 1,
                   "rated_topics": 2, "total_topics": cse["total_topics"]} and cse["total_topics"] >= 2
    assert stats["weekly_free_minutes"] == 180
    # Your own rate is yours alone; it never appears in what others see.
    assert "attendance" not in b.get(f"/matches/{a.id}").text


def test_auto_group_proposal_and_creation(make_student):
    me = onboard(make_student, "Amy", topics={f"{CSE123}:recursion": 1, f"{CSE123}:inheritance": 5})
    others = [onboard(make_student, n, topics={f"{CSE123}:recursion": 5, f"{CSE123}:inheritance": 2})
              for n in ("Bo", "Cal", "Dee", "Eli", "Fay")]
    assert me.get("/courses/uw-stat-311/auto-group").status_code == 404  # not my course
    p = me.get(f"/courses/{CSE123}/auto-group").json()
    assert p["pool_size"] == 6 and p["message"] is None
    assert p["members"][0]["is_you"] and 3 <= len(p["members"]) <= 5
    assert p["quality"]["quality"] > 0 and p["optimized_score"] >= p["baseline_score"] - 1e-9
    assert all(m["compatibility_percent"] is not None for m in p["members"][1:])
    assert 1 <= p["course_groups"] and 0 <= p["course_groups_workable"] <= p["course_groups"]
    assert 0 <= p["baseline_groups_workable"] <= p["baseline_groups"]
    invitees = [m["profile"]["id"] for m in p["members"] if not m["is_you"]]
    outsider_id = next(str(o.id) for o in others if str(o.id) not in invitees) if len(invitees) < 5 else None
    if outsider_id:
        bad = me.post(f"/courses/{CSE123}/auto-group", {"name": "Algo crew", "member_ids": [outsider_id]})
        assert bad.json()["error"]["code"] == "not_proposed"
    r = me.post(f"/courses/{CSE123}/auto-group", {"name": "Algo crew", "member_ids": invitees})
    assert r.status_code == 201, r.text
    group = r.json()
    assert group["member_count"] == 1 and group["my_role"] == "owner"
    invited = next(o for o in others if str(o.id) == invitees[0])
    n = invited.get("/notifications").json()["items"][0]
    assert n["kind"] == "group_invite" and n["link"] == f"/groups/{group['id']}"
    assert invited.post(f"/groups/{group['id']}/join").status_code == 200
    # Now in a CSE 123 group: no new proposal for me, and joined classmates leave the pool.
    assert "already in" in me.get(f"/courses/{CSE123}/auto-group").json()["message"]
    left = next(o for o in others if str(o.id) not in invitees) if outsider_id else None
    if left:
        assert left.get(f"/courses/{CSE123}/auto-group").json()["pool_size"] == 6 - 2


def test_auto_group_needs_enough_classmates(make_student):
    me, _ = onboard(make_student, "Amy"), onboard(make_student, "Bo")
    p = me.get(f"/courses/{CSE123}/auto-group").json()
    assert p["members"] == [] and "Not enough classmates" in p["message"]
    assert me.post(f"/courses/{CSE123}/auto-group", {"name": "Nope", "member_ids": [str(_.id)]}).status_code == 409
