from mcp.server.mcpserver import MCPServer

mcp = MCPServer("Hello", version="0.1.0")


@mcp.tool()
def add(a: int, b: int) -> int:
    """Add two integers."""
    return a + b


@mcp.resource("greeting://{name}")
def greeting(name: str) -> str:
    """A personalised greeting."""
    return f"Hello, {name}!"


@mcp.prompt()
def review(code: str) -> str:
    """Ask the model to review a piece of code."""
    return f"Please review this code and list any bugs:\n\n{code}"


if __name__ == "__main__":
    mcp.run()
