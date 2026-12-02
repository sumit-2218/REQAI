from fastapi import APIRouter, Depends

from app.api.deps import auth_limit, get_db, get_settings
from app.schemas.api import ForgotIn, ForgotOut, LoginIn, RefreshIn, RegisterIn, ResetIn, TokenOut
from app.schemas.common import Ok
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["auth"], dependencies=[Depends(auth_limit)])


@router.post("/register", response_model=TokenOut, status_code=201)
async def register(body: RegisterIn, db=Depends(get_db), settings=Depends(get_settings)):
    return await auth_service.register(db, settings, body.name, body.email, body.password)


@router.post("/login", response_model=TokenOut)
async def login(body: LoginIn, db=Depends(get_db), settings=Depends(get_settings)):
    return await auth_service.login(db, settings, body.email, body.password)


@router.post("/refresh", response_model=TokenOut)
async def refresh(body: RefreshIn, db=Depends(get_db), settings=Depends(get_settings)):
    return await auth_service.refresh(db, settings, body.refresh_token)


@router.post("/logout", response_model=Ok)
async def logout(body: RefreshIn, db=Depends(get_db), settings=Depends(get_settings)):
    await auth_service.logout(db, settings, body.refresh_token)
    return Ok()


@router.post("/forgot-password", response_model=ForgotOut)
async def forgot(body: ForgotIn, db=Depends(get_db), settings=Depends(get_settings)):
    token = await auth_service.forgot_password(db, settings, body.email)
    msg = "If an account exists for that email, a reset link has been generated."
    return ForgotOut(message=msg, reset_token=token if settings.dev_expose_reset_token and not settings.is_production else None)


@router.post("/reset-password", response_model=Ok)
async def reset(body: ResetIn, db=Depends(get_db)):
    await auth_service.reset_password(db, body.token, body.new_password)
    return Ok()
