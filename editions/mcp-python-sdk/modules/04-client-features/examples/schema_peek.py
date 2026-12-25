import json

import anyio

from mcp import Client

from checkout_server import mcp


async def main() -> None:
    async with Client(mcp) as client:
        tools = await client.list_tools()
        print(json.dumps(tools.tools[0].input_schema, indent=2))


anyio.run(main)
