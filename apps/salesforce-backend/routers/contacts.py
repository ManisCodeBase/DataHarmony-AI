"""Contact CRUD router for Salesforce API."""

import uuid
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from database import get_db
from models import Contact, Account
from schemas import ContactCreate, ContactUpdate, ContactResponse, PaginatedResponse

router = APIRouter(prefix="/contacts", tags=["Contacts"])


def generate_contact_id() -> str:
    """Generate a Salesforce-style contact ID."""
    return f"CON-{uuid.uuid4().hex[:8].upper()}"


@router.get("", response_model=PaginatedResponse)
async def list_contacts(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    account_id: Optional[str] = None,
    search: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
) -> PaginatedResponse:
    """List all contacts with pagination and filtering."""
    query = select(Contact)
    count_query = select(func.count(Contact.id))
    
    if account_id:
        query = query.where(Contact.account_id == account_id)
        count_query = count_query.where(Contact.account_id == account_id)
    
    if search:
        search_filter = (
            Contact.first_name.ilike(f"%{search}%") |
            Contact.last_name.ilike(f"%{search}%") |
            Contact.email.ilike(f"%{search}%")
        )
        query = query.where(search_filter)
        count_query = count_query.where(search_filter)
    
    total = await db.scalar(count_query)
    
    query = query.offset((page - 1) * size).limit(size).order_by(Contact.created_at.desc())
    result = await db.execute(query)
    contacts = result.scalars().all()
    
    return PaginatedResponse(
        items=[ContactResponse.model_validate(c) for c in contacts],
        total=total or 0,
        page=page,
        size=size,
        pages=(total or 0 + size - 1) // size,
    )


@router.get("/{contact_id}", response_model=ContactResponse)
async def get_contact(
    contact_id: str,
    db: AsyncSession = Depends(get_db),
) -> ContactResponse:
    """Get a single contact by ID."""
    result = await db.execute(
        select(Contact).where(Contact.id == contact_id)
    )
    contact = result.scalar_one_or_none()
    
    if not contact:
        raise HTTPException(status_code=404, detail=f"Contact {contact_id} not found")
    
    return ContactResponse.model_validate(contact)


@router.post("", response_model=ContactResponse, status_code=201)
async def create_contact(
    contact_data: ContactCreate,
    db: AsyncSession = Depends(get_db),
) -> ContactResponse:
    """Create a new contact."""
    result = await db.execute(
        select(Account).where(Account.id == contact_data.account_id)
    )
    if not result.scalar_one_or_none():
        raise HTTPException(
            status_code=400,
            detail=f"Account {contact_data.account_id} not found"
        )
    
    contact = Contact(
        id=generate_contact_id(),
        **contact_data.model_dump(),
    )
    db.add(contact)
    await db.commit()
    await db.refresh(contact)
    
    return ContactResponse.model_validate(contact)


@router.put("/{contact_id}", response_model=ContactResponse)
async def update_contact(
    contact_id: str,
    contact_data: ContactUpdate,
    db: AsyncSession = Depends(get_db),
) -> ContactResponse:
    """Update an existing contact."""
    result = await db.execute(
        select(Contact).where(Contact.id == contact_id)
    )
    contact = result.scalar_one_or_none()
    
    if not contact:
        raise HTTPException(status_code=404, detail=f"Contact {contact_id} not found")
    
    update_data = contact_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(contact, field, value)
    
    await db.commit()
    await db.refresh(contact)
    
    return ContactResponse.model_validate(contact)


@router.delete("/{contact_id}", status_code=204)
async def delete_contact(
    contact_id: str,
    db: AsyncSession = Depends(get_db),
) -> None:
    """Delete a contact."""
    result = await db.execute(
        select(Contact).where(Contact.id == contact_id)
    )
    contact = result.scalar_one_or_none()
    
    if not contact:
        raise HTTPException(status_code=404, detail=f"Contact {contact_id} not found")
    
    await db.delete(contact)
    await db.commit()
