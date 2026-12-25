import anyio
import httpx2

from mcp import Client
from mcp.client.streamable_http import streamable_http_client

URL = "http://127.0.0.1:8000/mcp"


def leaves(error: BaseException):
    if isinstance(error, BaseExceptionGroup):
        for inner in error.exceptions:
            yield from leaves(inner)
    else:
        yield error


async def run(label: str, token: str) -> None:
    print(f"--- {label}")
    async with httpx2.AsyncClient(headers={"Authorization": f"Bearer {token}"}, timeout=httpx2.Timeout(30.0, read=300.0)) as http:
        async with Client(streamable_http_client(URL, http_client=http)) as client:
            print("protocol:", client.protocol_version)
            who = await client.call_tool("whoami", {})
            print("whoami ->", who.content[0].text)
            added = await client.call_tool("add_note", {"text": "written over HTTP"})
            print("add_note -> is_error:", added.is_error, "|", added.content[0].text)


async def main() -> None:
    await run("read-only token", "read-token")
    await run("read and write token", "write-token")
    print("--- no token at all")
    async with httpx2.AsyncClient() as http:
        try:
            async with Client(streamable_http_client(URL, http_client=http)) as client:
                await client.list_tools()
        except BaseException as error:
            for leaf in leaves(error):
                print(type(leaf).__name__, "->", leaf)

anyio.run(main)
