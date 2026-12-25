from fastmcp import FastMCP

mcp = FastMCP("Notes")


@mcp.tool
def add_note(text: str) -> str:
    """Save a note."""
    return f"Saved: {text}"


app = mcp.http_app(
    host_origin_protection=True,
    allowed_hosts=["mcp.example.com", "mcp.example.com:*"],
    allowed_origins=["https://app.example.com"],
)
