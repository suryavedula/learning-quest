from datetime import date

from app.models import Course
from app.picker import pick_block, plan_day

THU = date(2026, 12, 10)
FRI = date(2026, 12, 11)


def c(name, verdict="focus", blocks=("learn",), value=3, effort=60, expires=None):
    return Course(name=name, platform=name, verdict=verdict, blocks=list(blocks),
                  value=value, effort_minutes=effort, expires_on=expires)


def test_excludes_park_cancel_archive():
    courses = [c(v, verdict=v, value=5, effort=10) for v in ("park", "cancel", "archive")]
    courses.append(c("ok", verdict="dip", value=1, effort=60))
    assert pick_block(courses, "learn", THU).name == "ok"


def test_highest_value_per_minute_wins():
    a = c("A", value=5, effort=50)  # 0.10
    b = c("B", value=4, effort=25)  # 0.16
    assert pick_block([a, b], "learn", THU).name == "B"


def test_tie_broken_by_earliest_expiry():
    none = c("none", expires=None)
    may = c("may", expires=date(2027, 5, 31))
    jan = c("jan", expires=date(2027, 1, 10))
    assert pick_block([none, may, jan], "learn", THU).name == "jan"
    assert pick_block([none, may], "learn", THU).name == "may"


def test_only_courses_listing_block():
    learn_only = c("L", blocks=["learn"], value=5, effort=10)
    builder = c("B", blocks=["build"], value=1, effort=60)
    assert pick_block([learn_only, builder], "build", THU).name == "B"


def test_friday_has_video_not_interview():
    courses = [c("I", blocks=["interview"])]
    plan = plan_day(courses, FRI)
    assert set(plan) == {"learn", "build", "video"}
    plan_thu = plan_day(courses, THU)
    assert set(plan_thu) == {"learn", "build", "interview"}
    assert plan_thu["interview"].name == "I"


def test_friday_video_uses_given_course():
    v = c("V")
    assert plan_day([], FRI, video_course=v)["video"] is v


def test_no_eligible_returns_none():
    assert pick_block([c("P", verdict="park")], "learn", THU) is None
    assert plan_day([], THU) == {"learn": None, "build": None, "interview": None}
