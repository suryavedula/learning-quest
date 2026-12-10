from datetime import date, timedelta

from sqlmodel import Session, func, select

from app import game
from app.coach import prompts as P
from app.coach import service as coach
from app.models import Course, Mission

RENEWAL_WINDOW = 60


def weekly_review(session: Session, today: date) -> dict:
    start = today - timedelta(days=today.weekday())
    done, target = game.week_progress(session, today)
    full = game.full_days(session, start=start, end=today)
    clear = session.exec(select(func.count()).select_from(Mission).where(
        Mission.day >= start, Mission.day <= today, Mission.rating == "clear")).one()
    renewing = [c for c in session.exec(select(Course).order_by(Course.expires_on)).all()
                if c.expires_on and 0 <= (c.expires_on - today).days <= RENEWAL_WINDOW]
    usage: dict[str, int] = {}
    for m in session.exec(select(Mission).where(Mission.day >= start, Mission.status == "done")).all():
        if m.course_id:
            name = session.get(Course, m.course_id).name
            usage[name] = usage.get(name, 0) + 1

    fallback_summary = f"This week: {done}/{target} missions, {full} full days, {clear} clear explanations."
    out = coach._call(coach.get_llm(), P.REVIEW_USER.format(
        done=done, full=full, clear=clear,
        renewals=", ".join(f"{c.name} ({c.expires_on})" for c in renewing) or "none",
        usage=usage or "none"), P.REVIEW_SCHEMA)
    suggestions = {}
    if out:
        for r in out.get("renewals", []) or []:
            if isinstance(r, dict) and r.get("suggestion") in ("keep", "cancel", "decide"):
                suggestions[r.get("course")] = r["suggestion"]
    summary = coach._str(out, "summary") or fallback_summary
    return {
        "summary": summary,
        "renewals": [{"course": c.name, "expires_on": c.expires_on.isoformat(),
                      "suggestion": suggestions.get(c.name, "decide")} for c in renewing],
    }
