"""Opportunity CRUD router for Salesforce API."""

import uuid
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from database import get_db
from models import Opportunity, Account, PipelineStage
from schemas import OpportunityCreate, OpportunityUpdate, OpportunityResponse, PaginatedResponse

router = APIRouter(prefix="/opportunities", tags=["Opportunities"])


def generate_opportunity_id() -> str:
    """Generate a Salesforce-style opportunity ID."""
    return f"OPP-{uuid.uuid4().hex[:8].upper()}"


@router.get("", response_model=PaginatedResponse)
async def list_opportunities(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    account_id: Optional[str] = None,
    stage_id: Optional[int] = None,
    search: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
) -> PaginatedResponse:
    """List all opportunities with pagination and filtering."""
    query = select(Opportunity)
    count_query = select(func.count(Opportunity.id))
    
    if account_id:
        query = query.where(Opportunity.account_id == account_id)
        count_query = count_query.where(Opportunity.account_id == account_id)
    
    if stage_id:
        query = query.where(Opportunity.stage_id == stage_id)
        count_query = count_query.where(Opportunity.stage_id == stage_id)
    
    if search:
        search_filter = Opportunity.name.ilike(f"%{search}%")
        query = query.where(search_filter)
        count_query = count_query.where(search_filter)
    
    total = await db.scalar(count_query)
    
    query = query.offset((page - 1) * size).limit(size).order_by(Opportunity.created_at.desc())
    result = await db.execute(query)
    opportunities = result.scalars().all()
    
    return PaginatedResponse(
        items=[OpportunityResponse.model_validate(o) for o in opportunities],
        total=total or 0,
        page=page,
        size=size,
        pages=(total or 0 + size - 1) // size,
    )


@router.get("/{opportunity_id}", response_model=OpportunityResponse)
async def get_opportunity(
    opportunity_id: str,
    db: AsyncSession = Depends(get_db),
) -> OpportunityResponse:
    """Get a single opportunity by ID."""
    result = await db.execute(
        select(Opportunity).where(Opportunity.id == opportunity_id)
    )
    opportunity = result.scalar_one_or_none()
    
    if not opportunity:
        raise HTTPException(status_code=404, detail=f"Opportunity {opportunity_id} not found")
    
    return OpportunityResponse.model_validate(opportunity)


@router.post("", response_model=OpportunityResponse, status_code=201)
async def create_opportunity(
    opportunity_data: OpportunityCreate,
    db: AsyncSession = Depends(get_db),
) -> OpportunityResponse:
    """Create a new opportunity."""
    account_result = await db.execute(
        select(Account).where(Account.id == opportunity_data.account_id)
    )
    if not account_result.scalar_one_or_none():
        raise HTTPException(
            status_code=400,
            detail=f"Account {opportunity_data.account_id} not found"
        )
    
    stage_result = await db.execute(
        select(PipelineStage).where(PipelineStage.id == opportunity_data.stage_id)
    )
    stage = stage_result.scalar_one_or_none()
    if not stage:
        raise HTTPException(
            status_code=400,
            detail=f"Pipeline stage {opportunity_data.stage_id} not found"
        )
    
    opportunity = Opportunity(
        id=generate_opportunity_id(),
        **opportunity_data.model_dump(),
    )
    
    if opportunity.probability is None:
        opportunity.probability = stage.probability
    
    db.add(opportunity)
    await db.commit()
    await db.refresh(opportunity)
    
    return OpportunityResponse.model_validate(opportunity)


@router.put("/{opportunity_id}", response_model=OpportunityResponse)
async def update_opportunity(
    opportunity_id: str,
    opportunity_data: OpportunityUpdate,
    db: AsyncSession = Depends(get_db),
) -> OpportunityResponse:
    """Update an existing opportunity."""
    result = await db.execute(
        select(Opportunity).where(Opportunity.id == opportunity_id)
    )
    opportunity = result.scalar_one_or_none()
    
    if not opportunity:
        raise HTTPException(status_code=404, detail=f"Opportunity {opportunity_id} not found")
    
    if opportunity_data.stage_id is not None:
        stage_result = await db.execute(
            select(PipelineStage).where(PipelineStage.id == opportunity_data.stage_id)
        )
        if not stage_result.scalar_one_or_none():
            raise HTTPException(
                status_code=400,
                detail=f"Pipeline stage {opportunity_data.stage_id} not found"
            )
    
    update_data = opportunity_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(opportunity, field, value)
    
    await db.commit()
    await db.refresh(opportunity)
    
    return OpportunityResponse.model_validate(opportunity)


@router.delete("/{opportunity_id}", status_code=204)
async def delete_opportunity(
    opportunity_id: str,
    db: AsyncSession = Depends(get_db),
) -> None:
    """Delete an opportunity."""
    result = await db.execute(
        select(Opportunity).where(Opportunity.id == opportunity_id)
    )
    opportunity = result.scalar_one_or_none()
    
    if not opportunity:
        raise HTTPException(status_code=404, detail=f"Opportunity {opportunity_id} not found")
    
    await db.delete(opportunity)
    await db.commit()
