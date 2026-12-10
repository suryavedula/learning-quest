from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlmodel import Session, select

from app import game
from app.auth import require_user
from app.clock import today_local
from app.db import get_session
from app.models import Course, Mission
from app.review import weekly_review

router = APIRouter(prefix="/api", dependencies=[Depends(require_user)])
SKILLS = ["ml_system_design", "evals", "model_internals", "ai_security", "mlops", "communication"]
SKILL_TARGET = 40


@router.get("/courses")
def list_courses(session: Session = Depends(get_session)) -> list[Course]:
    return list(session.exec(select(Course).order_by(Course.id)).all())


class CoursePatch(BaseModel):
    progress_pct: int | None = Field(default=None, ge=0, le=100)
    verdict: Literal["focus", "sprint", "dip", "park", "cancel", "archive"] | None = None
    expires_on: date | None = None
    next_lesson: str | None = None
    notes: str | None = None
    value: int | None = Field(default=None, ge=1, le=5)
    effort_minutes: int | None = Field(default=None, ge=5, le=240)


@router.patch("/courses/{course_id}")
def patch_course(course_id: int, body: CoursePatch, session: Session = Depends(get_session)) -> Course:
    c = session.get(Course, course_id)
    if not c:
        raise HTTPException(404, "Course not found")
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(c, k, v)
    session.add(c)
    session.commit()
    session.refresh(c)
    if c.progress_pct == 100:
        game.award(session, today_local(), "course", game.XP["course"], f"course:{c.id}")
    return c


@router.get("/skills")
def skills(session: Session = Depends(get_session)) -> list[dict]:
    counts = {s: 0 for s in SKILLS}
    for m in session.exec(select(Mission).where(Mission.status == "done")).all():
        if m.block == "video":
            counts["communication"] += 1
        course = session.get(Course, m.course_id) if m.course_id else None
        for s in (course.skills if course else []) or []:
            if s in counts:
                counts[s] += 1
    return [{"skill": s, "done": counts[s], "target": SKILL_TARGET} for s in SKILLS]


@router.get("/journal")
def journal(q: str | None = None, session: Session = Depends(get_session)) -> list[dict]:
    rows = session.exec(select(Mission).where(
        Mission.status == "done", Mission.block != "video", Mission.explanation.is_not(None))
        .order_by(Mission.day.desc(), Mission.id.desc())).all()
    needle = (q or "").lower().strip()
    return [
        {"id": m.id, "day": m.day.isoformat(), "title": m.title, "explanation": m.explanation, "rating": m.rating}
        for m in rows
        if not needle or needle in m.title.lower() or needle in (m.explanation or "").lower()
    ]


@router.get("/review/weekly")
def review(session: Session = Depends(get_session)) -> dict:
    return weekly_review(session, today_local())
