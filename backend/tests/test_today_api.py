from datetime import date

import pytest

from app import routes_today
from app.seed import seed

THU = date(2026, 12, 10)
SAT = date(2026, 12, 12)


@pytest.fixture
def at(monkeypatch):
    def _set(d):
        monkeypatch.setattr(routes_today, "today_local", lambda: d)
    return _set


@pytest.fixture(autouse=True)
def seeded(session):
    seed(session)


def test_today_requires_login(raw_client, at):
    at(THU)
    assert raw_client.get("/api/today").status_code == 401


def test_weekday_has_five_blocks_with_times(client, at):
    at(THU)
    body = client.get("/api/today").json()
    assert not body["is_weekend"]
    assert [(s["block"], s["start"]) for s in body["schedule"]] == [
        ("learn", "06:30"), ("move", "07:30"), ("build", "08:15"),
        ("interview", "09:30"), ("explain", "10:15"),
    ]
    assert body["schedule"][0]["mission"]["title"]


def test_today_is_stable_across_calls(client, at):
    at(THU)
    a = client.get("/api/today").json()
    b = client.get("/api/today").json()
    assert a["schedule"][0]["mission"]["id"] == b["schedule"][0]["mission"]["id"]


def test_weekend_today_is_rest_day(client, at):
    at(SAT)
    body = client.get("/api/today").json()
    assert body["is_weekend"] and body["schedule"] == []


def test_complete_awards_xp(client, at):
    at(THU)
    mid = client.get("/api/today").json()["schedule"][0]["mission"]["id"]
    body = client.post(f"/api/missions/{mid}/complete", json={"explanation": "a. b. c."}).json()
    assert body["xp"] == 75


def test_double_complete_no_double_xp(client, at):
    at(THU)
    mid = client.get("/api/today").json()["schedule"][0]["mission"]["id"]
    client.post(f"/api/missions/{mid}/complete", json={})
    body = client.post(f"/api/missions/{mid}/complete", json={}).json()
    assert body["xp"] == 50


def test_move_then_full_day(client, at):
    at(THU)
    sched = client.get("/api/today").json()["schedule"]
    client.post("/api/move/complete")
    for s in sched:
        if s["mission"]:
            client.post(f"/api/missions/{s['mission']['id']}/complete", json={})
    body = client.get("/api/today").json()
    assert body["move_done"] and body["streak"] == 1
    assert body["xp"] == 30 + 3 * 50 + 50


def test_alerts_include_devsecops_window(client, at):
    at(THU)
    alerts = client.get("/api/today").json()["alerts"]
    assert any("Practical DevSecOps" in a for a in alerts)


def test_renewal_alert_within_60_days(client, at):
    at(date(2027, 4, 15))
    alerts = client.get("/api/today").json()["alerts"]
    assert any("KodeKloud" in a and "46 days" in a for a in alerts)


def test_skip_marks_skipped(client, at):
    at(THU)
    mid = client.get("/api/today").json()["schedule"][0]["mission"]["id"]
    client.post(f"/api/missions/{mid}/skip")
    body = client.get("/api/today").json()
    assert body["schedule"][0]["mission"]["status"] == "skipped"
