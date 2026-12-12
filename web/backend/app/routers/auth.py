from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.rate_limit import limit_auth_attempts
from app.dependencies import get_current_user
from app.models.user import User
from app.schemas.auth import LoginRequest, RefreshRequest, RegisterRequest, TokenPair
from app.schemas.common import APIResponse
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=APIResponse[TokenPair],
    status_code=201,
    dependencies=[Depends(limit_auth_attempts)],
)
async def register(body: RegisterRequest, db: AsyncSession = Depends(get_db)):
    tokens = await auth_service.register(db, body.email, body.password, body.full_name)
    return APIResponse(data=tokens, message="Account created")


@router.post("/login", response_model=APIResponse[TokenPair], dependencies=[Depends(limit_auth_attempts)])
async def login(body: LoginRequest, db: AsyncSession = Depends(get_db)):
    return APIResponse(data=await auth_service.login(db, body.email, body.password))


@router.post("/refresh", response_model=APIResponse[TokenPair])
async def refresh(body: RefreshRequest, db: AsyncSession = Depends(get_db)):
    return APIResponse(data=await auth_service.refresh(db, body.refresh_token))


@router.post("/logout", response_model=APIResponse)
async def logout(
    body: RefreshRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await auth_service.logout(db, user, body.refresh_token)
    return APIResponse(message="Logged out")
