"""Tests for the final-review fix pass."""
from datetime import date, timedelta

import bcrypt
import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session

from app import auth, recall, routes_courses, routes_today
from app.coach import service
from app.coach.llm import FakeLLM, OpenAILLM
from app.config import get_settings
from app.main import app
from app.models import Mission, RecallItem
from app.seed import seed

THU = date(2026, 12, 10)


@pytest.fixture(autouse=True)
def seeded(session):
    seed(session)


def test_concurrent_first_open_does_not_500(client, engine, monkeypatch):
    monkeypatch.setattr(routes_today, "today_local", lambda: THU)

    real_plan = routes_today.plan_day

    def racing_plan(*a, **kw):  # another device creates today's learn mission mid-request
        with Session(engine) as other:
            other.add(Mission(day=THU, block="learn", title="other device", why="x"))
            other.commit()
        return real_plan(*a, **kw)

    monkeypatch.setattr(routes_today, "plan_day", racing_plan)
    monkeypatch.setattr(service, "get_llm", lambda: FakeLLM([]))
    r = client.get("/api/today")
    assert r.status_code == 200
    assert len([s for s in r.json()["schedule"] if s["mission"]]) == 3


def test_interactive_openai_calls_fail_fast():
    llm = OpenAILLM("sk-test", "some-model")
    assert llm._client.timeout == 5
    assert llm._client.max_retries == 0


def test_coach_outage_keeps_recall_progress(session):
    m = Mission(day=THU, block="learn", title="LoRA", status="done", explanation="x")
    session.add(m)
    session.commit()
    it = RecallItem(mission_id=m.id, concept="LoRA", due_on=THU, interval_idx=2)
    session.add(it)
    session.commit()
    recall.apply_answer(session, it, None, THU)
    assert it.interval_idx == 2 and it.due_on == THU + timedelta(days=1)


@pytest.fixture
def real_pw(monkeypatch):
    monkeypatch.setenv("APP_PASSWORD_HASH", bcrypt.hashpw(b"right", bcrypt.gensalt(rounds=4)).decode())
    get_settings.cache_clear()
    auth.reset_rate_limit()
    yield
    get_settings.cache_clear()
    auth.reset_rate_limit()


def test_one_ip_cannot_lock_out_another(real_pw, raw_client):
    attacker = TestClient(app, client=("6.6.6.6", 1))
    for _ in range(6):
        attacker.post("/api/login", json={"password": "x"})
    owner = TestClient(app, client=("1.2.3.4", 1))
    assert owner.post("/api/login", json={"password": "right"}).status_code == 200


def test_global_cap_bounds_distributed_guessing(real_pw, raw_client):
    for i in range(auth.GLOBAL_MAX_FAILS):
        TestClient(app, client=(f"10.0.{i // 250}.{i % 250}", 1)).post("/api/login", json={"password": "x"})
    fresh = TestClient(app, client=("9.9.9.9", 1))
    assert fresh.post("/api/login", json={"password": "x"}).status_code == 429


def test_course_finished_awards_200_once(client, monkeypatch):
    monkeypatch.setattr(routes_courses, "today_local", lambda: THU)
    monkeypatch.setattr(routes_today, "today_local", lambda: THU)
    monkeypatch.setattr(service, "get_llm", lambda: FakeLLM([]))
    cid = client.get("/api/courses").json()[0]["id"]
    client.patch(f"/api/courses/{cid}", json={"progress_pct": 100})
    client.patch(f"/api/courses/{cid}", json={"progress_pct": 100})
    assert client.get("/api/today").json()["xp"] == 200
