"""Deterministic mission picking: most value per minute, ties by earliest expiry."""
from datetime import date

from app.models import Course

ELIGIBLE = {"focus", "sprint", "dip"}
FRIDAY = 4


def _key(course: Course) -> tuple:
    score = course.value / max(course.effort_minutes, 1)
    expiry = course.expires_on or date.max
    return (-score, expiry, course.name)


def pick_block(courses: list[Course], block: str, today: date) -> Course | None:
    candidates = [c for c in courses if c.verdict in ELIGIBLE and block in (c.blocks or [])]
    return min(candidates, key=_key) if candidates else None


def plan_day(courses: list[Course], today: date, video_course: Course | None = None) -> dict:
    plan = {
        "learn": pick_block(courses, "learn", today),
        "build": pick_block(courses, "build", today),
    }
    if today.weekday() == FRIDAY:
        plan["video"] = video_course
    else:
        plan["interview"] = pick_block(courses, "interview", today)
    return plan
