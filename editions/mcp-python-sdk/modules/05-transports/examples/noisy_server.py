from mcp.server import MCPServer

print("starting up...", flush=True)  # a harmless-looking line

mcp = MCPServer("Noisy")


@mcp.tool()
def ping() -> str:
    """Say pong."""
    print("handling ping", flush=True)
    return "pong"


if __name__ == "__main__":
    mcp.run()
