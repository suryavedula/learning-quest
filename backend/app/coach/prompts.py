COACH = (
    "You are the learning coach inside Learning Quest. The learner is an experienced engineer "
    "preparing for hands-on ML / Applied AI Engineer roles in fintech and banking. "
    "Be brief, concrete and kind. Never guilt-trip. Plain words, no jargon without need."
)


def _obj(props: dict) -> dict:
    return {"type": "object", "properties": props, "required": list(props), "additionalProperties": False}


NULLABLE_STR = {"type": ["string", "null"]}

WHY_SCHEMA = _obj({"why": {"type": "string"}})
WHY_USER = (
    "In at most 20 words, say why '{course}' is today's {block} mission for this learner. "
    "Its skills: {skills}. Next lesson: {lesson}."
)

RATE_SCHEMA = _obj({"rating": {"type": "string", "enum": ["clear", "fuzzy"]}, "follow_up": NULLABLE_STR})
RATE_USER = (
    "Concept: {concept}\nLearner's explanation (written from memory):\n{explanation}\n\n"
    "Rate it 'clear' if it correctly says what the concept is, why it matters and where it is used, "
    "in plain words. Otherwise 'fuzzy' and give ONE short follow-up question that targets the gap. "
    "For 'clear', follow_up is null."
)

SMALLER_SCHEMA = _obj({"task": {"type": "string"}})
SMALLER_USER = (
    "The learner only has {minutes} minutes today. Shrink this mission into one concrete task "
    "that fits: '{title}'. One sentence."
)

RECALL_SCHEMA = _obj({"question": {"type": "string"}})
RECALL_USER = (
    "Write one closed-book recall question (one sentence) that checks real understanding of "
    "'{concept}'. The learner's earlier note: {explanation}"
)

VIDEO_SCHEMA = _obj({
    "outline": {"type": "array", "items": {"type": "string"}},
    "followups": {"type": "array", "items": {"type": "string"}},
})
VIDEO_USER = (
    "Plan a 5-8 minute explainer video on '{concept}', answered as if to an interviewer at a bank. "
    "Give 3-5 outline points and 2-3 interviewer follow-up questions. Learner's notes:\n{journal}"
)

REVIEW_SCHEMA = _obj({
    "summary": {"type": "string"},
    "renewals": {"type": "array", "items": _obj({
        "course": {"type": "string"}, "suggestion": {"type": "string", "enum": ["keep", "cancel", "decide"]},
    })},
})
REVIEW_USER = (
    "Weekly review. Missions done: {done}/15. Full days: {full}. Explanations rated clear: {clear}. "
    "Courses renewing within 60 days: {renewals}. Course usage this week: {usage}.\n"
    "Write a 3-sentence summary with one concrete focus for next week, and a keep/cancel/decide "
    "suggestion per renewing course."
)
