from collections.abc import Iterator

from sqlmodel import Session, SQLModel, create_engine

from app.config import get_settings

_engine = None


def normalize_url(url: str) -> str:
    """Hosted Postgres URLs (Neon, Render) use postgres:// or postgresql://; we use psycopg 3."""
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            return "postgresql+psycopg://" + url[len(prefix):]
    return url


def get_engine():
    global _engine
    if _engine is None:
        url = normalize_url(get_settings().database_url)
        args = {"check_same_thread": False} if url.startswith("sqlite") else {}
        _engine = create_engine(url, connect_args=args, pool_pre_ping=True)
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
