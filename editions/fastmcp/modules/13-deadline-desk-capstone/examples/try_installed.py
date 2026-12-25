"""Run the built wheel the way a client would, with uvx, and talk to it over stdio."""
import sys
import tempfile
from pathlib import Path

import anyio

from fastmcp import Client
from fastmcp.client.transports import StdioTransport


async def main(wheel: str) -> None:
    with tempfile.TemporaryDirectory() as folder:
        database = Path(folder) / "desk.db"
        server = StdioTransport(
            command="uvx",
            args=["--from", str(Path(wheel).resolve()), "deadline-desk"],
            env={"DESK_DB": str(database)},
        )
        async with Client(server) as client:
            tools = await client.list_tools()
            print("tools:", [tool.name for tool in tools])
            result = await client.call_tool("task_add", {"course": "cs101", "title": "installed from the wheel", "due": "2026-12-14"})
            print("task_add ->", result.content[0].text)
        print("database file created:", database.exists())


anyio.run(main, sys.argv[1])
