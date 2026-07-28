"""Seed data script for Salesforce simulation database."""

import asyncio
import os
import sys
from datetime import datetime, timedelta
import random

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "..", "apps", "salesforce-backend"))

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy import text

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+asyncpg://postgres:postgres@localhost:5432/mcp_demo"
)

INDUSTRIES = [
    "Technology", "Healthcare", "Finance", "Manufacturing", "Retail",
    "Energy", "Telecommunications", "Transportation", "Real Estate", "Education"
]

TITLES = [
    "CEO", "CTO", "CFO", "VP of Sales", "VP of Engineering",
    "Director of Marketing", "Product Manager", "Senior Engineer",
    "Account Manager", "Business Analyst"
]

DEPARTMENTS = [
    "Executive", "Engineering", "Sales", "Marketing", "Finance",
    "Operations", "Human Resources", "Legal", "Customer Success"
]

ACTIVITY_TYPES = ["call", "email", "meeting", "note"]

PIPELINE_STAGES = [
    ("Prospecting", 10, 1),
    ("Qualification", 20, 2),
    ("Needs Analysis", 40, 3),
    ("Value Proposition", 60, 4),
    ("Negotiation", 80, 5),
    ("Closed Won", 100, 6),
    ("Closed Lost", 0, 7),
]

COMPANY_NAMES = [
    "Acme Corporation", "TechStart Inc", "Global Solutions", "Innovate Labs",
    "DataDrive Systems", "CloudFirst Technologies", "Quantum Enterprises",
    "NextGen Software", "Pinnacle Industries", "Horizon Digital",
    "Synergy Partners", "Elite Services", "Prime Ventures", "Atlas Group",
    "Vanguard Tech"
]

FIRST_NAMES = [
    "James", "Mary", "Robert", "Patricia", "John", "Jennifer", "Michael",
    "Linda", "David", "Elizabeth", "William", "Barbara", "Richard", "Susan",
    "Joseph", "Jessica", "Thomas", "Sarah", "Christopher", "Karen"
]

LAST_NAMES = [
    "Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller",
    "Davis", "Rodriguez", "Martinez", "Hernandez", "Lopez", "Gonzalez",
    "Wilson", "Anderson", "Thomas", "Taylor", "Moore", "Jackson", "Martin"
]


async def seed_database():
    """Seed the Salesforce database with sample data."""
    engine = create_async_engine(DATABASE_URL, echo=True)
    async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    
    async with async_session() as session:
        await session.execute(text("CREATE SCHEMA IF NOT EXISTS salesforce"))
        await session.commit()
        
        for name, probability, sort_order in PIPELINE_STAGES:
            await session.execute(
                text("""
                    INSERT INTO salesforce.pipeline_stages (name, probability, sort_order)
                    VALUES (:name, :probability, :sort_order)
                    ON CONFLICT (name) DO NOTHING
                """),
                {"name": name, "probability": probability, "sort_order": sort_order}
            )
        await session.commit()
        
        accounts = []
        for i, company_name in enumerate(COMPANY_NAMES):
            account_id = f"ACC-{str(i+1).zfill(4)}"
            industry = random.choice(INDUSTRIES)
            revenue = random.randint(1, 100) * 1000000
            employees = random.randint(50, 5000)
            
            await session.execute(
                text("""
                    INSERT INTO salesforce.accounts 
                    (id, name, industry, website, phone, billing_city, billing_country, annual_revenue, employee_count, created_at, updated_at)
                    VALUES (:id, :name, :industry, :website, :phone, :city, :country, :revenue, :employees, :created, :updated)
                    ON CONFLICT (id) DO NOTHING
                """),
                {
                    "id": account_id,
                    "name": company_name,
                    "industry": industry,
                    "website": f"https://www.{company_name.lower().replace(' ', '')}.com",
                    "phone": f"+1-555-{random.randint(100, 999)}-{random.randint(1000, 9999)}",
                    "city": random.choice(["New York", "San Francisco", "Chicago", "Austin", "Seattle", "Boston"]),
                    "country": "USA",
                    "revenue": revenue,
                    "employees": employees,
                    "created": datetime.utcnow() - timedelta(days=random.randint(30, 365)),
                    "updated": datetime.utcnow(),
                }
            )
            accounts.append(account_id)
        await session.commit()
        
        contacts = []
        for i in range(30):
            contact_id = f"CON-{str(i+1).zfill(4)}"
            account_id = random.choice(accounts)
            first_name = random.choice(FIRST_NAMES)
            last_name = random.choice(LAST_NAMES)
            
            await session.execute(
                text("""
                    INSERT INTO salesforce.contacts
                    (id, account_id, first_name, last_name, email, phone, title, department, is_primary, created_at, updated_at)
                    VALUES (:id, :account_id, :first, :last, :email, :phone, :title, :dept, :primary, :created, :updated)
                    ON CONFLICT (id) DO NOTHING
                """),
                {
                    "id": contact_id,
                    "account_id": account_id,
                    "first": first_name,
                    "last": last_name,
                    "email": f"{first_name.lower()}.{last_name.lower()}@example.com",
                    "phone": f"+1-555-{random.randint(100, 999)}-{random.randint(1000, 9999)}",
                    "title": random.choice(TITLES),
                    "dept": random.choice(DEPARTMENTS),
                    "primary": i % 3 == 0,
                    "created": datetime.utcnow() - timedelta(days=random.randint(10, 200)),
                    "updated": datetime.utcnow(),
                }
            )
            contacts.append(contact_id)
        await session.commit()
        
        opportunities = []
        for i in range(25):
            opp_id = f"OPP-{str(i+1).zfill(4)}"
            account_id = random.choice(accounts)
            stage_id = random.randint(1, 7)
            amount = random.randint(10, 500) * 1000
            
            await session.execute(
                text("""
                    INSERT INTO salesforce.opportunities
                    (id, account_id, name, stage_id, amount, close_date, probability, description, owner, created_at, updated_at)
                    VALUES (:id, :account_id, :name, :stage_id, :amount, :close, :prob, :desc, :owner, :created, :updated)
                    ON CONFLICT (id) DO NOTHING
                """),
                {
                    "id": opp_id,
                    "account_id": account_id,
                    "name": f"Enterprise Deal - Q{random.randint(1,4)} {random.randint(2024, 2026)}",
                    "stage_id": stage_id,
                    "amount": amount,
                    "close": datetime.utcnow() + timedelta(days=random.randint(30, 180)),
                    "prob": PIPELINE_STAGES[stage_id - 1][1],
                    "desc": f"Potential deal worth ${amount:,}",
                    "owner": f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}",
                    "created": datetime.utcnow() - timedelta(days=random.randint(5, 90)),
                    "updated": datetime.utcnow(),
                }
            )
            opportunities.append(opp_id)
        await session.commit()
        
        for i in range(10):
            activity_id = f"ACT-{str(i+1).zfill(4)}"
            activity_type = random.choice(ACTIVITY_TYPES)
            
            await session.execute(
                text("""
                    INSERT INTO salesforce.activities
                    (id, opportunity_id, contact_id, type, subject, description, activity_date, duration_minutes, owner, created_at)
                    VALUES (:id, :opp_id, :contact_id, :type, :subject, :desc, :date, :duration, :owner, :created)
                    ON CONFLICT (id) DO NOTHING
                """),
                {
                    "id": activity_id,
                    "opp_id": random.choice(opportunities) if random.random() > 0.3 else None,
                    "contact_id": random.choice(contacts) if random.random() > 0.3 else None,
                    "type": activity_type,
                    "subject": f"{activity_type.title()} - Follow up discussion",
                    "desc": f"Discussed next steps and requirements",
                    "date": datetime.utcnow() - timedelta(days=random.randint(0, 30)),
                    "duration": random.randint(15, 60) if activity_type in ["call", "meeting"] else None,
                    "owner": f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}",
                    "created": datetime.utcnow(),
                }
            )
        await session.commit()
        
        print("Salesforce seed data created successfully!")
        print(f"  - {len(accounts)} accounts")
        print(f"  - {len(contacts)} contacts")
        print(f"  - {len(opportunities)} opportunities")
        print(f"  - 10 activities")
        print(f"  - {len(PIPELINE_STAGES)} pipeline stages")
    
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(seed_database())
