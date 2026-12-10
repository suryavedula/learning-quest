import bcrypt
import pytest

from app import auth
from app.config import get_settings


@pytest.fixture(autouse=True)
def real_password(monkeypatch):
    h = bcrypt.hashpw(b"correct horse", bcrypt.gensalt(rounds=4)).decode()
    monkeypatch.setenv("APP_PASSWORD_HASH", h)
    get_settings.cache_clear()
    auth.reset_rate_limit()
    yield
    get_settings.cache_clear()


def test_login_wrong_password_401(raw_client):
    assert raw_client.post("/api/login", json={"password": "nope"}).status_code == 401


def test_login_ok_sets_cookie(raw_client):
    r = raw_client.post("/api/login", json={"password": "correct horse"})
    assert r.status_code == 200
    assert "lq_session" in r.cookies


def test_protected_route_401_without_cookie(raw_client):
    assert raw_client.get("/api/me").status_code == 401


def test_protected_route_ok_after_login(raw_client):
    raw_client.post("/api/login", json={"password": "correct horse"})
    assert raw_client.get("/api/me").json() == {"user": "surya"}


def test_tampered_cookie_401(raw_client):
    raw_client.cookies.set("lq_session", "surya.forged")
    assert raw_client.get("/api/me").status_code == 401


def test_sixth_failed_login_429(raw_client):
    for _ in range(5):
        assert raw_client.post("/api/login", json={"password": "x"}).status_code == 401
    assert raw_client.post("/api/login", json={"password": "correct horse"}).status_code == 429


def test_plain_app_password_works_when_no_hash(raw_client, monkeypatch):
    monkeypatch.delenv("APP_PASSWORD_HASH", raising=False)
    monkeypatch.setenv("APP_PASSWORD", "simple pass")
    get_settings.cache_clear()
    assert raw_client.post("/api/login", json={"password": "simple pass"}).status_code == 200
    assert raw_client.post("/api/login", json={"password": "wrong"}).status_code == 401


def test_long_password_is_401_not_500(raw_client):
    assert raw_client.post("/api/login", json={"password": "x" * 100}).status_code == 401
