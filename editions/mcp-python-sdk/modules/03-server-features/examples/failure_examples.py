from bookshop_server import mcp


@mcp.tool()
def broken_lookup(sku: str) -> str:
    """Lab only: hits an unexpected KeyError."""
    return {"BK-001": "Dune"}[sku]


@mcp.tool()
def polite_failure(sku: str) -> str:
    """Lab only: returns error text instead of raising."""
    return f"Error: no book {sku}"


if __name__ == "__main__":
    mcp.run()
