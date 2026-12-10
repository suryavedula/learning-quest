from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI

from app.auth import require_user
from app.auth import router as auth_router


@asynccontextmanager
async def lifespan(_app: FastAPI):
    from app.db import init_db

    init_db()
    yield


app = FastAPI(title="Learning Quest", lifespan=lifespan)


@app.get("/api/health")
def health() -> dict:
    return {"ok": True}


app.include_router(auth_router)

from app.routes_today import router as today_router  # noqa: E402

app.include_router(today_router)

from app.routes_recall import router as recall_router  # noqa: E402

app.include_router(recall_router)

from app.routes_courses import router as courses_router  # noqa: E402

app.include_router(courses_router)


@app.get("/api/me")
def me(user: str = Depends(require_user)) -> dict:
    return {"user": user}


import os  # noqa: E402
from pathlib import Path  # noqa: E402

from fastapi import HTTPException  # noqa: E402
from fastapi.responses import FileResponse  # noqa: E402

_static = os.environ.get("STATIC_DIR")
if _static and Path(_static, "index.html").is_file():
    _root = Path(_static).resolve()

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str):
        if path.startswith("api/"):
            raise HTTPException(404)
        target = (_root / path).resolve()
        if path and target.is_file() and _root in target.parents:
            return FileResponse(target)
        return FileResponse(_root / "index.html")
