import pytest

from app.ai import service as ai
from app.ai.base import CourseTopics, ExtractedTopic, ExtractionError, ExtractionRequest, ExtractionResult
from app.ai.heuristic import HeuristicExtractor

from .conftest import CSE123, STAT311

TEXT = ("I'm really good at recursion. Binary trees are fine. "
        "I struggle with runtime analysis and hypothesis testing is confusing.")


class StubExtractor:
    name, model = "stub", "stub-model"

    def __init__(self, result=None, error=None):
        self.result, self.error, self.calls = result, error, []

    def extract(self, request):
        self.calls.append(request)
        if self.error:
            raise self.error
        return self.result


def setup_student(make_student):
    s = make_student("Ivy")
    s.patch("/me/profile", {"university_id": "uw", "display_name": "Ivy", "year": "sophomore"})
    s.put("/me/courses", [{"course_id": CSE123, "goal": "mastery"}, {"course_id": STAT311, "goal": "solid"}])
    return s


def test_heuristic_rates_only_named_topics():
    req = ExtractionRequest(text=TEXT, courses=[
        CourseTopics(CSE123, "CSE 123", "", ["Recursion", "Binary trees", "Runtime analysis", "Linked lists"]),
        CourseTopics(STAT311, "STAT 311", "", ["Probability", "Hypothesis testing"]),
    ])
    got = {t.topic: t.level for t in HeuristicExtractor().extract(req).topics}
    assert got == {"Recursion": 5, "Runtime analysis": 2, "Hypothesis testing": 2}


def test_draft_then_confirm_saves_only_confirmed(make_student):
    s = setup_student(make_student)
    r = s.post("/me/learning-profile/drafts", {"text": TEXT, "course_ids": [CSE123, STAT311]})
    assert r.status_code == 201, r.text
    draft = r.json()
    assert draft["provider"] == "heuristic" and draft["prompt_version"]
    assert s.get("/me").json()["topics"] == []  # nothing saved before confirmation
    items = {i["topic_name"]: i for i in draft["items"]}
    assert items["Recursion"]["evidence"] in TEXT
    # student edits one level and drops another
    ratings = [{"topic_id": items["Recursion"]["topic_id"], "level": 5},
               {"topic_id": items["Runtime analysis"]["topic_id"], "level": 3}]
    me = s.post(f"/me/learning-profile/drafts/{draft['id']}/confirm", {"ratings": ratings}).json()
    saved = {t["topic_name"]: (t["level"], t["source"]) for t in me["topics"]}
    assert saved == {"Recursion": (5, "ai_confirmed"), "Runtime analysis": (3, "self")}
    again = s.post(f"/me/learning-profile/drafts/{draft['id']}/confirm", {"ratings": ratings})
    assert again.status_code == 409


def test_validation_rejects_invented_evidence_and_unknown_topics(make_student):
    stub = StubExtractor(ExtractionResult(topics=[
        ExtractedTopic(course_code="CSE 123", topic="Recursion", level=5, evidence="really good at recursion"),
        ExtractedTopic(course_code="CSE 123", topic="Linked lists", level=1, evidence="I hate linked lists"),
        ExtractedTopic(course_code="CSE 123", topic="Quantum computing", level=4, evidence="recursion"),
        ExtractedTopic(course_code="MATH 126", topic="Vectors", level=3, evidence="recursion"),
    ], summary="Wants mastery in CSE 123."))
    ai.set_extractor_override(stub)
    s = setup_student(make_student)
    draft = s.post("/me/learning-profile/drafts", {"text": TEXT, "course_ids": [CSE123]}).json()
    assert [i["topic_name"] for i in draft["items"]] == ["Recursion"]
    reasons = {r["topic"]: r["reason"] for r in draft["rejected"]}
    assert reasons["CSE 123 · Linked lists"] == "Evidence wasn't found in your text"
    assert reasons["CSE 123 · Quantum computing"] == "Topic isn't in this course's list"
    assert reasons["MATH 126 · Vectors"] == "Course isn't one of yours"
    assert draft["provider"] == "stub" and draft["model"] == "stub-model"
    # only the student's own text and their courses' topics reach the provider
    req = stub.calls[0]
    assert req.text == TEXT and [c.code for c in req.courses] == ["CSE 123"]


def test_provider_failure_offers_manual_entry(make_student):
    ai.set_extractor_override(StubExtractor(error=ExtractionError("The AI service is unavailable right now")))
    s = setup_student(make_student)
    r = s.post("/me/learning-profile/drafts", {"text": TEXT, "course_ids": [CSE123]})
    assert r.status_code == 503
    assert r.json()["error"]["code"] == "ai_unavailable"
    assert "manually" in r.json()["error"]["message"]


def test_rate_limit(make_student, monkeypatch):
    from app.core.config import get_settings
    monkeypatch.setattr(get_settings(), "ai_drafts_per_hour", 2)
    s = setup_student(make_student)
    for _ in range(2):
        assert s.post("/me/learning-profile/drafts", {"text": TEXT, "course_ids": [CSE123]}).status_code == 201
    r = s.post("/me/learning-profile/drafts", {"text": TEXT, "course_ids": [CSE123]})
    assert r.status_code == 429 and r.json()["error"]["code"] == "rate_limited"


@pytest.mark.parametrize("body", [
    {"text": "too short", "course_ids": [CSE123]},
    {"text": TEXT, "course_ids": []},
])
def test_draft_input_validation(make_student, body):
    assert setup_student(make_student).post("/me/learning-profile/drafts", body).status_code == 422


def test_draft_requires_enrolled_courses(make_student):
    r = setup_student(make_student).post("/me/learning-profile/drafts",
                                         {"text": TEXT, "course_ids": ["uw-math-126"]})
    assert r.status_code == 400


def test_cannot_read_or_confirm_another_students_draft(make_student):
    owner = setup_student(make_student)
    draft = owner.post("/me/learning-profile/drafts", {"text": TEXT, "course_ids": [CSE123]}).json()
    other = make_student("Mallory")
    assert other.get(f"/me/learning-profile/drafts/{draft['id']}").status_code == 404
    r = other.post(f"/me/learning-profile/drafts/{draft['id']}/confirm", {"ratings": []})
    assert r.status_code == 404
