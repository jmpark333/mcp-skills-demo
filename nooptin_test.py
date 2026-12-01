import asyncio
from fastmcp import Client

async def main():
    async with Client("server.py") as c:
        try:
            await c.list_skills_mcp()
        except Exception as exc:
            print(type(exc).__name__, "|", exc)

asyncio.run(main())
