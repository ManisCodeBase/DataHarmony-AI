import asyncio
import asyncpg

async def main():
    conn = await asyncpg.connect("postgresql://postgres:postgres@localhost:5432/mcp_demo")
    rows = await conn.fetch(
        "SELECT table_schema, table_name FROM information_schema.tables "
        "WHERE table_schema IN ('hub','public') ORDER BY table_schema, table_name"
    )
    for r in rows:
        print(f"{r['table_schema']}.{r['table_name']}")
    await conn.close()

asyncio.run(main())
