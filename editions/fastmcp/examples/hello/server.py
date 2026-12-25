from fastmcp import FastMCP

mcp = FastMCP("Hello")

@mcp.tool
def add(a: int, b: int) -> int:
    """Add two integers."""
    return a + b

@mcp.resource("greeting://{name}")
def greeting(name: str) -> str:
    """Return a personalised greeting."""
    return f"Hello, {name}!"

@mcp.prompt
def review(code: str) -> str:
    """Ask for a code review."""
    return f"Please review this code and list any bugs:\n\n{code}"

if __name__ == "__main__":
    mcp.run()
