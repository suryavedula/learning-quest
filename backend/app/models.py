from datetime import date
from typing import Optional

from sqlalchemy import JSON, Column, UniqueConstraint
from sqlmodel import Field, SQLModel

VERDICTS = ("focus", "sprint", "dip", "park", "cancel", "archive")
ACCESS = ("lifetime", "yearly", "time_limited", "unknown")
BLOCKS = ("learn", "build", "interview", "video", "afternoon")


class Course(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(unique=True)
    platform: str
    url: Optional[str] = None
    access: str = "unknown"
    expires_on: Optional[date] = None
    price: Optional[str] = None
    verdict: str = "park"
    blocks: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    skills: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    value: int = 3
    effort_minutes: int = 60
    progress_pct: int = 0
    next_lesson: Optional[str] = None
    notes: Optional[str] = None


class Mission(SQLModel, table=True):
    __table_args__ = (UniqueConstraint("day", "block"),)
    id: Optional[int] = Field(default=None, primary_key=True)
    day: date = Field(index=True)
    block: str
    course_id: Optional[int] = Field(default=None, foreign_key="course.id")
    title: str
    why: str = ""
    status: str = "planned"
    explanation: Optional[str] = None
    rating: Optional[str] = None


class DayLog(SQLModel, table=True):
    day: date = Field(primary_key=True)
    move_done: bool = False
    agency_answer: Optional[str] = None


class XpEvent(SQLModel, table=True):
    __table_args__ = (UniqueConstraint("kind", "ref"),)
    id: Optional[int] = Field(default=None, primary_key=True)
    day: date
    kind: str
    amount: int
    ref: str


class RecallItem(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    mission_id: int = Field(foreign_key="mission.id")
    concept: str
    due_on: date = Field(index=True)
    interval_idx: int = 0
    retired: bool = False
    question: Optional[str] = None
