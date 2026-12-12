from datetime import datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.exceptions import AuthenticationError
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_token,
    verify_password,
)
from app.models.user import RefreshToken, User
from app.schemas.auth import TokenPair
from app.services import user_service


async def issue_tokens(db: AsyncSession, user_id: UUID) -> TokenPair:
    refresh_token = create_refresh_token(str(user_id))
    db.add(
        RefreshToken(
            user_id=user_id,
            token_hash=hash_token(refresh_token),
            expires_at=datetime.now(timezone.utc) + timedelta(days=settings.refresh_token_expire_days),
        )
    )
    await db.flush()
    return TokenPair(
        access_token=create_access_token(str(user_id)),
        refresh_token=refresh_token,
        expires_in=settings.access_token_expire_minutes * 60,
    )


async def register(db: AsyncSession, email: str, password: str, full_name: str | None) -> TokenPair:
    user = await user_service.create(db, email, password, full_name)
    return await issue_tokens(db, user.id)


async def login(db: AsyncSession, email: str, password: str) -> TokenPair:
    user = await user_service.get_by_email(db, email)
    if not user or not verify_password(password, user.hashed_password):
        raise AuthenticationError("Invalid email or password")
    return await issue_tokens(db, user.id)


async def refresh(db: AsyncSession, refresh_token: str) -> TokenPair:
    """Rotate: the presented token is revoked and a new pair is issued."""
    payload = decode_token(refresh_token, "refresh")
    stored = await db.scalar(
        select(RefreshToken).where(
            RefreshToken.token_hash == hash_token(refresh_token),
            RefreshToken.is_revoked.is_(False),
        )
    )
    if not payload or not stored:
        raise AuthenticationError("Invalid or revoked refresh token")

    stored.is_revoked = True
    return await issue_tokens(db, UUID(payload["sub"]))


async def logout(db: AsyncSession, user: User, refresh_token: str) -> None:
    stored = await db.scalar(
        select(RefreshToken).where(
            RefreshToken.token_hash == hash_token(refresh_token),
            RefreshToken.user_id == user.id,
        )
    )
    if stored:
        stored.is_revoked = True
