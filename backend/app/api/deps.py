import time
from collections import defaultdict, deque

from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.config import Settings
from app.core.security import TokenError, decode_token
from app.repositories import Users
from app.services import project_service

bearer = HTTPBearer(auto_error=False)


def get_settings(request: Request) -> Settings:
    return request.app.state.settings


def get_db(request: Request):
    return request.app.state.db


def get_orch(request: Request):
    return request.app.state.orchestrator


async def current_user(request: Request, creds: HTTPAuthorizationCredentials | None = Depends(bearer), db=Depends(get_db)) -> dict:
    if creds is None:
        raise HTTPException(401, "Not authenticated", headers={"WWW-Authenticate": "Bearer"})
    try:
        payload = decode_token(request.app.state.settings, creds.credentials, "access")
    except TokenError:
        raise HTTPException(401, "Invalid or expired token", headers={"WWW-Authenticate": "Bearer"})
    user = await Users(db).get(payload["sub"])
    if not user or not user.get("is_active", True):
        raise HTTPException(401, "Account unavailable")
    return user


async def admin_user(user: dict = Depends(current_user)) -> dict:
    if user["role"] != "admin":
        raise HTTPException(403, "Administrator access required")
    return user


async def owned_project(project_id: str, user: dict = Depends(current_user), db=Depends(get_db)) -> dict:
    """Every project-scoped route depends on this: it is the single place project isolation is enforced."""
    return await project_service.get_owned(db, project_id, user["id"])


class RateLimiter:
    def __init__(self, limit: int, window: int):
        self.limit, self.window = limit, window
        self.hits: dict[str, deque] = defaultdict(deque)

    async def __call__(self, request: Request) -> None:
        if not getattr(request.app.state, "rate_limit_enabled", True):
            return
        key = f"{request.client.host if request.client else 'x'}:{request.url.path}"
        now = time.monotonic()
        q = self.hits[key]
        while q and now - q[0] > self.window:
            q.popleft()
        if len(q) >= self.limit:
            raise HTTPException(429, "Too many attempts. Please wait a minute and try again.")
        q.append(now)


auth_limit = RateLimiter(20, 60)
