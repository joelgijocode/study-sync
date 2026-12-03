import pytest

from app.core.errors import AppError
from app.services.courses import normalize_code

from .conftest import H


@pytest.mark.parametrize(("raw", "expected"), [
    ("MATH 394", "MATH 394"), ("math394", "MATH 394"), ("  Info   200a ", "INFO 200A"), ("a a 210", "A A 210"),
])
def test_normalize_code(raw, expected):
    assert normalize_code(raw) == expected


@pytest.mark.parametrize("raw", ["394", "MATH", "MATH 39", "MATH 3945", "DROP TABLE", "M@TH 394"])
def test_normalize_code_rejects(raw):
    with pytest.raises(AppError):
        normalize_code(raw)


def setup(make_student, name="Ana"):
    s = make_student(name)
    s.patch("/me/profile", {"university_id": "uw", "display_name": name, "year": "junior"})
    return s


def test_student_adds_course_with_topics_and_everyone_can_find_it(make_student, client):
    s = setup(make_student)
    r = s.post("/courses", {"code": "math 409", "title": "Discrete Optimization",
                            "topics": ["Linear programming", "Duality", "duality", " "]})
    assert r.status_code == 201, r.text
    c = r.json()
    assert c["code"] == "MATH 409" and c["id"] == "uw-math-409" and c["is_verified"] is False
    assert [t["name"] for t in c["topics"]] == ["Linear programming", "Duality"]
    found = client.get("/api/v1/courses", params={"q": "MATH 409"}).json()
    assert [x["code"] for x in found] == ["MATH 409"]
    assert s.put("/me/courses", [{"course_id": "uw-math-409", "goal": "solid"}]).status_code == 200


def test_duplicates_point_to_the_existing_course(make_student):
    s = setup(make_student)
    r = s.post("/courses", {"code": "CSE 123", "title": "Whatever"})
    assert r.status_code == 409 and r.json()["error"]["details"] == {"course_id": "uw-cse-123"}
    s.post("/courses", {"code": "INFO 498", "title": "Special Topics"})
    again = s.post("/courses", {"code": "info498", "title": "Special Topics again"})
    assert again.status_code == 409 and again.json()["error"]["details"]["course_id"] == "uw-info-498"


def test_validation_and_auth(make_student, client):
    assert client.post("/api/v1/courses", json={"code": "MATH 409", "title": "X Y Z"}).status_code == 401
    s = make_student("NoUni")
    r = s.post("/courses", {"code": "MATH 409", "title": "Discrete"})
    assert r.json()["error"]["code"] == "university_required"
    s = setup(make_student, "Bo")
    assert s.post("/courses", {"code": "not a code", "title": "Discrete"}).json()["error"]["code"] == \
        "invalid_course_code"
    assert s.post("/courses", {"code": "MATH 409", "title": "ab"}).status_code == 422
    assert s.post("/courses", {"code": "MATH 409", "title": "Fine", "topics": ["x"]}).status_code == 422


def test_rate_limit(make_student):
    s = setup(make_student)
    for n in range(5):
        assert s.post("/courses", {"code": f"ART {100 + n}", "title": "Studio Art"}).status_code == 201
    r = s.post("/courses", {"code": "ART 199", "title": "Studio Art"})
    assert r.status_code == 429 and r.json()["error"]["code"] == "rate_limited"


def test_adding_topics(make_student):
    owner, other = setup(make_student, "Owner"), setup(make_student, "Other")
    owner.post("/courses", {"code": "MATH 409", "title": "Discrete Optimization"})
    # must be enrolled
    assert other.post("/courses/uw-math-409/topics", {"name": "Duality"}).status_code == 403
    other.put("/me/courses", [{"course_id": "uw-math-409", "goal": "pass"}])
    r = other.post("/courses/uw-math-409/topics", {"name": "Duality"})
    assert r.status_code == 201 and [t["name"] for t in r.json()["topics"]] == ["Duality"]
    assert other.post("/courses/uw-math-409/topics", {"name": "duality"}).status_code == 409
    # curated catalog topics are fixed
    other.put("/me/courses", [{"course_id": "uw-cse-123", "goal": "pass"}])
    assert other.post("/courses/uw-cse-123/topics", {"name": "Stuff"}).status_code == 403
    assert other.post("/courses/uw-nope-999/topics", {"name": "Stuff"}).status_code == 404


def test_student_course_works_in_matching(make_student):
    slots = [(1, 15 * H, 18 * H)]
    a = make_student("Ann")
    a.patch("/me/profile", {"university_id": "uw"})
    a.post("/courses", {"code": "MATH 409", "title": "Discrete Optimization", "topics": ["Duality", "Simplex method"]})
    a.onboard({"uw-math-409": "mastery"}, slots, {"uw-math-409:duality": 5, "uw-math-409:simplex-method": 1})
    b = make_student("Ben")
    b.onboard({"uw-math-409": "mastery"}, slots, {"uw-math-409:duality": 1, "uw-math-409:simplex-method": 5})
    m = a.get(f"/matches/{b.id}").json()
    assert [c["code"] for c in m["shared_courses"]] == ["MATH 409"]
    assert [t["topic_name"] for t in m["you_can_help"]] == ["Duality"]
    assert [t["topic_name"] for t in m["they_can_help"]] == ["Simplex method"]
