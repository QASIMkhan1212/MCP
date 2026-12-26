import anyio

from mcp import Client, MCPError
from mcp.client import ClientRequestContext
from mcp.types import ElicitRequestParams, ElicitResult

from checkout_server import mcp


async def say_yes(context: ClientRequestContext, params: ElicitRequestParams) -> ElicitResult:
    print("   the server asks:", params.message)
    return ElicitResult(action="accept", content={"ok": True})


async def say_no(context: ClientRequestContext, params: ElicitRequestParams) -> ElicitResult:
    print("   the server asks:", params.message)
    return ElicitResult(action="decline")


async def dismiss(context: ClientRequestContext, params: ElicitRequestParams) -> ElicitResult:
    print("   the server asks:", params.message)
    return ElicitResult(action="cancel")


async def order(label: str, **client_options) -> None:
    async with Client(mcp, **client_options) as client:
        print(f"{label}  [protocol {client.protocol_version}]")
        try:
            result = await client.call_tool("place_order", {"skus": ["BK-001", "BK-003"]})
            print("   result:", result.content[0].text)
        except MCPError as exc:
            print("   MCPError:", exc.code, exc.message)


async def main() -> None:
    await order("auto mode, user says yes", elicitation_callback=say_yes)
    await order("auto mode, user says no", elicitation_callback=say_no)
    await order("auto mode, user dismisses the question", elicitation_callback=dismiss)
    await order("legacy mode, user says yes", mode="legacy", elicitation_callback=say_yes)
    await order("auto mode, no callback registered")


anyio.run(main)
