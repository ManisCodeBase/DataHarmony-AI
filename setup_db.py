"""Setup script: create mcp_demo database and all 4 schemas."""
import asyncio
import asyncpg

DB_URL = "postgresql://postgres:postgres@localhost:5432"


async def setup():
    conn = await asyncpg.connect(f"{DB_URL}/postgres")

    exists = await conn.fetchval("SELECT 1 FROM pg_database WHERE datname = 'mcp_demo'")
    if not exists:
        await conn.execute("CREATE DATABASE mcp_demo")
        print("Created database: mcp_demo")
    else:
        print("Database mcp_demo already exists")
    await conn.close()

    conn2 = await asyncpg.connect(f"{DB_URL}/mcp_demo")
    for schema in ["salesforce", "sap", "workday", "jira"]:
        await conn2.execute(f"CREATE SCHEMA IF NOT EXISTS {schema}")
        print(f"  Schema ready: {schema}")
    await conn2.close()
    print("Done.")


if __name__ == "__main__":
    asyncio.run(setup())
