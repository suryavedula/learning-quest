from datetime import date

import pytest

from app import routes_courses
from app.coach import service
from app.coach.llm import FakeLLM
from app.models import Course, Mission
from app.seed import seed

THU = date(2026, 12, 10)


@pytest.fixture(autouse=True)
def seeded(session, monkeypatch):
    seed(session)
    monkeypatch.setattr(routes_courses, "today_local", lambda: THU)
    monkeypatch.setattr(service, "get_llm", lambda: FakeLLM([]))


def cid(client, name):
    return next(c["id"] for c in client.get("/api/courses").json() if c["name"] == name)


def test_list_courses(client):
    assert len(client.get("/api/courses").json()) == 15


def test_patch_progress_bounds_422(client):
    i = cid(client, "HelloInterview")
    assert client.patch(f"/api/courses/{i}", json={"progress_pct": 101}).status_code == 422
    assert client.patch(f"/api/courses/{i}", json={"verdict": "nope"}).status_code == 422
    r = client.patch(f"/api/courses/{i}", json={"progress_pct": 40, "next_lesson": "Fraud"})
    assert r.json()["progress_pct"] == 40 and r.json()["next_lesson"] == "Fraud"


def test_patch_unknown_404(client):
    assert client.patch("/api/courses/999", json={"progress_pct": 1}).status_code == 404


def test_skills_counts(client, session):
    hi = session.exec(Course.__table__.select().where(Course.name == "HelloInterview")).first()
    session.add(Mission(day=THU, block="interview", course_id=hi.id, title="t", status="done"))
    session.add(Mission(day=date(2026, 12, 11), block="video", title="v", status="done"))
    session.commit()
    skills = {s["skill"]: s for s in client.get("/api/skills").json()}
    assert skills["ml_system_design"]["done"] == 1 and skills["ml_system_design"]["target"] == 40
    assert skills["communication"]["done"] == 1
    assert skills["evals"]["done"] == 0
    assert list(skills) == ["ml_system_design", "evals", "model_internals", "ai_security", "mlops", "communication"]


def test_journal_search(client, session):
    session.add(Mission(day=date(2026, 12, 8), block="learn", title="Precision vs recall", status="done",
                        explanation="Precision is about false positives."))
    session.add(Mission(day=date(2026, 12, 9), block="learn", title="LoRA", status="done", explanation="Low-rank adapters."))
    session.add(Mission(day=date(2026, 12, 9), block="build", title="Skipped", status="skipped", explanation="x"))
    session.commit()
    all_ = client.get("/api/journal").json()
    assert [e["title"] for e in all_] == ["LoRA", "Precision vs recall"]
    assert [e["title"] for e in client.get("/api/journal?q=false pos").json()] == ["Precision vs recall"]


def test_review_fallback_without_llm(client, session):
    kk = next(c for c in client.get("/api/courses").json() if c["name"] == "KodeKloud AI plan")
    client.patch(f"/api/courses/{kk['id']}", json={"expires_on": "2027-01-20"})
    body = client.get("/api/review/weekly").json()
    assert "0/15" in body["summary"]
    assert body["renewals"] == [{"course": "KodeKloud AI plan", "expires_on": "2027-01-20", "suggestion": "decide"}]
