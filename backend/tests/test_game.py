from datetime import date, timedelta

from app import game
from app.models import DayLog, Mission

MON = date(2026, 12, 7)


def log_day(session, d, move=True, missions=("learn",)):
    session.add(DayLog(day=d, move_done=move))
    for b in missions:
        session.add(Mission(day=d, block=b, title=b, status="done"))
    session.commit()


def test_streak_requires_move_and_one_mission(session):
    log_day(session, MON, move=True, missions=())
    log_day(session, MON + timedelta(1), move=False, missions=("learn",))
    log_day(session, MON + timedelta(2), move=True, missions=("learn",))
    # Mon has no mission, Tue no move: only Wed counts (freeze covers one of Mon/Tue but adds nothing)
    assert game.streak(session, MON + timedelta(2)) == 1


def test_weekend_does_not_break_streak(session):
    fri = date(2026, 12, 11)
    log_day(session, fri)
    log_day(session, fri + timedelta(3))
    assert game.streak(session, fri + timedelta(3)) == 2


def test_today_in_progress_does_not_break_streak(session):
    log_day(session, MON)
    log_day(session, MON + timedelta(1))
    assert game.streak(session, MON + timedelta(2)) == 2


def test_freeze_covers_one_missed_weekday_per_week(session):
    log_day(session, MON)
    log_day(session, MON + timedelta(2))  # Tue missed
    assert game.streak(session, MON + timedelta(2)) == 2
    log_day(session, MON + timedelta(4))  # Thu missed too: freeze covers Thu, Tue now breaks
    assert game.streak(session, MON + timedelta(4)) == 2


def test_full_day_needs_three_missions_and_move(session):
    log_day(session, MON, missions=("learn", "build", "interview"))
    log_day(session, MON + timedelta(1), move=False, missions=("learn", "build", "interview"))
    log_day(session, MON + timedelta(2), missions=("learn", "build"))
    assert game.full_days(session) == 1
    assert game.is_full_day(session, MON)


def test_full_day_bonus_once(session):
    log_day(session, MON, missions=("learn", "build", "interview"))
    assert game.check_bonuses(session, MON) == ["full_day"]
    assert game.check_bonuses(session, MON) == []
    assert game.total_xp(session) == 50


def test_weekly_quest_at_12_of_15_once(session):
    for i in range(4):
        log_day(session, MON + timedelta(i), missions=("learn", "build", "interview"))
    assert game.week_progress(session, MON) == (12, 15)
    game.check_bonuses(session, MON + timedelta(3))
    game.check_bonuses(session, MON + timedelta(3))
    kinds = [e.kind for e in game.events(session)]
    assert kinds.count("weekly_quest") == 1


def test_afternoon_unlocks_after_10_full_days_and_relocks(session):
    full = ("learn", "build", "interview")
    for wk in range(2):
        for i in range(5):
            log_day(session, MON + timedelta(7 * wk + i), missions=full)
    next_mon = MON + timedelta(14)
    assert game.afternoon_unlocked(session, next_mon)
    # week 3: only 2 full days -> week 4 starts locked
    for i in range(2):
        log_day(session, next_mon + timedelta(i), missions=full)
    wk4 = next_mon + timedelta(7)
    assert not game.afternoon_unlocked(session, wk4)
    for i in range(3):
        log_day(session, wk4 + timedelta(i), missions=full)
    assert game.afternoon_unlocked(session, wk4 + timedelta(2))


def test_afternoon_locked_below_10(session):
    for i in range(5):
        log_day(session, MON + timedelta(i), missions=("learn", "build", "interview"))
    assert not game.afternoon_unlocked(session, MON + timedelta(7))


def test_level_names_and_cap():
    assert game.level(0) == ("Learner", 0, 1000)
    assert game.level(1500) == ("Practitioner", 500, 1000)
    assert game.level(4500)[0] == "Interview-ready"
    assert game.level(9000)[0] == "Interview-ready"


def test_award_is_idempotent(session):
    assert game.award(session, MON, "mission", 50, "mission:1")
    assert not game.award(session, MON, "mission", 50, "mission:1")
    assert game.total_xp(session) == 50
