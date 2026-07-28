"""Hub Backend launcher — sets WindowsSelectorEventLoopPolicy before uvicorn starts.

This wrapper ensures psycopg3 (AsyncConnectionPool) can run on Windows,
where the default ProactorEventLoop is incompatible with psycopg async mode.
"""
import sys

if sys.platform == "win32":
    import asyncio
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

import uvicorn

if __name__ == "__main__":
    # No --reload so the event loop policy set above is not bypassed by a reload subprocess.
    uvicorn.run(
        "main:app",
        host="127.0.0.1",
        port=5000,
        reload=False,
        loop="none",   # don't override the WindowsSelectorEventLoopPolicy we just set
    )
