import hmac
import time

import bcrypt
from fastapi import APIRouter, Cookie, HTTPException, Request, Response
from itsdangerous import BadSignature, SignatureExpired, TimestampSigner
from pydantic import BaseModel

from app.config import get_settings

COOKIE = "lq_session"
MAX_AGE = 30 * 24 * 3600
WINDOW = 15 * 60
MAX_FAILS = 5  # per client IP per 15 minutes
GLOBAL_WINDOW = 3600
GLOBAL_MAX_FAILS = 50  # all clients per hour: bounds distributed guessing
USER = "surya"

router = APIRouter()
_fails: dict[str, list[float]] = {}
_global_fails: list[float] = []


def reset_rate_limit() -> None:
    _fails.clear()
    _global_fails.clear()


def _signer() -> TimestampSigner:
    return TimestampSigner(get_settings().session_secret)


def password_ok(password: str) -> bool:
    s = get_settings()
    raw = password.encode()
    if s.app_password_hash:
        if len(raw) > 72:  # bcrypt limit
            return False
        return bcrypt.checkpw(raw, s.app_password_hash.encode())
    if s.app_password:
        return hmac.compare_digest(raw, s.app_password.encode())
    return False


def require_user(lq_session: str | None = Cookie(default=None)) -> str:
    if not lq_session:
        raise HTTPException(401, "Not logged in")
    try:
        return _signer().unsign(lq_session, max_age=MAX_AGE).decode()
    except (BadSignature, SignatureExpired):
        raise HTTPException(401, "Not logged in")


class LoginIn(BaseModel):
    password: str


@router.post("/api/login")
def login(body: LoginIn, request: Request, response: Response) -> dict:
    now = time.time()
    ip = request.client.host if request.client else "unknown"
    mine = _fails.setdefault(ip, [])
    mine[:] = [t for t in mine if now - t < WINDOW]
    _global_fails[:] = [t for t in _global_fails if now - t < GLOBAL_WINDOW]
    if len(mine) >= MAX_FAILS or len(_global_fails) >= GLOBAL_MAX_FAILS:
        raise HTTPException(429, "Too many attempts, try again later")
    ok = password_ok(body.password)
    if not ok:
        mine.append(now)
        _global_fails.append(now)
        raise HTTPException(401, "Wrong password")
    host = request.url.hostname or ""
    response.set_cookie(
        COOKIE, _signer().sign(USER).decode(), max_age=MAX_AGE, httponly=True,
        samesite="lax", secure=host not in ("localhost", "127.0.0.1", "testserver"),
    )
    return {"ok": True}


@router.post("/api/logout")
def logout(response: Response) -> dict:
    response.delete_cookie(COOKIE)
    return {"ok": True}
