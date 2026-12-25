import os
import tempfile

import anyio

os.environ["NOTEBOOK_DB"] = os.path.join(tempfile.mkdtemp(), "notes.db")

from fastmcp import Client  # noqa: E402

from server import mcp  # noqa: E402


async def main() -> None:
    async with Client(mcp) as client:
        added = await client.call_tool("add_note", {"text": "remember me"})
        print("first run: added note", added.structured_content["id"])
    async with Client(mcp) as client:
        found = await client.call_tool("search_notes", {"query": "remember"})
        print("second run: found", [n["text"] for n in found.structured_content["result"]])


anyio.run(main)
