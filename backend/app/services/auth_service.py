import logging
from datetime import timedelta

from fastapi import HTTPException
from pymongo.errors import DuplicateKeyError

from app.core import security
from app.core.config import Settings
from app.repositories import PasswordResets, PlatformSettings, RefreshTokens, Users, utcnow

log = logging.getLogger(__name__)
INVALID = "Invalid email or password"


async def issue_tokens(db, settings: Settings, user: dict) -> dict:
    access, _, _ = security.create_token(settings, user["id"], "access", timedelta(minutes=settings.access_token_minutes), role=user["role"])
    refresh, jti, exp = security.create_token(settings, user["id"], "refresh", timedelta(days=settings.refresh_token_days))
    await RefreshTokens(db).insert({"jti": jti, "user_id": user["id"], "expires_at": exp})
    return {"user": user, "access_token": access, "refresh_token": refresh, "token_type": "bearer"}


async def register(db, settings: Settings, name: str, email: str, password: str) -> dict:
    if not (await PlatformSettings(db).get_all()).get("registration_enabled", True):
        raise HTTPException(403, "Registration is currently disabled by the administrator")
    users = Users(db)
    email = email.lower()
    if await users.by_email(email):
        raise HTTPException(409, "An account with this email already exists")
    try:
        user = await users.insert({"name": name.strip(), "email": email, "password_hash": security.hash_password(password), "role": "user",
                                   "is_active": True, "organization": "", "bio": "", "last_login_at": None})
    except DuplicateKeyError:
        raise HTTPException(409, "An account with this email already exists")
    return await issue_tokens(db, settings, user)


async def login(db, settings: Settings, email: str, password: str) -> dict:
    users = Users(db)
    user = await users.by_email(email)
    if not user or not security.verify_password(password, user["password_hash"]):
        raise HTTPException(401, INVALID)
    if not user.get("is_active", True):
        raise HTTPException(403, "This account has been deactivated")
    user = await users.update(user["id"], {"last_login_at": utcnow()}) or user
    return await issue_tokens(db, settings, user)


async def refresh(db, settings: Settings, token: str) -> dict:
    try:
        payload = security.decode_token(settings, token, "refresh")
    except security.TokenError:
        raise HTTPException(401, "Invalid or expired session")
    tokens = RefreshTokens(db)
    stored = await tokens.one({"jti": payload["jti"]})
    if not stored:
        raise HTTPException(401, "Session has been revoked")
    await tokens.delete(stored["id"])  # rotation: a refresh token works once
    user = await Users(db).get(payload["sub"])
    if not user or not user.get("is_active", True):
        raise HTTPException(401, "Account unavailable")
    return await issue_tokens(db, settings, user)


async def logout(db, settings: Settings, token: str) -> None:
    try:
        payload = security.decode_token(settings, token, "refresh")
    except security.TokenError:
        return
    stored = await RefreshTokens(db).one({"jti": payload["jti"]})
    if stored:
        await RefreshTokens(db).delete(stored["id"])


async def forgot_password(db, settings: Settings, email: str) -> str | None:
    user = await Users(db).by_email(email)
    if not user:
        return None
    token = security.random_token()
    await PasswordResets(db).insert({"user_id": user["id"], "token_hash": security.sha256(token), "expires_at": utcnow() + timedelta(minutes=settings.reset_token_minutes)})
    log.info("Password reset requested for %s (no email server configured; token is only exposed when DEV_EXPOSE_RESET_TOKEN=true)", user["email"])
    return token


async def reset_password(db, token: str, new_password: str) -> None:
    resets = PasswordResets(db)
    rec = await resets.one({"token_hash": security.sha256(token)})
    if not rec or rec["expires_at"] < utcnow():
        raise HTTPException(400, "Reset link is invalid or has expired")
    await Users(db).update(rec["user_id"], {"password_hash": security.hash_password(new_password)})
    await resets.delete(rec["id"])
    await RefreshTokens(db).delete_many({"user_id": rec["user_id"]})


async def change_password(db, user: dict, current: str, new: str) -> None:
    if not security.verify_password(current, user["password_hash"]):
        raise HTTPException(400, "Current password is incorrect")
    await Users(db).update(user["id"], {"password_hash": security.hash_password(new)})
    await RefreshTokens(db).delete_many({"user_id": user["id"]})


async def seed_admin(db, settings: Settings) -> None:
    if not (settings.admin_email and settings.admin_password):
        return
    users = Users(db)
    existing = await users.by_email(settings.admin_email)
    if existing:
        if existing["role"] != "admin":
            await users.update(existing["id"], {"role": "admin"})
        return
    await users.insert({"name": "Administrator", "email": settings.admin_email.lower(), "password_hash": security.hash_password(settings.admin_password),
                        "role": "admin", "is_active": True, "organization": "", "bio": "", "last_login_at": None})
    log.info("Administrator account created for %s", settings.admin_email)
