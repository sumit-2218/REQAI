from fastapi import APIRouter, Depends

from app.api.deps import current_user, get_db
from app.repositories import Users
from app.schemas.api import PasswordChangeIn, ProfileUpdateIn, UserOut
from app.schemas.common import Ok
from app.services import auth_service

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me", response_model=UserOut)
async def me(user: dict = Depends(current_user)):
    return user


@router.patch("/me", response_model=UserOut)
async def update_me(body: ProfileUpdateIn, user: dict = Depends(current_user), db=Depends(get_db)):
    fields = {k: v for k, v in body.model_dump().items() if v is not None}
    return await Users(db).update(user["id"], fields) if fields else user


@router.post("/me/password", response_model=Ok)
async def change_password(body: PasswordChangeIn, user: dict = Depends(current_user), db=Depends(get_db)):
    await auth_service.change_password(db, user, body.current_password, body.new_password)
    return Ok()
