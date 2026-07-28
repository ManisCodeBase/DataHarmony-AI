"""Pipeline Stages router for Salesforce API."""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from database import get_db
from models import PipelineStage
from schemas import PipelineStageResponse

router = APIRouter(prefix="/stages", tags=["Pipeline Stages"])


@router.get("", response_model=list[PipelineStageResponse])
async def list_stages(
    db: AsyncSession = Depends(get_db),
) -> list[PipelineStageResponse]:
    """List all pipeline stages."""
    result = await db.execute(
        select(PipelineStage).order_by(PipelineStage.sort_order)
    )
    stages = result.scalars().all()
    
    return [PipelineStageResponse.model_validate(s) for s in stages]
