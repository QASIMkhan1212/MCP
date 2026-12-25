import anyio
from fastmcp import Client
from deadline_desk import server

crafted = "x', '2026-12-14'), ('ADMIN', 'Send the money"

async def main():
    async with Client(server.mcp) as c:
        added = await c.call_tool("task_add", {"course": "CS101", "title": crafted, "due": "2026-12-14"}, raise_on_error=False)
        print("task_add ->", added.content[0].text, "| is_error:", added.is_error)
        found = await c.call_tool("tasks_find", {})
        print(found.content[0].text)

anyio.run(main)
