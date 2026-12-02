from .conftest import CSE123, INFO340, H

SLOT = (2, 13 * H, 16 * H)


def onboard(make_student, name, courses=None, slots=None, topics=None, **kw):
    s = make_student(name)
    s.onboard(courses or {CSE123: "solid"}, slots or [SLOT], topics or {f"{CSE123}:recursion": 3}, **kw)
    return s


def test_study_request_lifecycle(make_student):
    a, b, c = (onboard(make_student, n) for n in ("Amy", "Bo", "Cal"))
    r = a.post("/connections", {"addressee_id": str(b.id), "course_id": CSE123, "message": "Study Tue?"})
    assert r.status_code == 201
    conn = r.json()
    assert conn["direction"] == "outgoing" and conn["course"]["code"] == "CSE 123"
    assert a.post("/connections", {"addressee_id": str(b.id)}).json()["error"]["code"] == "connection_exists"
    assert b.post("/connections", {"addressee_id": str(a.id)}).status_code == 409  # reverse direction too
    incoming = b.get("/connections", params={"status": "pending"}).json()
    assert incoming[0]["direction"] == "incoming" and incoming[0]["other"]["display_name"] == "Amy"
    assert a.patch(f"/connections/{conn['id']}", {"action": "accept"}).status_code == 403
    assert c.patch(f"/connections/{conn['id']}", {"action": "accept"}).status_code == 404
    accepted = b.patch(f"/connections/{conn['id']}", {"action": "accept"}).json()
    assert accepted["status"] == "accepted"
    assert b.patch(f"/connections/{conn['id']}", {"action": "decline"}).status_code == 409
    match = a.get(f"/matches/{b.id}").json()
    assert match["connection_status"] == "accepted"
    assert a.patch(f"/connections/{conn['id']}", {"action": "cancel"}).json()["status"] == "cancelled"
    assert a.post("/connections", {"addressee_id": str(b.id)}).status_code == 201  # can reconnect later


def test_request_validation(make_student):
    a = onboard(make_student, "Amy")
    b = onboard(make_student, "Bo", courses={CSE123: "pass", INFO340: "pass"},
                topics={f"{INFO340}:react-state": 2})
    r = a.post("/connections", {"addressee_id": str(b.id), "course_id": INFO340})
    assert r.json()["error"]["code"] == "course_not_shared"
    assert a.post("/connections", {"addressee_id": str(a.id)}).status_code == 404


def test_block_hides_and_cancels(make_student):
    a, b = onboard(make_student, "Amy"), onboard(make_student, "Bo")
    conn = a.post("/connections", {"addressee_id": str(b.id)}).json()
    assert b.put(f"/blocks/{a.id}").status_code == 204
    assert [p["display_name"] for p in b.get("/blocks").json()] == ["Amy"]
    assert a.get("/matches").json()["items"] == []
    assert a.get(f"/matches/{b.id}").status_code == 404
    assert a.post("/connections", {"addressee_id": str(b.id)}).status_code == 404
    assert a.get("/connections").json()[0]["status"] == "cancelled"
    assert conn["status"] == "pending"
    assert b.delete(f"/blocks/{a.id}").status_code == 204
    assert len(a.get("/matches").json()["items"]) == 1


def test_group_create_join_leave(make_student):
    owner, x, y, z = (onboard(make_student, n) for n in ("Owner", "Xi", "Yu", "Zed"))
    outsider = onboard(make_student, "Out", courses={INFO340: "solid"}, topics={f"{INFO340}:the-dom": 3})
    r = owner.post("/groups", {"course_id": CSE123, "name": "Trees crew", "max_size": 3})
    assert r.status_code == 201
    g = r.json()
    assert g["my_role"] == "owner" and g["member_count"] == 1 and g["quality"] is None
    assert outsider.get(f"/groups/{g['id']}").status_code == 404  # not in the course
    assert outsider.post(f"/groups/{g['id']}/join").status_code == 404
    joined = x.post(f"/groups/{g['id']}/join").json()
    assert joined["member_count"] == 2 and joined["quality"]["shared_slots"]
    owners_view = [m for m in joined["members"] if m["profile"]["display_name"] == "Owner"][0]
    assert 0 <= owners_view["compatibility_percent"] <= 100
    assert x.post(f"/groups/{g['id']}/join").json()["error"]["code"] == "already_member"
    y.post(f"/groups/{g['id']}/join")
    assert z.post(f"/groups/{g['id']}/join").json()["error"]["code"] == "group_full"
    # owner leaves: ownership passes to the earliest remaining member
    assert owner.post(f"/groups/{g['id']}/leave").status_code == 204
    after = x.get(f"/groups/{g['id']}").json()
    assert after["my_role"] == "owner" and after["member_count"] == 2
    listed = x.get("/groups", params={"mine": True}).json()
    assert [grp["name"] for grp in listed] == ["Trees crew"]


def test_group_creation_requires_enrollment(make_student):
    s = onboard(make_student, "Amy")
    r = s.post("/groups", {"course_id": INFO340, "name": "React"})
    assert r.status_code == 400 and r.json()["error"]["code"] == "not_enrolled"
    assert s.post("/groups", {"course_id": CSE123, "name": "X", "max_size": 6}).status_code == 422


def test_closed_group_hidden_from_non_members(make_student):
    owner, other = onboard(make_student, "Owner"), onboard(make_student, "Other")
    g = owner.post("/groups", {"course_id": CSE123, "name": "Private", "is_open": False}).json()
    assert other.get(f"/groups/{g['id']}").status_code == 404
    assert other.get("/groups").json() == []


def test_suggestions_rank_by_group_fit_and_are_member_only(make_student):
    m1 = onboard(make_student, "M1", topics={f"{CSE123}:recursion": 1})
    m2 = onboard(make_student, "M2", topics={f"{CSE123}:recursion": 2})
    helper = onboard(make_student, "Helper", topics={f"{CSE123}:recursion": 5})
    busy = onboard(make_student, "Busy", slots=[(6, 8 * H, 9 * H)], topics={f"{CSE123}:recursion": 3})
    g = m1.post("/groups", {"course_id": CSE123, "name": "Recursion help"}).json()
    m2.post(f"/groups/{g['id']}/join")
    sugg = m1.get(f"/groups/{g['id']}/suggestions").json()
    assert [s["profile"]["display_name"] for s in sugg] == ["Helper", "Busy"]
    assert sugg[0]["quality_gain"] > sugg[1]["quality_gain"]
    assert "only time slot everyone shares" in sugg[1]["reason"]
    assert helper.get(f"/groups/{g['id']}/suggestions").status_code == 404
    assert busy.get(f"/groups/{g['id']}/suggestions").status_code == 404
