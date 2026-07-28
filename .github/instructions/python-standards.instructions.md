---
description: "Use when writing or reviewing Python code in this project — covers async patterns, type hints, FastAPI conventions, and project-specific anti-patterns to avoid."
applyTo: "**/*.py"
---

# Python Coding Standards

## Core Rules

- **Async-first**: All database and HTTP I/O MUST use `async/await`. Never use `psycopg2`, `requests`, or any synchronous driver.
- **Type hints everywhere**: Every function parameter and return type must be annotated. No bare `Any` without justification.
- **Structured logging**: Use `logging.getLogger(__name__)` with JSON-structured output. Never use `print()`.
- **Pydantic models**: Validate ALL API inputs and outputs using Pydantic v2 models.

## FastAPI Conventions

```python
# Correct: async route handlers
@router.get("/api/items", response_model=list[ItemSchema])
async def list_items(db: AsyncSession = Depends(get_db)) -> list[ItemSchema]:
    ...

# WRONG: sync route handler
@router.get("/api/items")
def list_items():  # ❌ never sync
    ...
```

## Database (asyncpg / SQLAlchemy async)

```python
# Always use async sessions
async with get_db_session() as session:
    result = await session.execute(select(Model))
```

## MCP Tools — Critical Pattern

Always use `_carrier(ctx)` — NEVER `ctx.meta`:

```python
def _carrier(ctx: Context) -> dict:
    try:
        rc = ctx.request_context
        if rc and rc.meta:
            return rc.meta.model_dump(exclude_none=True)
    except Exception:
        pass
    return {}
```

For list-returning MCP tools, unwrap paginated responses:
```python
return result.get("items", result) if isinstance(result, dict) else result
```

## OpenTelemetry

Every significant operation must have a span:
```python
from opentelemetry import trace
tracer = trace.get_tracer(__name__)

with tracer.start_as_current_span("operation_name") as span:
    span.set_attribute("key", value)
```

## Prohibited Patterns

- ❌ `print()` for any logging
- ❌ `ctx.meta` — use `_carrier(ctx)` 
- ❌ `WeasyPrint` — use `xhtml2pdf`
- ❌ Synchronous DB drivers (`psycopg2`, `sqlite3`)
- ❌ Global mutable state for DB connections
- ❌ Hardcoded secrets or API keys
- ❌ `except Exception: pass` without logging
