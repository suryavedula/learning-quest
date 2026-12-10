from collections.abc import Iterator

from sqlmodel import Session, SQLModel, create_engine

from app.config import get_settings

_engine = None


def get_engine():
    global _engine
    if _engine is None:
        url = get_settings().database_url
        args = {"check_same_thread": False} if url.startswith("sqlite") else {}
        _engine = create_engine(url, connect_args=args)
    return _engine


def init_db() -> None:
    from app import models  # noqa: F401  register tables
    from app.seed import seed

    SQLModel.metadata.create_all(get_engine())
    with Session(get_engine()) as s:
        seed(s)


def get_session() -> Iterator[Session]:
    with Session(get_engine()) as s:
        yield s
