from datetime import date

from sqlmodel import select

from app.models import Course
from app.seed import seed


def test_seed_inserts_15_courses_once(session):
    seed(session)
    seed(session)
    assert len(session.exec(select(Course)).all()) == 15


def test_kodekloud_expiry(session):
    seed(session)
    kk = session.exec(select(Course).where(Course.name.contains("KodeKloud"))).one()
    assert kk.expires_on == date(2027, 5, 31)
    assert kk.price == "INR 9,999/yr"


def test_verdicts_follow_discovery(session):
    seed(session)
    by_verdict = {}
    for c in session.exec(select(Course)).all():
        by_verdict.setdefault(c.verdict, []).append(c.platform)
    assert sorted(by_verdict["focus"]) == sorted(["HelloInterview", "Maven", "upGrad (IIT KGP)", "Mu (Vizuara)"])
    assert by_verdict["sprint"] == ["Practical DevSecOps"]
    assert by_verdict["archive"] == ["CTO Academy"]


def test_health_ok(raw_client):
    assert raw_client.get("/api/health").json() == {"ok": True}
