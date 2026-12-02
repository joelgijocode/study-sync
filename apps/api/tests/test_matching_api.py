import json

from sqlalchemy import text

from app.db.session import get_engine

from .conftest import CSE123, INFO340, STAT311, H

TUE_3_6 = (1, 15 * H, 18 * H)
THU_6_9 = (3, 18 * H, 21 * H)


def build_scenario(make_student):
    """Viewer + three classmates with known relationships."""
    viewer = make_student("Viewer")
    viewer.onboard({CSE123: "mastery", STAT311: "solid"}, [TUE_3_6, THU_6_9],
                   {f"{CSE123}:recursion": 5, f"{CSE123}:inheritance": 1, f"{STAT311}:probability": 2},
                   environments=("quiet_library", "online"), size=3)
    ideal = make_student("Ideal")  # same courses, same times, mirrored strengths
    ideal.onboard({CSE123: "mastery", STAT311: "solid"}, [TUE_3_6, THU_6_9],
                  {f"{CSE123}:recursion": 1, f"{CSE123}:inheritance": 5, f"{STAT311}:probability": 5},
                  environments=("quiet_library", "online"), size=3)
    partial = make_student("Partial")  # one shared course, little overlap
    partial.onboard({CSE123: "pass", INFO340: "solid"}, [(1, 17 * H, 18 * H)],
                    {f"{CSE123}:recursion": 3}, environments=("cafe",), size=5)
    hidden = make_student("Hidden")
    hidden.onboard({CSE123: "mastery"}, [TUE_3_6], {f"{CSE123}:inheritance": 5}, discoverable=False)
    return viewer, ideal, partial, hidden


def test_discover_ranks_and_filters(make_student):
    viewer, ideal, partial, hidden = build_scenario(make_student)
    items = viewer.get("/matches").json()["items"]
    assert [m["student"]["display_name"] for m in items] == ["Ideal", "Partial"]
    assert items[0]["percent"] > items[1]["percent"]
    stat_only = viewer.get("/matches", params={"course_id": STAT311}).json()["items"]
    assert [m["student"]["display_name"] for m in stat_only] == ["Ideal"]
    assert viewer.get("/matches", params={"course_id": INFO340}).json()["items"] == []


def test_explanations_reflect_profile_data(make_student):
    viewer, ideal, *_ = build_scenario(make_student)
    m = viewer.get(f"/matches/{ideal.id}").json()
    assert [c["code"] for c in m["shared_courses"]] == ["CSE 123", "STAT 311"]
    assert m["overlap_minutes"] == 6 * H
    assert m["overlapping_slots"] == [{"weekday": 1, "start_min": 900, "end_min": 1080},
                                      {"weekday": 3, "start_min": 1080, "end_min": 1260}]
    assert [t["topic_name"] for t in m["you_can_help"]] == ["Recursion"]
    assert sorted(t["topic_name"] for t in m["they_can_help"]) == ["Inheritance", "Probability"]
    by_name = {c["name"]: c for c in m["components"]}
    assert by_name["schedule"]["explanation"].startswith("You have 6 hours of overlapping availability")
    assert "recursion" in by_name["complementarity"]["explanation"].lower()
    assert by_name["shared_courses"]["score"] == 1.0
    assert abs(sum(c["weight"] for c in m["components"]) - 0.85) < 1e-6  # reliability's 0.15 hidden
    # The other side sees the mirror image.
    back = ideal.get(f"/matches/{viewer.id}").json()
    assert sorted(t["topic_name"] for t in back["you_can_help"]) == ["Inheritance", "Probability"]
    assert back["score"] == m["score"]


def test_reliability_and_private_fields_never_exposed(make_student):
    viewer, ideal, *_ = build_scenario(make_student)
    raw = json.dumps([viewer.get("/matches").json(), viewer.get(f"/matches/{ideal.id}").json()]).lower()
    assert "reliab" not in raw
    assert "@uw.edu" not in raw  # no emails
    detail = viewer.get(f"/matches/{ideal.id}").json()
    assert detail["student"]["strengths"] == ["Inheritance", "Probability"]  # strengths only, no weak topics
    assert "Recursion" not in detail["student"]["strengths"]


def test_hidden_and_other_university_students_are_not_reachable(make_student):
    viewer, _, _, hidden = build_scenario(make_student)
    assert viewer.get(f"/matches/{hidden.id}").status_code == 404
    with get_engine().begin() as conn:
        conn.execute(text("INSERT INTO universities VALUES ('wsu','Washington State University','WSU',"
                          "'wsu.edu','America/Los_Angeles') ON CONFLICT DO NOTHING"))
        conn.execute(text("INSERT INTO courses VALUES ('wsu-cpts-121','wsu','CPTS 121','Program Design','CPTS')"
                          " ON CONFLICT DO NOTHING"))
    other = make_student("Cougar")
    other.patch("/me/profile", {"university_id": "wsu", "display_name": "Cougar", "year": "junior"})
    assert viewer.get(f"/matches/{other.id}").status_code == 404


def test_matches_require_onboarding(make_student):
    r = make_student("New").get("/matches")
    assert r.status_code == 409 and r.json()["error"]["code"] == "onboarding_incomplete"


def test_dashboard(make_student):
    viewer, ideal, *_ = build_scenario(make_student)
    d = viewer.get("/dashboard").json()
    assert d["onboarding"]["completed"] and d["course_count"] == 2
    assert d["top_matches"][0]["student"]["display_name"] == "Ideal"
