"""Jira ticketing seed data script."""

import asyncio
import os
import random
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy import text

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+asyncpg://postgres:postgres@localhost:5432/mcp_demo")

PROJECTS = [
    {"id": "PROJ-001", "key": "PLAT", "name": "Platform Engineering", "description": "Core infrastructure and platform services", "lead": "Sarah Chen", "project_type": "software"},
    {"id": "PROJ-002", "key": "FEAT", "name": "Feature Development", "description": "New product features and enhancements", "lead": "James Anderson", "project_type": "software"},
    {"id": "PROJ-003", "key": "OPS", "name": "Operations", "description": "Ops tickets, incidents, and maintenance", "lead": "Robert Thompson", "project_type": "ops"},
]

SPRINTS = [
    {"id": "SPR-001", "project_id": "PROJ-001", "name": "Platform Sprint 1", "goal": "Set up CI/CD pipeline", "status": "completed"},
    {"id": "SPR-002", "project_id": "PROJ-001", "name": "Platform Sprint 2", "goal": "Database migrations and ORM setup", "status": "completed"},
    {"id": "SPR-003", "project_id": "PROJ-002", "name": "Feature Sprint 1", "goal": "User authentication and authorization", "status": "active"},
    {"id": "SPR-004", "project_id": "PROJ-002", "name": "Feature Sprint 2", "goal": "Dashboard and reporting", "status": "planning"},
]

ASSIGNEES = ["Sarah Chen", "James Anderson", "Robert Thompson", "Jennifer Martinez", "William Johnson", "Patricia Williams", "Christopher Brown"]
REPORTERS = ["Emma Wilson", "David Garcia", "Michael Brown", "Linda Davis"]

ISSUE_TITLES = [
    ("PLAT-001", "PROJ-001", "SPR-001", "Set up GitHub Actions CI pipeline", "story", "done", "high", "Sarah Chen", 5),
    ("PLAT-002", "PROJ-001", "SPR-001", "Configure Docker multi-stage builds", "task", "done", "medium", "Robert Thompson", 3),
    ("PLAT-003", "PROJ-001", "SPR-001", "Implement health check endpoints", "task", "done", "high", "James Anderson", 2),
    ("PLAT-004", "PROJ-001", "SPR-002", "Set up PostgreSQL schema migrations with Alembic", "story", "done", "critical", "Sarah Chen", 8),
    ("PLAT-005", "PROJ-001", "SPR-002", "Configure async SQLAlchemy engine", "task", "done", "high", "Robert Thompson", 3),
    ("PLAT-006", "PROJ-001", None, "Add OpenTelemetry auto-instrumentation", "story", "in_progress", "high", "James Anderson", 5),
    ("PLAT-007", "PROJ-001", None, "Performance: optimize DB connection pooling", "task", "todo", "medium", "Sarah Chen", 3),
    ("PLAT-008", "PROJ-001", None, "Bug: connection timeout under load", "bug", "in_progress", "critical", "Robert Thompson", 5),
    ("FEAT-001", "PROJ-002", "SPR-003", "Implement JWT authentication", "story", "in_progress", "high", "Christopher Brown", 8),
    ("FEAT-002", "PROJ-002", "SPR-003", "Design user roles and permissions", "story", "in_review", "high", "Jennifer Martinez", 5),
    ("FEAT-003", "PROJ-002", "SPR-003", "Create login/logout API endpoints", "task", "done", "high", "James Anderson", 3),
    ("FEAT-004", "PROJ-002", "SPR-003", "Bug: token refresh not working", "bug", "in_progress", "critical", "Christopher Brown", 3),
    ("FEAT-005", "PROJ-002", "SPR-004", "Build dashboard React components", "story", "todo", "medium", "Jennifer Martinez", 13),
    ("FEAT-006", "PROJ-002", "SPR-004", "Implement data visualization charts", "story", "todo", "medium", "William Johnson", 8),
    ("FEAT-007", "PROJ-002", None, "Design system: create component library", "epic", "in_progress", "low", "Jennifer Martinez", 20),
    ("FEAT-008", "PROJ-002", None, "Add export to PDF/Excel functionality", "story", "todo", "low", "William Johnson", 5),
    ("OPS-001", "PROJ-003", None, "Rotate production database credentials", "task", "done", "critical", "Patricia Williams", 1),
    ("OPS-002", "PROJ-003", None, "Investigate high memory usage on API server", "bug", "in_progress", "high", "Robert Thompson", 3),
    ("OPS-003", "PROJ-003", None, "Update SSL certificates - expiring in 30 days", "task", "todo", "critical", "Sarah Chen", 2),
    ("OPS-004", "PROJ-003", None, "Database backup verification - monthly check", "task", "todo", "medium", "Patricia Williams", 2),
    ("OPS-005", "PROJ-003", None, "Upgrade Node.js to v22 LTS", "task", "in_progress", "low", "Robert Thompson", 3),
    ("FEAT-009", "PROJ-002", "SPR-003", "API rate limiting implementation", "story", "todo", "medium", "James Anderson", 5),
    ("PLAT-009", "PROJ-001", None, "Set up staging environment", "task", "todo", "medium", "Sarah Chen", 5),
    ("OPS-006", "PROJ-003", None, "Incident: Disk 85% full on DB server", "bug", "done", "critical", "Robert Thompson", 1),
    ("FEAT-010", "PROJ-002", "SPR-004", "Implement notifications system", "story", "todo", "medium", "Christopher Brown", 8),
    ("PLAT-010", "PROJ-001", "SPR-002", "Implement request ID middleware", "task", "done", "low", "James Anderson", 2),
    ("OPS-007", "PROJ-003", None, "Configure alerting for API response time > 500ms", "task", "todo", "high", "Patricia Williams", 3),
    ("FEAT-011", "PROJ-002", None, "Accessibility audit and fixes", "task", "todo", "low", "Jennifer Martinez", 5),
    ("PLAT-011", "PROJ-001", None, "Implement distributed caching with Redis", "story", "todo", "medium", "Robert Thompson", 8),
    ("FEAT-012", "PROJ-002", "SPR-003", "Write API integration tests", "task", "in_progress", "high", "William Johnson", 5),
    ("OPS-008", "PROJ-003", None, "Monthly security patch deployment", "task", "todo", "high", "Sarah Chen", 4),
]

COMMENTS_DATA = [
    ("CMT-001", "PLAT-001", "James Anderson", "CI pipeline is working great! All tests pass."),
    ("CMT-002", "PLAT-001", "Sarah Chen", "Great work, merged to main."),
    ("CMT-003", "PLAT-004", "Robert Thompson", "Alembic is configured with autogenerate. Tested on local."),
    ("CMT-004", "PLAT-008", "Sarah Chen", "Reproduced the issue - happens with >50 concurrent connections"),
    ("CMT-005", "PLAT-008", "Robert Thompson", "Looking into asyncpg pool settings"),
    ("CMT-006", "FEAT-001", "Jennifer Martinez", "Using python-jose for JWT. Should we also add refresh token rotation?"),
    ("CMT-007", "FEAT-001", "Christopher Brown", "Yes, refresh token rotation is important for security"),
    ("CMT-008", "FEAT-004", "Christopher Brown", "The issue is the token expiry check. Fix incoming."),
    ("CMT-009", "OPS-001", "Patricia Williams", "Credentials rotated successfully. All services updated."),
    ("CMT-010", "OPS-002", "Robert Thompson", "Memory leak found in log aggregation. Will patch tonight."),
    ("CMT-011", "FEAT-002", "Emma Wilson", "Roles design looks good. Approved for implementation."),
    ("CMT-012", "PLAT-006", "James Anderson", "OTel setup done for FastAPI, working on SQLAlchemy instrumentation"),
    ("CMT-013", "FEAT-007", "Jennifer Martinez", "Design tokens added. Starting with Button and Input components."),
    ("CMT-014", "OPS-006", "Robert Thompson", "Cleaned up old log files. Disk down to 45%."),
    ("CMT-015", "FEAT-005", "Emma Wilson", "Wireframes attached. Using TanStack Table for the data grids."),
    ("CMT-016", "FEAT-012", "David Garcia", "Tests covering all CRUD endpoints. Coverage at 87%."),
    ("CMT-017", "PLAT-007", "Sarah Chen", "Testing connection pool size 5 vs 10 vs 20. Results pending."),
    ("CMT-018", "OPS-003", "Michael Brown", "Critical! Must be done before Aug 15."),
    ("CMT-019", "FEAT-009", "James Anderson", "Using token bucket algorithm with Redis for rate limiting."),
    ("CMT-020", "PLAT-011", "Robert Thompson", "Redis cluster already provisioned. Starting on integration."),
]


async def seed_database():
    engine = create_async_engine(DATABASE_URL, echo=False)
    async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with async_session() as session:
        await session.execute(text("CREATE SCHEMA IF NOT EXISTS jira"))
        await session.commit()

        for p in PROJECTS:
            await session.execute(text("""
                INSERT INTO jira.projects (id, key, name, description, lead, project_type, is_active, created_at, updated_at)
                VALUES (:id, :key, :name, :description, :lead, :project_type, true, NOW(), NOW())
                ON CONFLICT (id) DO NOTHING
            """), p)

        for s in SPRINTS:
            start = datetime.utcnow() - timedelta(days=random.randint(14, 60))
            end = start + timedelta(days=14)
            await session.execute(text("""
                INSERT INTO jira.sprints (id, project_id, name, goal, status, start_date, end_date, created_at)
                VALUES (:id, :project_id, :name, :goal, :status, :start, :end, NOW())
                ON CONFLICT (id) DO NOTHING
            """), {**s, "start": start, "end": end})

        issue_key_map = {}
        for i, (issue_key, proj_id, sprint_id, title, issue_type, status, priority, assignee, points) in enumerate(ISSUE_TITLES):
            iss_id = f"ISS-{str(i + 1).zfill(3)}"
            issue_key_map[issue_key] = iss_id
            reporter = REPORTERS[i % len(REPORTERS)]
            created = datetime.utcnow() - timedelta(days=random.randint(1, 90))
            resolved = created + timedelta(days=random.randint(1, 14)) if status == "done" else None
            await session.execute(text("""
                INSERT INTO jira.issues (id, issue_key, project_id, sprint_id, title, issue_type, status, priority, assignee, reporter, story_points, created_at, updated_at, resolved_at)
                VALUES (:id, :issue_key, :project_id, :sprint_id, :title, :issue_type, :status, :priority, :assignee, :reporter, :points, :created, NOW(), :resolved)
                ON CONFLICT (id) DO NOTHING
            """), {
                "id": iss_id, "issue_key": issue_key, "project_id": proj_id,
                "sprint_id": sprint_id, "title": title, "issue_type": issue_type,
                "status": status, "priority": priority, "assignee": assignee,
                "reporter": reporter, "points": points, "created": created, "resolved": resolved,
            })

        for cmt_id, issue_key, author, body in COMMENTS_DATA:
            issue_db_id = issue_key_map.get(issue_key)
            if issue_db_id:
                await session.execute(text("""
                    INSERT INTO jira.comments (id, issue_id, author, body, created_at, updated_at)
                    VALUES (:id, :issue_id, :author, :body, NOW(), NOW())
                    ON CONFLICT (id) DO NOTHING
                """), {"id": cmt_id, "issue_id": issue_db_id, "author": author, "body": body})

        await session.commit()

    await engine.dispose()
    print("Jira seed data inserted successfully")


if __name__ == "__main__":
    asyncio.run(seed_database())
