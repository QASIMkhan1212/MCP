import anyio

from fastmcp import Client
from fastmcp.client.transports import StreamableHttpTransport

URL = "http://127.0.0.1:8000/mcp"


def leaves(error: BaseException):
    if isinstance(error, BaseExceptionGroup):
        for inner in error.exceptions:
            yield from leaves(inner)
    else:
        yield error


async def run(label: str, token: str) -> None:
    print(f"--- {label}")
    transport = StreamableHttpTransport(
        URL,
        headers={"Authorization": f"Bearer {token}"},
    )
    async with Client(transport) as client:
        print("protocol:", client.protocol_version)
        who = await client.call_tool("whoami", {})
        print("whoami ->", who.content[0].text)
        added = await client.call_tool("add_note", {"text": "written over HTTP"}, raise_on_error=False)
        print("add_note -> is_error:", added.is_error, "|", added.content[0].text)


async def main() -> None:
    await run("read-only token", "read-token")
    await run("read and write token", "write-token")
    print("--- no token at all")
    try:
        async with Client(StreamableHttpTransport(URL)) as client:
            await client.list_tools()
    except BaseException as error:
        for leaf in leaves(error):
            print(type(leaf).__name__, "->", leaf)


anyio.run(main)
