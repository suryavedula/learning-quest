"""Coach functions. Each one returns a safe fallback if the model fails."""
from app.coach import prompts as P
from app.coach.llm import LLM, make_llm
from app.models import Course, Mission

WHY_FALLBACK = "Picked for the most value per minute toward your target role."
SMALLER_FALLBACK = "Do the first 10 minutes of this lesson."
RATE_FALLBACK = {"rating": None, "follow_up": None}
MAX_WHY_WORDS = 20


def get_llm() -> LLM:
    return make_llm()


def _call(llm: LLM, user: str, schema: dict) -> dict | None:
    try:
        out = llm.json(P.COACH, user, schema)
    except Exception:
        return None
    return out if isinstance(out, dict) else None


def _str(out: dict | None, key: str) -> str | None:
    val = out.get(key) if out else None
    return val.strip() if isinstance(val, str) and val.strip() else None


def why_line(llm: LLM, course: Course, block: str) -> str:
    out = _call(llm, P.WHY_USER.format(course=course.name, block=block,
                                       skills=", ".join(course.skills or []) or "general",
                                       lesson=course.next_lesson or "next unfinished lesson"), P.WHY_SCHEMA)
    why = _str(out, "why")
    return " ".join(why.split()[:MAX_WHY_WORDS]) if why else WHY_FALLBACK


def rate_explanation(llm: LLM, concept: str, explanation: str) -> dict:
    out = _call(llm, P.RATE_USER.format(concept=concept, explanation=explanation), P.RATE_SCHEMA)
    if not out or out.get("rating") not in ("clear", "fuzzy"):
        return dict(RATE_FALLBACK)
    follow = _str(out, "follow_up") if out["rating"] == "fuzzy" else None
    return {"rating": out["rating"], "follow_up": follow}


def smaller_mission(llm: LLM, mission: Mission, minutes: int) -> str:
    out = _call(llm, P.SMALLER_USER.format(minutes=minutes, title=mission.title), P.SMALLER_SCHEMA)
    return _str(out, "task") or SMALLER_FALLBACK
