from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.schemas.common import APIResponse
from app.schemas.user import (
    AccountExport,
    ChangePasswordRequest,
    DeleteAccountRequest,
    DeleteAccountResult,
    UserRead,
    UserUpdate,
)
from app.services import account_service, user_service

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/me", response_model=APIResponse[UserRead])
async def get_profile(user: User = Depends(get_current_user)):
    return APIResponse(data=user)


@router.put("/me", response_model=APIResponse[UserRead])
async def update_profile(
    body: UserUpdate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return APIResponse(data=await user_service.update_profile(db, user, body.full_name))


@router.put("/me/password", response_model=APIResponse)
async def change_password(
    body: ChangePasswordRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await user_service.change_password(db, user, body.current_password, body.new_password)
    return APIResponse(message="Password changed")


@router.get("/me/export", response_model=APIResponse[AccountExport])
async def export_account(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    return APIResponse(data=await account_service.export_account(db, user))


@router.delete("/me", response_model=APIResponse[DeleteAccountResult])
async def delete_account(
    body: DeleteAccountRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    removed = await account_service.delete_account(db, user, body)
    return APIResponse(data=DeleteAccountResult(removed=removed), message="Account deleted")
