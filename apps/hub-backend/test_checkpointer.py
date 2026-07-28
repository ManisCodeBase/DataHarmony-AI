"""Test checkpointer connection."""
import asyncio
import os
os.chdir(r"C:\Mani\AI Projects\AgenticAI_With_MCP_for_Report_Generation\apps\hub-backend")
from dotenv import load_dotenv
load_dotenv()

from settings import settings

print(f"HUB_MODE={settings.hub_mode}")
print(f"LANGGRAPH_CHECKPOINT_URL={settings.langgraph_checkpoint_url!r}")
print(f"checkpointer_enabled={settings.checkpointer_enabled}")
print(f"hub_mode_at_least(v6_memory)={settings.hub_mode_at_least('v6_memory')}")

async def main():
    if not settings.langgraph_checkpoint_url:
        print("ERROR: LANGGRAPH_CHECKPOINT_URL is empty!")
        return
    from psycopg_pool import AsyncConnectionPool
    from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
    try:
        pool = AsyncConnectionPool(
            conninfo=settings.langgraph_checkpoint_url,
            max_size=5,
            open=False,
        )
        await pool.open()
        chk = AsyncPostgresSaver(pool)
        await chk.setup()
        print("SUCCESS: Checkpointer connected and tables created!")
        await pool.close()
    except Exception as e:
        print(f"FAILED: {e}")

asyncio.run(main())
