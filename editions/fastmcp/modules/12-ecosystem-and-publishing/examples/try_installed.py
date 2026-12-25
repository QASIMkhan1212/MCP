"""Run the built wheel the way a client would, with uvx, and talk to it over stdio."""
import sys
import tempfile
from pathlib import Path

import anyio

from fastmcp import Client
from fastmcp.client.transports import StdioTransport


async def main(wheel: str) -> None:
    with tempfile.TemporaryDirectory() as folder:
        database = Path(folder) / "notes.db"
        server = StdioTransport(
            command="uvx",
            args=["--from", str(Path(wheel).resolve()), "notebook-mcp"],
            env={"NOTEBOOK_DB": str(database)},
        )
        async with Client(server) as client:
            tools = await client.list_tools()
            print("tools:", [tool.name for tool in tools])
            result = await client.call_tool("add_note", {"text": "installed from the wheel"})
            print("add_note ->", result.content[0].text)
        print("database file created:", database.exists())


anyio.run(main, sys.argv[1])
