"""Activity CRUD router for Salesforce API."""

import uuid
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from database import get_db
from models import Activity, Opportunity, Contact
from schemas import ActivityCreate, ActivityResponse, PaginatedResponse

router = APIRouter(prefix="/activities", tags=["Activities"])


def generate_activity_id() -> str:
    """Generate a Salesforce-style activity ID."""
    return f"ACT-{uuid.uuid4().hex[:8].upper()}"


@router.get("", response_model=PaginatedResponse)
async def list_activities(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    opportunity_id: Optional[str] = None,
    contact_id: Optional[str] = None,
    type: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
) -> PaginatedResponse:
    """List all activities with pagination and filtering."""
    query = select(Activity)
    count_query = select(func.count(Activity.id))
    
    if opportunity_id:
        query = query.where(Activity.opportunity_id == opportunity_id)
        count_query = count_query.where(Activity.opportunity_id == opportunity_id)
    
    if contact_id:
        query = query.where(Activity.contact_id == contact_id)
        count_query = count_query.where(Activity.contact_id == contact_id)
    
    if type:
        query = query.where(Activity.type == type)
        count_query = count_query.where(Activity.type == type)
    
    total = await db.scalar(count_query)
    
    query = query.offset((page - 1) * size).limit(size).order_by(Activity.activity_date.desc())
    result = await db.execute(query)
    activities = result.scalars().all()
    
    return PaginatedResponse(
        items=[ActivityResponse.model_validate(a) for a in activities],
        total=total or 0,
        page=page,
        size=size,
        pages=(total or 0 + size - 1) // size,
    )


@router.get("/{activity_id}", response_model=ActivityResponse)
async def get_activity(
    activity_id: str,
    db: AsyncSession = Depends(get_db),
) -> ActivityResponse:
    """Get a single activity by ID."""
    result = await db.execute(
        select(Activity).where(Activity.id == activity_id)
    )
    activity = result.scalar_one_or_none()
    
    if not activity:
        raise HTTPException(status_code=404, detail=f"Activity {activity_id} not found")
    
    return ActivityResponse.model_validate(activity)


@router.post("", response_model=ActivityResponse, status_code=201)
async def create_activity(
    activity_data: ActivityCreate,
    db: AsyncSession = Depends(get_db),
) -> ActivityResponse:
    """Create a new activity (log a call, email, meeting, or note)."""
    if activity_data.opportunity_id:
        opp_result = await db.execute(
            select(Opportunity).where(Opportunity.id == activity_data.opportunity_id)
        )
        if not opp_result.scalar_one_or_none():
            raise HTTPException(
                status_code=400,
                detail=f"Opportunity {activity_data.opportunity_id} not found"
            )
    
    if activity_data.contact_id:
        contact_result = await db.execute(
            select(Contact).where(Contact.id == activity_data.contact_id)
        )
        if not contact_result.scalar_one_or_none():
            raise HTTPException(
                status_code=400,
                detail=f"Contact {activity_data.contact_id} not found"
            )
    
    activity = Activity(
        id=generate_activity_id(),
        **activity_data.model_dump(),
    )
    db.add(activity)
    await db.commit()
    await db.refresh(activity)
    
    return ActivityResponse.model_validate(activity)


@router.delete("/{activity_id}", status_code=204)
async def delete_activity(
    activity_id: str,
    db: AsyncSession = Depends(get_db),
) -> None:
    """Delete an activity."""
    result = await db.execute(
        select(Activity).where(Activity.id == activity_id)
    )
    activity = result.scalar_one_or_none()
    
    if not activity:
        raise HTTPException(status_code=404, detail=f"Activity {activity_id} not found")
    
    await db.delete(activity)
    await db.commit()
