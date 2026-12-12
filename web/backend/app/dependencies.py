from uuid import UUID

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.exceptions import AuthenticationError
from app.core.security import decode_token
from app.models.user import User
from app.services import user_service

bearer = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: AsyncSession = Depends(get_db),
) -> User:
    payload = decode_token(credentials.credentials, "access") if credentials else None
    if not payload:
        raise AuthenticationError("Invalid or missing access token")
    user = await user_service.get_by_id(db, UUID(payload["sub"]))
    if not user:
        raise AuthenticationError("User not found")
    return user
