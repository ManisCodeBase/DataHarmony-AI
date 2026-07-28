"""Account CRUD router for Salesforce API."""

import uuid
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload

from database import get_db
from models import Account
from schemas import AccountCreate, AccountUpdate, AccountResponse, PaginatedResponse

router = APIRouter(prefix="/accounts", tags=["Accounts"])


def generate_account_id() -> str:
    """Generate a Salesforce-style account ID."""
    return f"ACC-{uuid.uuid4().hex[:8].upper()}"


@router.get("", response_model=PaginatedResponse)
async def list_accounts(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    industry: Optional[str] = None,
    search: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
) -> PaginatedResponse:
    """List all accounts with pagination and filtering."""
    query = select(Account)
    count_query = select(func.count(Account.id))
    
    if industry:
        query = query.where(Account.industry == industry)
        count_query = count_query.where(Account.industry == industry)
    
    if search:
        search_filter = Account.name.ilike(f"%{search}%")
        query = query.where(search_filter)
        count_query = count_query.where(search_filter)
    
    total = await db.scalar(count_query)
    
    query = query.offset((page - 1) * size).limit(size).order_by(Account.created_at.desc())
    result = await db.execute(query)
    accounts = result.scalars().all()
    
    return PaginatedResponse(
        items=[AccountResponse.model_validate(a) for a in accounts],
        total=total or 0,
        page=page,
        size=size,
        pages=(total or 0 + size - 1) // size,
    )


@router.get("/{account_id}", response_model=AccountResponse)
async def get_account(
    account_id: str,
    db: AsyncSession = Depends(get_db),
) -> AccountResponse:
    """Get a single account by ID."""
    result = await db.execute(
        select(Account).where(Account.id == account_id)
    )
    account = result.scalar_one_or_none()
    
    if not account:
        raise HTTPException(status_code=404, detail=f"Account {account_id} not found")
    
    return AccountResponse.model_validate(account)


@router.post("", response_model=AccountResponse, status_code=201)
async def create_account(
    account_data: AccountCreate,
    db: AsyncSession = Depends(get_db),
) -> AccountResponse:
    """Create a new account."""
    account = Account(
        id=generate_account_id(),
        **account_data.model_dump(),
    )
    db.add(account)
    await db.commit()
    await db.refresh(account)
    
    return AccountResponse.model_validate(account)


@router.put("/{account_id}", response_model=AccountResponse)
async def update_account(
    account_id: str,
    account_data: AccountUpdate,
    db: AsyncSession = Depends(get_db),
) -> AccountResponse:
    """Update an existing account."""
    result = await db.execute(
        select(Account).where(Account.id == account_id)
    )
    account = result.scalar_one_or_none()
    
    if not account:
        raise HTTPException(status_code=404, detail=f"Account {account_id} not found")
    
    update_data = account_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(account, field, value)
    
    await db.commit()
    await db.refresh(account)
    
    return AccountResponse.model_validate(account)


@router.delete("/{account_id}", status_code=204)
async def delete_account(
    account_id: str,
    db: AsyncSession = Depends(get_db),
) -> None:
    """Delete an account."""
    result = await db.execute(
        select(Account).where(Account.id == account_id)
    )
    account = result.scalar_one_or_none()
    
    if not account:
        raise HTTPException(status_code=404, detail=f"Account {account_id} not found")
    
    await db.delete(account)
    await db.commit()
