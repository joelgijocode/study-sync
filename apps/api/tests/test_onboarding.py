from .conftest import CSE123, INFO340, STAT311, H


def test_onboarding_persists_across_requests(make_student):
    s = make_student("Ana")
    s.onboard({CSE123: "mastery", STAT311: "solid"}, [(1, 15 * H, 17 * H), (3, 18 * H, 20 * H)],
              {f"{CSE123}:recursion": 5, f"{STAT311}:probability": 2})
    me = s.get("/me").json()  # a fresh request, as after a page refresh
    assert [c["course"]["code"] for c in me["courses"]] == ["CSE 123", "STAT 311"]
    assert {c["course"]["code"]: c["goal"] for c in me["courses"]} == {"CSE 123": "mastery", "STAT 311": "solid"}
    assert me["availability"] == [{"weekday": 1, "start_min": 900, "end_min": 1020},
                                  {"weekday": 3, "start_min": 1080, "end_min": 1200}]
    assert {t["topic_name"]: t["level"] for t in me["topics"]} == {"Recursion": 5, "Probability": 2}
    assert me["onboarding"]["completed"] is True and me["onboarding_completed_at"]


def test_course_validation(make_student):
    s = make_student("Ben")
    r = s.put("/me/courses", [{"course_id": CSE123, "goal": "pass"}])
    assert r.status_code == 400 and r.json()["error"]["code"] == "university_required"
    s.patch("/me/profile", {"university_id": "uw"})
    r = s.put("/me/courses", [{"course_id": "uw-fake-999", "goal": "pass"}])
    assert r.status_code == 400 and r.json()["error"]["details"] == ["uw-fake-999"]
    r = s.put("/me/courses", [{"course_id": CSE123, "goal": "pass"}] * 2)
    assert r.json()["error"]["code"] == "duplicate_course"
    r = s.put("/me/courses", [{"course_id": CSE123, "goal": "expert"}])
    assert r.status_code == 422 and r.json()["error"]["code"] == "validation_error"


def test_unknown_university_rejected(make_student):
    r = make_student("Cy").patch("/me/profile", {"university_id": "mit"})
    assert r.status_code == 400 and r.json()["error"]["code"] == "unknown_university"


def test_availability_is_merged_and_validated(make_student):
    s = make_student("Dee")
    r = s.put("/me/availability", [{"weekday": 0, "start_min": 540, "end_min": 600},
                                   {"weekday": 0, "start_min": 600, "end_min": 660},
                                   {"weekday": 0, "start_min": 630, "end_min": 720}])
    assert r.json()["availability"] == [{"weekday": 0, "start_min": 540, "end_min": 720}]
    bad = s.put("/me/availability", [{"weekday": 0, "start_min": 600, "end_min": 540}])
    assert bad.status_code == 422
    bad = s.put("/me/availability", [{"weekday": 7, "start_min": 60, "end_min": 120}])
    assert bad.status_code == 422


def test_complete_requires_all_steps(make_student):
    s = make_student("Eve")
    s.patch("/me/profile", {"university_id": "uw", "display_name": "Eve", "year": "junior"})
    r = s.post("/me/onboarding/complete")
    assert r.status_code == 409
    assert r.json()["error"]["details"] == ["courses", "availability", "learning_profile"]


def test_dropping_a_course_drops_its_topics(make_student):
    s = make_student("Fay")
    s.onboard({CSE123: "solid", INFO340: "solid"}, [(0, 9 * H, 11 * H)],
              {f"{CSE123}:recursion": 4, f"{INFO340}:the-dom": 2})
    me = s.put("/me/courses", [{"course_id": INFO340, "goal": "solid"}]).json()
    assert [t["topic_name"] for t in me["topics"]] == ["The DOM"]


def test_topics_must_belong_to_enrolled_courses(make_student):
    s = make_student("Gus")
    s.patch("/me/profile", {"university_id": "uw"})
    s.put("/me/courses", [{"course_id": CSE123, "goal": "pass"}])
    r = s.put("/me/topics", [{"topic_id": f"{STAT311}:probability", "level": 3}])
    assert r.status_code == 400 and r.json()["error"]["code"] == "unknown_topic"
    r = s.put("/me/topics", [{"topic_id": f"{CSE123}:recursion", "level": 6}])
    assert r.status_code == 422


def test_catalog_search(client):
    r = client.get("/api/v1/courses", params={"q": "cse 12"})
    codes = [c["code"] for c in r.json()]
    assert codes == ["CSE 121", "CSE 122", "CSE 123"]
    assert len(r.json()[0]["topics"]) >= 5
    assert client.get("/api/v1/universities").json()[0]["timezone"] == "America/Los_Angeles"
