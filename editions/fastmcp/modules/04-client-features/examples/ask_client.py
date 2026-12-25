import anyio

from fastmcp import Client
from checkout_server import mcp


async def confirm_yes(message, response_type, params, context):
    print("The server asks:", message)
    return {"ok": True}


async def main() -> None:
    async with Client(mcp, elicitation_handler=confirm_yes) as client:
        result = await client.call_tool("place_order", {"skus": ["BK-001", "BK-003"]})
        print(result.content[0].text)


anyio.run(main)
