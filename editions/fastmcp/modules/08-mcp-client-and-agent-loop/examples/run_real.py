import os
import sys

import anyio

from fastmcp import Client
from fastmcp.client.transports import StdioTransport

from agent import anthropic_ask, run_agent


async def approve_by_asking(tool, args) -> bool:
    answer = await anyio.to_thread.run_sync(input, f"Allow {tool.name} {args}? [y/N] ")
    return answer.strip().lower() == "y"


async def main(prompt: str) -> None:
    server = StdioTransport(
        command="uv",
        args=["run", "server.py"],
        env={"NOTEBOOK_DB": os.path.abspath("notes.db")},
    )
    async with Client(server) as client:
        print(await run_agent(client, anthropic_ask(), prompt, approve_by_asking))


anyio.run(main, " ".join(sys.argv[1:]) or "What notes do I have?")
