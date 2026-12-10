import json

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel import Session, select

from app import game, recall
from app.auth import require_user
from app.clock import today_local
from app.coach import service as coach
from app.db import get_session
from app.models import Mission, RecallItem

router = APIRouter(prefix="/api", dependencies=[Depends(require_user)])
VIDEO_STEPS = ("scripted", "recorded", "published")


@router.get("/recall")
def get_recall(session: Session = Depends(get_session)) -> list[dict]:
    items = recall.due_items(session, today_local())
    llm = coach.get_llm() if any(i.question is None for i in items) else None
    out = []
    for it in items:
        if it.question is None:
            m = session.get(Mission, it.mission_id)
            it.question = coach.recall_question(llm, it.concept, m.explanation if m else None)
            session.add(it)
            session.commit()
        out.append({"id": it.id, "concept": it.concept, "question": it.question})
    return out


class AnswerIn(BaseModel):
    answer: str


@router.post("/recall/{item_id}")
def answer(item_id: int, body: AnswerIn, session: Session = Depends(get_session)) -> dict:
    it = session.get(RecallItem, item_id)
    if not it or it.retired:
        raise HTTPException(404, "Recall item not found")
    result = coach.rate_explanation(coach.get_llm(), it.concept, body.answer)
    recall.apply_answer(session, it, result["rating"], today_local())
    return {**result, "next_due": None if it.retired else it.due_on.isoformat(), "retired": it.retired}


def video_state(m: Mission) -> dict:
    try:
        state = json.loads(m.explanation or "{}")
    except ValueError:
        state = {}
    return {k: bool(state.get(k)) for k in VIDEO_STEPS}


class VideoIn(BaseModel):
    step: str


def _video_mission(session: Session, mission_id: int) -> Mission:
    m = session.get(Mission, mission_id)
    if not m or m.block != "video":
        raise HTTPException(404, "Video mission not found")
    return m


@router.post("/missions/{mission_id}/video")
def video_step(mission_id: int, body: VideoIn, session: Session = Depends(get_session)) -> dict:
    from app.routes_today import today_payload

    if body.step not in VIDEO_STEPS:
        raise HTTPException(422, f"step must be one of {VIDEO_STEPS}")
    m = _video_mission(session, mission_id)
    state = video_state(m)
    state[body.step] = True
    m.explanation = json.dumps(state)
    if state["recorded"]:
        m.status = "done"
    session.add(m)
    session.commit()
    if state["recorded"]:
        game.award(session, m.day, "mission", game.XP["mission"], f"mission:{m.id}")
        game.award(session, m.day, "video", game.XP["video"], f"video:{m.id}")
        game.check_bonuses(session, m.day)
    return today_payload(session, today_local())


@router.get("/missions/{mission_id}/video-outline")
def outline(mission_id: int, session: Session = Depends(get_session)) -> dict:
    m = _video_mission(session, mission_id)
    notes = session.exec(select(Mission.explanation).where(
        Mission.status == "done", Mission.block != "video", Mission.explanation.is_not(None))
        .order_by(Mission.day.desc()).limit(5)).all()
    return coach.video_outline(coach.get_llm(), m.title, "\n".join(notes))
