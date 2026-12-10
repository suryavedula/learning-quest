from contextlib import asynccontextmanager

from fastapi import FastAPI


@asynccontextmanager
async def lifespan(_app: FastAPI):
    from app.db import init_db

    init_db()
    yield


app = FastAPI(title="Learning Quest", lifespan=lifespan)


@app.get("/api/health")
def health() -> dict:
    return {"ok": True}
