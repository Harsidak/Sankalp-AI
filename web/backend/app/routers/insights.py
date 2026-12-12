from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.schemas.common import APIResponse
from app.schemas.insights import InsightsSummary
from app.services import insights_service

router = APIRouter(prefix="/insights", tags=["Insights"])


@router.get("/summary", response_model=APIResponse[InsightsSummary])
async def get_summary(
    days: int = Query(30, ge=7, le=365),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return APIResponse(data=await insights_service.build_summary(db, user.id, days))
