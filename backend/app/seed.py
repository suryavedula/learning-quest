from datetime import date

from sqlmodel import Session, select

from app.models import Course

COURSES = [
    dict(name="HelloInterview", platform="HelloInterview", url="https://www.hellointerview.com",
         access="lifetime", verdict="focus", blocks=["interview"], skills=["ml_system_design"],
         value=5, effort_minutes=45, next_lesson="ML System Design track: start"),
    dict(name="Beyond Evals: Improvement Flywheels", platform="Maven",
         url="https://maven.com/aishwarya-kiriti/evals-problem-first", access="unknown",
         verdict="focus", blocks=["learn", "build"], skills=["evals"], value=5, effort_minutes=60,
         next_lesson="Week 1: Foundations of AI Evaluation"),
    dict(name="Exec PG in Generative AI & Agentic AI", platform="upGrad (IIT KGP)",
         url="https://lxp.upgrad.com", access="unknown", verdict="focus", blocks=["learn"],
         skills=["model_internals"], value=4, effort_minutes=60, notes="Required work only"),
    dict(name="Mu library", platform="Mu (Vizuara)", url="https://mu.vizuara.ai/", access="lifetime",
         verdict="focus", blocks=["learn"], skills=["model_internals"], value=4, effort_minutes=30,
         notes="Pick model internals and LoRA lessons"),
    dict(name="Agentic AI Security", platform="Practical DevSecOps",
         url="https://www.practical-devsecops.com/certified-agentic-ai-security-expert/",
         access="time_limited", verdict="sprint", blocks=["build"], skills=["ai_security"], value=4,
         effort_minutes=60, notes="60-day lab window unknown: do not open labs until planned"),
    dict(name="InterviewReady", platform="InterviewReady", url="https://interviewready.io/",
         access="lifetime", verdict="dip", blocks=["interview"], skills=["ml_system_design"],
         value=3, effort_minutes=45),
    dict(name="Building Agentic AI Applications (Problem-First)", platform="Maven",
         url="https://maven.com/aishwarya-kiriti/genai-system-design", access="unknown", verdict="dip",
         blocks=["learn"], skills=[], value=2, effort_minutes=60, notes="Mostly overlaps day-job skills"),
    dict(name="ByteByteGo videos", platform="ByteByteGo", access="unknown", verdict="dip",
         blocks=["interview"], skills=["ml_system_design"], value=2, effort_minutes=20,
         notes="3 videos on Mac: Documents/Learning/Courses & Study"),
    dict(name="KodeKloud AI plan", platform="KodeKloud", url="https://kodekloud.com/learn/ai-courses",
         access="yearly", expires_on=date(2027, 5, 31), price="INR 9,999/yr", verdict="dip",
         blocks=["build"], skills=["mlops"], value=3, effort_minutes=60,
         next_lesson="Fundamentals of MLOps (5.2 h)"),
    dict(name="Orai", platform="Orai", url="https://orai.com/", access="lifetime", verdict="dip",
         blocks=[], skills=["communication"], value=2, effort_minutes=10, notes="Friday speaking practice"),
    dict(name="AIEngg cohort", platform="AIEngg", url="https://aiengg.dev/", access="unknown",
         verdict="park", blocks=["learn"], skills=[], value=3, effort_minutes=90,
         notes="Pause / next-cohort decision pending"),
    dict(name="Escbash", platform="Escbash", url="https://www.escbash.com/", access="yearly",
         verdict="cancel", blocks=["build"], skills=["mlops"], value=2, effort_minutes=60,
         notes="Renewal date unknown"),
    dict(name="Builder Methods Pro", platform="BuilderPro", url="https://buildermethods.com/sessions",
         access="yearly", verdict="cancel", blocks=[], skills=[], value=1, effort_minutes=60,
         notes="Renewal date unknown"),
    dict(name="CTO Academy notes", platform="CTO Academy", access="unknown", verdict="archive",
         blocks=[], skills=[], value=1, effort_minutes=30,
         notes="Notes on Mac: Development/mission-blastoff/cto_academy"),
    dict(name="MLOps & Gen AI Professional", platform="Manifold AI Learning", access="unknown",
         verdict="park", blocks=["build"], skills=["mlops"], value=2, effort_minutes=60,
         notes="Silver membership; details unknown"),
]


def seed(session: Session) -> None:
    existing = set(session.exec(select(Course.name)).all())
    for c in COURSES:
        if c["name"] not in existing:
            session.add(Course(**c))
    session.commit()
