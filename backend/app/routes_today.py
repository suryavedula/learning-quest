from datetime import date, timedelta

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from app import game, recall
from app.auth import require_user
from app.clock import today_local
from app.coach import service as coach
from app.db import get_session
from app.models import Course, DayLog, Mission
from app.picker import pick_block, plan_day
from app.routes_recall import video_state

router = APIRouter(prefix="/api", dependencies=[Depends(require_user)])

SCHEDULE = [
    ("learn", "06:30", "07:30"), ("move", "07:30", "08:00"), ("build", "08:15", "09:15"),
    ("interview", "09:30", "10:15"), ("explain", "10:15", "10:30"),
]
AFTERNOON = ("afternoon", "14:00", "15:30")
FREE_CHOICE = "Free choice: pick anything from your Focus list"
VIDEO_FALLBACK = "Teach your best concept of the week on video"
RENEWAL_WINDOW = 60


def _title(course: Course | None, block: str) -> str:
    if course is None:
        return VIDEO_FALLBACK if block == "video" else FREE_CHOICE
    if block == "video":
        return f"Video: explain a concept from {course.name}"
    return f"{course.name}: {course.next_lesson}" if course.next_lesson else course.name


def _video_course(session: Session) -> Course | None:
    q = (select(Course).join(Mission, Mission.course_id == Course.id)
         .where(Mission.rating == "clear", Course.verdict == "focus")
         .order_by(Mission.day.desc(), Mission.id.desc()))
    return session.exec(q).first()


def _ensure_missions(session: Session, today: date) -> dict[str, Mission]:
    def current() -> dict[str, Mission]:
        return {m.block: m for m in session.exec(select(Mission).where(Mission.day == today)).all()}

    existing = current()
    courses = list(session.exec(select(Course)).all())
    wanted = plan_day(courses, today, video_course=_video_course(session))
    if game.afternoon_unlocked(session, today):
        wanted["afternoon"] = pick_block(courses, "build", today)
    for block, course in wanted.items():
        if block in existing:
            continue
        m = Mission(day=today, block=block, course_id=course.id if course else None,
                    title=_title(course, block), why="" if course else coach.WHY_FALLBACK)
        if block == "afternoon":
            m.title = f"Bonus deep work: {m.title}"
        session.add(m)
        try:
            session.commit()  # one row at a time: another device may have created it already
        except IntegrityError:
            session.rollback()
    existing = current()
    missing_why = [m for m in existing.values() if not m.why]
    if missing_why:  # coach work happens after the rows exist, so a slow model never blocks inserts
        llm = coach.get_llm()
        for m in missing_why:
            course = session.get(Course, m.course_id) if m.course_id else None
            m.why = coach.why_line(llm, course, m.block) if course else coach.WHY_FALLBACK
            session.add(m)
        session.commit()
    return existing


def _mission_json(m: Mission | None, session: Session) -> dict | None:
    if m is None:
        return None
    course = session.get(Course, m.course_id) if m.course_id else None
    return {
        "id": m.id, "block": m.block, "title": m.title, "why": m.why, "status": m.status,
        "explanation": None if m.block == "video" else m.explanation, "rating": m.rating,
        "url": course.url if course else None,
        "video": video_state(m) if m.block == "video" else None,
    }


def _alerts(session: Session, today: date) -> list[str]:
    alerts = []
    for c in session.exec(select(Course).order_by(Course.expires_on)).all():
        if c.expires_on and 0 <= (c.expires_on - today).days <= RENEWAL_WINDOW:
            days = (c.expires_on - today).days
            alerts.append(f"{c.name} renews on {c.expires_on:%d %b %Y} ({days} days): keep or cancel?")
        if c.notes and "window unknown" in c.notes:
            alerts.append(f"{c.platform}: lab window unknown. Check it before opening any labs.")
    return alerts


def _fresh_start(session: Session, today: date) -> bool:
    prev = today - timedelta(days=1)
    while prev.weekday() >= 5:
        prev -= timedelta(days=1)
    had_history = bool(session.exec(select(DayLog).where(DayLog.day < prev)).first())
    return had_history and not game.day_counts(session, prev)


def today_payload(session: Session, today: date) -> dict:
    xp = game.total_xp(session)
    name, into, size = game.level(xp)
    done, target = game.week_progress(session, today)
    is_weekend = today.weekday() >= 5
    log = session.get(DayLog, today)
    body = {
        "date": today.isoformat(), "is_weekend": is_weekend, "schedule": [],
        "move_done": bool(log and log.move_done), "streak": game.streak(session, today),
        "xp": xp, "level": {"name": name, "into": into, "size": size},
        "week": {"done": done, "target": target},
        "afternoon_unlocked": game.afternoon_unlocked(session, today),
        "alerts": _alerts(session, today),
        "fresh_start": (not is_weekend) and _fresh_start(session, today),
    }
    if is_weekend:
        return body
    missions = _ensure_missions(session, today)
    rows = list(SCHEDULE)
    if today.weekday() == 4:
        rows[3] = ("video", "09:30", "10:15")
    if "afternoon" in missions:
        rows.append(AFTERNOON)
    body["schedule"] = [
        {"block": b, "start": s, "end": e, "mission": _mission_json(missions.get(b), session)}
        for b, s, e in rows
    ]
    return body


@router.get("/today")
def get_today(session: Session = Depends(get_session)) -> dict:
    return today_payload(session, today_local())


class CompleteIn(BaseModel):
    explanation: str | None = None


def _mission(session: Session, mission_id: int) -> Mission:
    m = session.get(Mission, mission_id)
    if not m:
        raise HTTPException(404, "Mission not found")
    return m


@router.post("/missions/{mission_id}/complete")
def complete(mission_id: int, body: CompleteIn, session: Session = Depends(get_session)) -> dict:
    m = _mission(session, mission_id)
    first_time = m.status != "done"
    m.status = "done"
    if body.explanation and body.explanation.strip():
        m.explanation = body.explanation.strip()
    result = None
    if m.explanation and m.rating is None:
        result = coach.rate_explanation(coach.get_llm(), m.title, m.explanation)
        m.rating = result["rating"]
    session.add(m)
    session.commit()
    game.award(session, m.day, "mission", game.XP["mission"], f"mission:{m.id}")
    if m.explanation:
        game.award(session, m.day, "explanation", game.XP["explanation"], f"expl:{m.id}")
    if m.rating == "clear":
        game.award(session, m.day, "clear", game.XP["clear"], f"clear:{m.id}")
    if first_time:
        recall.on_mission_done(session, m)
    game.check_bonuses(session, m.day)
    payload = today_payload(session, today_local())
    payload["coach"] = result
    return payload


@router.post("/missions/{mission_id}/skip")
def skip(mission_id: int, session: Session = Depends(get_session)) -> dict:
    m = _mission(session, mission_id)
    if m.status != "done":
        m.status = "skipped"
        session.add(m)
        session.commit()
    return today_payload(session, today_local())


def _daylog(session: Session, day: date) -> DayLog:
    return session.get(DayLog, day) or DayLog(day=day)


@router.post("/move/complete")
def move_complete(session: Session = Depends(get_session)) -> dict:
    today = today_local()
    log = _daylog(session, today)
    log.move_done = True
    session.add(log)
    session.commit()
    game.award(session, today, "move", game.XP["move"], f"move:{today}")
    game.check_bonuses(session, today)
    return today_payload(session, today)


class AgencyIn(BaseModel):
    answer: str


@router.post("/agency")
def agency(body: AgencyIn, session: Session = Depends(get_session)) -> dict:
    today = today_local()
    log = _daylog(session, today)
    log.agency_answer = body.answer.strip()
    session.add(log)
    session.commit()
    year, week, _ = today.isocalendar()
    if log.agency_answer:
        game.award(session, today, "agency", game.XP["agency"], f"agency:{year}-{week}")
    return today_payload(session, today)


class SmallerIn(BaseModel):
    minutes: int = 10


@router.post("/missions/{mission_id}/smaller")
def smaller(mission_id: int, body: SmallerIn, session: Session = Depends(get_session)) -> dict:
    m = _mission(session, mission_id)
    return {"task": coach.smaller_mission(coach.get_llm(), m, max(5, min(body.minutes, 60)))}
