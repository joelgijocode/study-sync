"""Notifications, study sessions (RSVP, check-in, feedback), reliability, and account deletion."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import update

from app.db.session import _session_factory
from app.models import MatchFeedback, Profile, StudySession
from app.services.matching import to_engine_many

from .conftest import CSE123, H

SLOT = (2, 13 * H, 16 * H)


def onboard(make_student, name):
    s = make_student(name)
    s.onboard({CSE123: "solid"}, [SLOT], {f"{CSE123}:recursion": 3})
    return s


def iso(dt: datetime) -> str:
    return dt.isoformat()


def future(hours: float = 24, length: float = 2) -> dict:
    start = datetime.now(UTC) + timedelta(hours=hours)
    return {"title": "Recursion review", "starts_at": iso(start), "ends_at": iso(start + timedelta(hours=length)),
            "mode": "in_person", "location": "Odegaard 220"}


def shift_session(session_id: str, starts: datetime, ends: datetime) -> None:
    db = _session_factory()()
    db.execute(update(StudySession).where(StudySession.id == uuid.UUID(session_id))
               .values(starts_at=starts, ends_at=ends))
    db.commit()
    db.close()


def group_of(owner, *members, name="Trees crew"):
    g = owner.post("/groups", {"course_id": CSE123, "name": name, "max_size": 5}).json()
    for m in members:
        assert m.post(f"/groups/{g['id']}/join").status_code == 200
    return g


def test_notifications_for_requests_and_groups(make_student):
    a, b, c = (onboard(make_student, n) for n in ("Amy", "Bo", "Cal"))
    conn = a.post("/connections", {"addressee_id": str(b.id), "message": "Study Tue?"}).json()
    inbox = b.get("/notifications").json()
    assert inbox["unread"] == 1 and inbox["items"][0]["kind"] == "request_received"
    assert inbox["items"][0]["title"] == "Amy sent you a study request"
    assert a.get("/notifications").json()["unread"] == 0
    b.patch(f"/connections/{conn['id']}", {"action": "accept"})
    assert a.get("/notifications").json()["items"][0]["kind"] == "request_accepted"
    g = group_of(a, c)
    assert [n["kind"] for n in a.get("/notifications").json()["items"]][0] == "group_joined"
    assert c.get("/notifications").json()["unread"] == 0  # the joiner isn't notified about themself
    # Mark one, then all, read. Nobody can mark someone else's notifications.
    first = b.get("/notifications").json()["items"][0]["id"]
    assert a.post("/notifications/read", {"ids": [first]}).status_code == 204
    assert b.get("/notifications").json()["unread"] == 1
    assert b.post("/notifications/read", {}).status_code == 204
    assert b.get("/notifications", params={"unread_only": True}).json() == {"items": [], "unread": 0}
    assert g["name"] == "Trees crew"


def test_session_lifecycle_and_permissions(make_student):
    a, b, c, outsider = (onboard(make_student, n) for n in ("Amy", "Bo", "Cal", "Dee"))
    g = group_of(a, b, c)
    r = a.post(f"/groups/{g['id']}/sessions", future())
    assert r.status_code == 201, r.text
    s = r.json()
    assert s["status"] == "upcoming" and s["my_rsvp"] == "going" and s["going_count"] == 1
    assert s["course_code"] == "CSE 123" and not s["can_check_in"]
    assert {n["kind"] for n in b.get("/notifications").json()["items"]} >= {"session_scheduled"}
    assert outsider.get(f"/groups/{g['id']}/sessions").status_code == 404
    assert outsider.put(f"/sessions/{s['id']}/rsvp", {"status": "going"}).status_code == 404
    assert b.put(f"/sessions/{s['id']}/rsvp", {"status": "maybe"}).json()["my_rsvp"] == "maybe"
    assert c.put(f"/sessions/{s['id']}/rsvp", {"status": "going"}).json()["going_count"] == 2
    assert [x["id"] for x in b.get("/sessions/upcoming").json()] == [s["id"]]
    assert b.patch(f"/sessions/{s['id']}", {"title": "Mine now"}).status_code == 403
    assert a.patch(f"/sessions/{s['id']}", {"location": "Zoom", "mode": "online"}).json()["mode"] == "online"
    # Too early to check in.
    assert b.post(f"/sessions/{s['id']}/check-in").json()["error"]["code"] == "check_in_closed"
    cancelled = a.patch(f"/sessions/{s['id']}", {"cancel": True}).json()
    assert cancelled["status"] == "cancelled"
    assert c.get("/notifications").json()["items"][0]["kind"] == "session_cancelled"
    assert b.put(f"/sessions/{s['id']}/rsvp", {"status": "going"}).status_code == 409
    assert b.get("/sessions/upcoming").json() == []


def test_session_validation(make_student):
    a = onboard(make_student, "Amy")
    g = group_of(a)
    past = future(hours=-5)
    assert a.post(f"/groups/{g['id']}/sessions", past).json()["error"]["code"] == "in_the_past"
    assert a.post(f"/groups/{g['id']}/sessions", future(length=7)).json()["error"]["code"] == "bad_duration"
    naive = future()
    naive["starts_at"], naive["ends_at"] = naive["starts_at"][:19], naive["ends_at"][:19]
    assert a.post(f"/groups/{g['id']}/sessions", naive).json()["error"]["code"] == "timezone_required"


def test_check_in_feedback_and_reliability(make_student):
    a, b, c = (onboard(make_student, n) for n in ("Amy", "Bo", "Cal"))
    g = group_of(a, b, c)
    s = a.post(f"/groups/{g['id']}/sessions", future()).json()
    for m in (b, c):
        m.put(f"/sessions/{s['id']}/rsvp", {"status": "going"})
    now = datetime.now(UTC)
    shift_session(s["id"], now - timedelta(minutes=10), now + timedelta(minutes=50))  # live now
    live = a.post(f"/sessions/{s['id']}/check-in").json()
    assert live["status"] == "live" and live["my_checked_in"] and not live["can_check_in"]
    assert b.post(f"/sessions/{s['id']}/check-in").status_code == 200
    # Feedback only after the session ends.
    assert a.post(f"/sessions/{s['id']}/feedback", {"items": [{"profile_id": str(b.id), "helpful": True}]}
                  ).json()["error"]["code"] == "not_ended"
    shift_session(s["id"], now - timedelta(hours=3), now - timedelta(hours=1))
    ended = a.get(f"/groups/{g['id']}/sessions").json()[0]
    assert ended["status"] == "ended" and [p["display_name"] for p in ended["to_rate"]] == ["Bo"]
    # Others see who checked in, never anyone's history.
    assert {x["profile"]["display_name"]: x["checked_in"] for x in ended["attendees"]} == {
        "Amy": True, "Bo": True, "Cal": False}
    # Cal didn't check in, so can't rate; nobody can rate a no-show.
    assert c.post(f"/sessions/{s['id']}/feedback", {"items": [{"profile_id": str(a.id), "helpful": True}]}
                  ).status_code == 403
    assert a.post(f"/sessions/{s['id']}/feedback", {"items": [{"profile_id": str(c.id), "helpful": False}]}
                  ).json()["error"]["code"] == "invalid_ratee"
    r = a.post(f"/sessions/{s['id']}/feedback", {"items": [{"profile_id": str(b.id), "helpful": True}]})
    assert r.status_code == 201 and r.json() == {"saved": 1}
    assert a.post(f"/sessions/{s['id']}/feedback", {"items": [{"profile_id": str(b.id), "helpful": False}]}
                  ).json() == {"saved": 0}  # first answer stands
    assert a.get(f"/groups/{g['id']}/sessions").json()[0]["to_rate"] == []
    db = _session_factory()()
    fb = db.query(MatchFeedback).one()
    assert fb.helpful and fb.config_version == "v1" and 0 <= fb.score_at_time <= 1
    # Reliability input: Amy and Bo attended 1 of 1; Cal said "going" and didn't show (0 of 1).
    engine = to_engine_many(db, [db.get(Profile, p.id) for p in (a, b, c)])
    assert (engine[a.id].attendance.attended, engine[a.id].attendance.scheduled) == (1, 1)
    assert (engine[c.id].attendance.attended, engine[c.id].attendance.scheduled) == (0, 1)
    db.close()
    # And it never leaks through the API.
    assert "attend" not in b.get(f"/matches/{c.id}").text.lower()


def test_delete_account(make_student):
    a, b, c = (onboard(make_student, n) for n in ("Amy", "Bo", "Cal"))
    g = group_of(a, b)
    solo = group_of(a, name="Just me")
    s = a.post(f"/groups/{g['id']}/sessions", future()).json()
    a.post("/connections", {"addressee_id": str(c.id)})
    r = a.delete("/me")
    assert r.status_code == 200 and r.json() == {"deleted": True, "sign_in_removed": False}
    detail = b.get(f"/groups/{g['id']}").json()
    assert [m["profile"]["display_name"] for m in detail["members"]] == ["Bo"]
    assert detail["members"][0]["role"] == "owner"
    assert b.get(f"/groups/{solo['id']}").status_code == 404  # empty group removed
    assert b.get(f"/groups/{g['id']}/sessions").json()[0]["id"] == s["id"]  # group history kept
    assert c.get("/connections").json() == []
    assert b.get(f"/matches/{a.id}").status_code == 404
    # Signing in again with the same token starts a fresh, empty profile.
    me = a.get("/me").json()
    assert me["onboarding_completed_at"] is None and me["courses"] == []
