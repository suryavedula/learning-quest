from datetime import date, timedelta

import pytest

from app import recall, routes_recall, routes_today
from app.coach import service
from app.coach.llm import FakeLLM
from app.models import Mission, RecallItem
from app.seed import seed

THU = date(2026, 12, 10)
FRI = date(2026, 12, 11)


@pytest.fixture(autouse=True)
def seeded(session):
    seed(session)


@pytest.fixture
def at(monkeypatch):
    def _set(d):
        monkeypatch.setattr(routes_today, "today_local", lambda: d)
        monkeypatch.setattr(routes_recall, "today_local", lambda: d)
    return _set


def item(session, due, idx=0):
    m = Mission(day=due - timedelta(days=1), block="learn", title="Evals basics", status="done", explanation="x")
    session.add(m)
    session.commit()
    it = RecallItem(mission_id=m.id, concept=m.title, due_on=due, interval_idx=idx)
    session.add(it)
    session.commit()
    return it


def test_intervals_1_3_7_21(session):
    it = item(session, THU)
    dues = []
    for _ in range(3):
        recall.apply_answer(session, it, "clear", THU)
        dues.append((it.due_on - THU).days)
    assert dues == [3, 7, 21]
    recall.apply_answer(session, it, "clear", THU)
    assert it.retired


def test_miss_resets_to_1_day(session):
    it = item(session, THU, idx=2)
    recall.apply_answer(session, it, "fuzzy", THU)
    assert it.interval_idx == 0 and it.due_on == THU + timedelta(days=1)
    recall.apply_answer(session, it, None, THU)
    assert it.interval_idx == 0


def test_max_5_due_oldest_first(session):
    for k in range(7):
        item(session, THU - timedelta(days=k))
    item(session, THU + timedelta(days=1))  # not due
    due = recall.due_items(session, THU)
    assert len(due) == 5
    assert due[0].due_on == THU - timedelta(days=6)


def test_completion_with_explanation_creates_recall(client, at, monkeypatch, session):
    monkeypatch.setattr(service, "get_llm", lambda: FakeLLM([]))
    at(THU)
    mid = client.get("/api/today").json()["schedule"][0]["mission"]["id"]
    client.post(f"/api/missions/{mid}/complete", json={"explanation": "a. b. c."})
    at(FRI)
    qs = client.get("/api/recall").json()
    assert len(qs) == 1 and "from memory" in qs[0]["question"]


def test_answer_endpoint_schedules(client, at, monkeypatch, session):
    it = item(session, THU)
    monkeypatch.setattr(service, "get_llm", lambda: FakeLLM([{"rating": "clear", "follow_up": None}]))
    at(THU)
    r = client.post(f"/api/recall/{it.id}", json={"answer": "it is..."}).json()
    assert r["rating"] == "clear" and r["next_due"] == (THU + timedelta(days=3)).isoformat()


def test_video_xp_on_recorded_once(client, at, monkeypatch):
    monkeypatch.setattr(service, "get_llm", lambda: FakeLLM([]))
    at(FRI)
    sched = client.get("/api/today").json()["schedule"]
    video = next(s for s in sched if s["block"] == "video")["mission"]
    client.post(f"/api/missions/{video['id']}/video", json={"step": "scripted"})
    client.post(f"/api/missions/{video['id']}/video", json={"step": "recorded"})
    body = client.post(f"/api/missions/{video['id']}/video", json={"step": "recorded"}).json()
    assert body["xp"] == 100  # mission 50 + video 50, once
    v = next(s for s in body["schedule"] if s["block"] == "video")["mission"]
    assert v["status"] == "done" and v["video"] == {"scripted": True, "recorded": True, "published": False}


def test_video_outline_fallback(client, at, monkeypatch):
    monkeypatch.setattr(service, "get_llm", lambda: FakeLLM([]))
    at(FRI)
    sched = client.get("/api/today").json()["schedule"]
    vid = next(s for s in sched if s["block"] == "video")["mission"]["id"]
    out = client.get(f"/api/missions/{vid}/video-outline").json()
    assert 3 <= len(out["outline"]) <= 5 and out["followups"]
