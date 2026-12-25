import anyio

from fastmcp import Client


async def show(progress: float, total: float | None, message: str | None) -> None:
    print(f"   progress {progress}/{total}: {message}")


async def main() -> None:
    for mode in ("auto", "legacy"):
        async with Client("http://127.0.0.1:8765/mcp", mode=mode) as client:
            print(f"[{mode}] protocol {client.protocol_version}")
            result = await client.call_tool("count_to", {"n": 2}, progress_handler=show)
            print("   result:", result.content[0].text)


anyio.run(main)
