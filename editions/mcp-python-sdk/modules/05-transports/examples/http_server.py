from mcp.server import MCPServer
from mcp.server.mcpserver import Context

mcp = MCPServer("Transports", version="0.1.0")


@mcp.tool()
def add(a: int, b: int) -> int:
    """Add two numbers."""
    return a + b


@mcp.tool()
async def count_to(n: int, ctx: Context) -> str:
    """Count to n, reporting progress after every step."""
    for i in range(1, n + 1):
        await ctx.report_progress(i, total=n, message=f"step {i}")
    return f"counted to {n}"


if __name__ == "__main__":
    mcp.run(transport="streamable-http", host="127.0.0.1", port=8765)
