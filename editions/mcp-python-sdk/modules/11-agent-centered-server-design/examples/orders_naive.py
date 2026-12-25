"""Design A: every API endpoint becomes a tool, and every field comes back."""
from typing import Any

from mcp.server import MCPServer

from shop_data import CUSTOMERS, ORDERS

mcp = MCPServer("OrdersNaive")


@mcp.tool()
def list_users() -> list[dict]:
    """List users."""
    return CUSTOMERS


@mcp.tool()
def list_orders(user_id: str) -> list[dict]:
    """List orders."""
    keep = ("id", "order_number", "customer_id", "status", "total_cents", "currency", "created_at", "updated_at", "warehouse", "audit")
    return [{k: o[k] for k in keep} for o in ORDERS if o["customer_id"] == user_id]


@mcp.tool()
def get_order(order_id: str) -> dict[str, Any]:
    """Get order."""
    for order in ORDERS:
        if order["id"] == order_id:
            return order
    raise ValueError("not found")
