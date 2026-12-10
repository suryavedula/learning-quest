"""Spaced active recall: 1, 3, 7, 21 days."""
from datetime import date, timedelta

from sqlmodel import Session, select

from app.models import Mission, RecallItem

INTERVALS = [1, 3, 7, 21]
MAX_DUE = 5


def on_mission_done(session: Session, m: Mission) -> None:
    if m.block == "video" or not m.explanation:
        return
    if session.exec(select(RecallItem).where(RecallItem.mission_id == m.id)).first():
        return
    session.add(RecallItem(mission_id=m.id, concept=m.title, due_on=m.day + timedelta(days=INTERVALS[0])))
    session.commit()


def due_items(session: Session, today: date) -> list[RecallItem]:
    q = (select(RecallItem).where(RecallItem.due_on <= today, RecallItem.retired == False)  # noqa: E712
         .order_by(RecallItem.due_on, RecallItem.id).limit(MAX_DUE))
    return list(session.exec(q).all())


def apply_answer(session: Session, item: RecallItem, rating: str | None, today: date) -> None:
    if rating == "clear":
        if item.interval_idx >= len(INTERVALS) - 1:
            item.retired = True
        else:
            item.interval_idx += 1
            item.due_on = today + timedelta(days=INTERVALS[item.interval_idx])
    elif rating == "fuzzy":
        item.interval_idx = 0
        item.due_on = today + timedelta(days=INTERVALS[0])
    else:  # coach unavailable: keep progress, just ask again tomorrow
        item.due_on = today + timedelta(days=1)
    item.question = None  # ask a fresh question next time
    session.add(item)
    session.commit()
    session.refresh(item)
