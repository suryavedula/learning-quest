"""XP, levels, streaks, quests and the afternoon unlock. Pure rules over the DB."""
from datetime import date, timedelta

from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, func, select

from app.models import DayLog, Mission, XpEvent

LEVELS = ["Learner", "Practitioner", "Builder", "Engineer", "Interview-ready"]
LEVEL_SIZE = 1000
CORE_BLOCKS = ("learn", "build", "interview", "video")
WEEK_TARGET = 15
QUEST_AT = 12
UNLOCK_FULL_DAYS = 10
KEEP_UNLOCKED = 3

XP = {
    "mission": 50, "explanation": 25, "clear": 25, "full_day": 50, "move": 30,
    "video": 50, "agency": 25, "course": 200, "weekly_quest": 150,
}


def award(session: Session, day: date, kind: str, amount: int, ref: str) -> bool:
    if session.exec(select(XpEvent).where(XpEvent.kind == kind, XpEvent.ref == ref)).first():
        return False
    session.add(XpEvent(day=day, kind=kind, amount=amount, ref=ref))
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        return False
    return True


def events(session: Session) -> list[XpEvent]:
    return list(session.exec(select(XpEvent)).all())


def total_xp(session: Session) -> int:
    return session.exec(select(func.coalesce(func.sum(XpEvent.amount), 0))).one()


def level(xp: int) -> tuple[str, int, int]:
    idx = min(xp // LEVEL_SIZE, len(LEVELS) - 1)
    return LEVELS[idx], xp - idx * LEVEL_SIZE, LEVEL_SIZE


def _done_core(session: Session, day: date) -> int:
    q = select(func.count()).select_from(Mission).where(
        Mission.day == day, Mission.status == "done", Mission.block.in_(CORE_BLOCKS))
    return session.exec(q).one()


def _move(session: Session, day: date) -> bool:
    log = session.get(DayLog, day)
    return bool(log and log.move_done)


def day_counts(session: Session, day: date) -> bool:
    return _move(session, day) and _done_core(session, day) >= 1


def is_full_day(session: Session, day: date) -> bool:
    return _move(session, day) and _done_core(session, day) >= 3


def _active_days(session: Session) -> list[date]:
    days = set(session.exec(select(DayLog.day)).all())
    days |= set(session.exec(select(Mission.day).where(Mission.status == "done")).all())
    return sorted(days)


def full_days(session: Session, start: date | None = None, end: date | None = None) -> int:
    return sum(
        1 for d in _active_days(session)
        if (start is None or d >= start) and (end is None or d <= end) and is_full_day(session, d)
    )


def _week_start(day: date) -> date:
    return day - timedelta(days=day.weekday())


def streak(session: Session, today: date) -> int:
    active = _active_days(session)
    if not active:
        return 0
    first = active[0]
    count = 0
    frozen_weeks: set[date] = set()
    d = today
    if d.weekday() < 5 and not day_counts(session, d):
        d -= timedelta(days=1)  # today still in progress
    while d >= first:
        if d.weekday() >= 5:
            d -= timedelta(days=1)
            continue
        if day_counts(session, d):
            count += 1
        elif _week_start(d) not in frozen_weeks:
            frozen_weeks.add(_week_start(d))
        else:
            break
        d -= timedelta(days=1)
    return count


def week_progress(session: Session, today: date) -> tuple[int, int]:
    start = _week_start(today)
    q = select(func.count()).select_from(Mission).where(
        Mission.day >= start, Mission.day < start + timedelta(days=7),
        Mission.status == "done", Mission.block.in_(CORE_BLOCKS))
    return session.exec(q).one(), WEEK_TARGET


def afternoon_unlocked(session: Session, today: date) -> bool:
    if full_days(session, end=today) < UNLOCK_FULL_DAYS:
        return False
    this_week = _week_start(today)
    last_week = this_week - timedelta(days=7)
    if full_days(session, start=this_week, end=today) >= KEEP_UNLOCKED:
        return True
    return full_days(session, start=last_week, end=this_week - timedelta(days=1)) >= KEEP_UNLOCKED


def check_bonuses(session: Session, day: date) -> list[str]:
    got = []
    if is_full_day(session, day) and award(session, day, "full_day", XP["full_day"], f"full:{day}"):
        got.append("full_day")
    done, _ = week_progress(session, day)
    year, week, _ = day.isocalendar()
    if done >= QUEST_AT and award(session, day, "weekly_quest", XP["weekly_quest"], f"quest:{year}-{week}"):
        got.append("weekly_quest")
    return got
