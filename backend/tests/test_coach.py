from datetime import date

import pytest

from app import routes_today
from app.coach import service
from app.coach.llm import FakeLLM, LLMError
from app.models import Course, Mission
from app.seed import seed

THU = date(2026, 12, 10)


class BoomLLM:
    def json(self, system, user, schema):
        raise LLMError("timeout")


class GarbageLLM:
    def json(self, system, user, schema):
        return {"unexpected": 1}


@pytest.fixture
def at(monkeypatch):
    monkeypatch.setattr(routes_today, "today_local", lambda: THU)


@pytest.fixture(autouse=True)
def seeded(session):
    seed(session)


def use_llm(monkeypatch, llm):
    monkeypatch.setattr(service, "get_llm", lambda: llm)


def test_rate_clear_returns_clear():
    llm = FakeLLM([{"rating": "clear", "follow_up": None}])
    assert service.rate_explanation(llm, "evals", "x")["rating"] == "clear"


def test_invalid_json_falls_back():
    assert service.rate_explanation(GarbageLLM(), "evals", "x") == {"rating": None, "follow_up": None}
    assert service.why_line(GarbageLLM(), Course(name="c", platform="p"), "learn") == service.WHY_FALLBACK


def test_smaller_mission_fallback():
    assert service.smaller_mission(BoomLLM(), Mission(day=THU, block="learn", title="t"), 10) == service.SMALLER_FALLBACK


def test_why_line_truncated_to_20_words():
    llm = FakeLLM([{"why": " ".join(["w"] * 30)}])
    assert len(service.why_line(llm, Course(name="c", platform="p"), "learn").split()) == 20


def test_rate_clear_awards_bonus(client, at, monkeypatch):
    use_llm(monkeypatch, FakeLLM([{"why": "Because."}] * 3 + [{"rating": "clear", "follow_up": None}]))
    mid = client.get("/api/today").json()["schedule"][0]["mission"]["id"]
    body = client.post(f"/api/missions/{mid}/complete", json={"explanation": "a. b. c."}).json()
    assert body["xp"] == 100
    assert body["schedule"][0]["mission"]["rating"] == "clear"


def test_timeout_falls_back_and_mission_still_logs(client, at, monkeypatch):
    use_llm(monkeypatch, BoomLLM())
    sched = client.get("/api/today").json()["schedule"]
    assert sched[0]["mission"]["why"] == service.WHY_FALLBACK
    mid = sched[0]["mission"]["id"]
    body = client.post(f"/api/missions/{mid}/complete", json={"explanation": "a. b. c."}).json()
    assert body["xp"] == 75
    assert body["schedule"][0]["mission"]["status"] == "done"


def test_why_line_cached_once(client, at, monkeypatch):
    calls = []

    class Counting:
        def json(self, system, user, schema):
            calls.append(1)
            return {"why": "Because."}

    use_llm(monkeypatch, Counting())
    client.get("/api/today")
    n = len(calls)
    client.get("/api/today")
    assert n == 3 and len(calls) == 3


def test_smaller_endpoint(client, at, monkeypatch):
    use_llm(monkeypatch, FakeLLM([{"why": "B."}] * 3 + [{"task": "Watch the first 10 minutes."}]))
    mid = client.get("/api/today").json()["schedule"][0]["mission"]["id"]
    r = client.post(f"/api/missions/{mid}/smaller", json={"minutes": 10}).json()
    assert r == {"task": "Watch the first 10 minutes."}


def test_no_key_means_fallback_llm(monkeypatch):
    from app.config import get_settings
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    get_settings.cache_clear()
    with pytest.raises(LLMError):
        service.get_llm().json("s", "u", {})
    get_settings.cache_clear()


def test_fuzzy_returns_follow_up_and_no_bonus(client, at, monkeypatch):
    use_llm(monkeypatch, FakeLLM([{"why": "B."}] * 3 + [{"rating": "fuzzy", "follow_up": "Why not accuracy?"}]))
    mid = client.get("/api/today").json()["schedule"][0]["mission"]["id"]
    body = client.post(f"/api/missions/{mid}/complete", json={"explanation": "a"}).json()
    assert body["coach"] == {"rating": "fuzzy", "follow_up": "Why not accuracy?"}
    assert body["xp"] == 75
