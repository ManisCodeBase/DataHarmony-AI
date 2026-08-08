"""Run hub schema migrations — creates conversations and pending_approvals tables."""
import asyncio
import asyncpg

DB_URL = "postgresql://postgres:postgres@localhost:5432/mcp_demo"

SQL = """
CREATE SCHEMA IF NOT EXISTS hub;

CREATE TABLE IF NOT EXISTS hub.conversations (
    thread_id UUID PRIMARY KEY,
    title VARCHAR(255),
    turn_count INTEGER NOT NULL DEFAULT 0,
    last_activity TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    session_hint VARCHAR(64),
    pending_approval_expires_at TIMESTAMPTZ
);
CREATE INDEX IF NOT EXISTS idx_conversations_last_activity ON hub.conversations(last_activity);

CREATE TABLE IF NOT EXISTS hub.pending_approvals (
    thread_id UUID NOT NULL,
    checkpoint_id VARCHAR(256) NOT NULL,
    tool_name VARCHAR(120) NOT NULL,
    system VARCHAR(32) NOT NULL,
    operation VARCHAR(16) NOT NULL,
    proposed_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    expires_at TIMESTAMPTZ NOT NULL,
    PRIMARY KEY (thread_id, checkpoint_id)
);
CREATE INDEX IF NOT EXISTS idx_pending_approvals_expires_at ON hub.pending_approvals(expires_at);
"""


async def main() -> None:
    conn = await asyncpg.connect(DB_URL)
    await conn.execute(SQL)
    await conn.close()
    print("Hub migrations applied successfully.")
    # Verify
    conn = await asyncpg.connect(DB_URL)
    rows = await conn.fetch(
        "SELECT table_name FROM information_schema.tables WHERE table_schema='hub' ORDER BY table_name"
    )
    for r in rows:
        print(f"  hub.{r['table_name']}")
    await conn.close()


asyncio.run(main())
