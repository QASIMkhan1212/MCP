"""Design B: tools shaped around what an agent is trying to do."""
import difflib
from datetime import date
from typing import Annotated, Literal

from pydantic import Field

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations

from shop_data import CUSTOMERS, ORDERS

mcp = MCPServer("Orders")
READ_ONLY = ToolAnnotations(read_only_hint=True, open_world_hint=False)
NAME_OF = {c["id"]: c["name"] for c in CUSTOMERS}
Status = Literal["pending", "shipped", "delivered", "cancelled"]


def money(cents: int) -> str:
    return f"{cents / 100:.2f} USD"


def resolve_customer(text: str) -> str:
    """Turn a typed name into a customer id, or explain how to fix the name."""
    names = list(NAME_OF.values())
    exact = [i for i, n in NAME_OF.items() if text.lower() in n.lower()]
    if len(exact) == 1:
        return exact[0]
    if len(exact) > 1:
        raise ToolError(f"'{text}' matches several customers: {', '.join(NAME_OF[i] for i in exact)}. Use the full name.")
    close = difflib.get_close_matches(text, names, n=3, cutoff=0.5)
    hint = f" Did you mean: {', '.join(close)}?" if close else f" Known customers: {', '.join(names)}."
    raise ToolError(f"No customer matches '{text}'.{hint}")


def line(order: dict) -> str:
    count = len(order["items"])
    noun = "item" if count == 1 else "items"
    return f"{order['order_number']} | {NAME_OF[order['customer_id']]} | {order['status']} | {order['created_at'][:10]} | {count} {noun} | {money(order['total_cents'])}"


def detail(order: dict) -> str:
    items = "\n".join(f"  - {i['quantity']} x {i['name']} at {money(i['unit_price_cents'])}" for i in order["items"])
    return f"{line(order)}\n{items}"


@mcp.tool(name="orders_find", annotations=READ_ONLY)
def orders_find(
    customer_name: Annotated[str | None, Field(description="Customer name, for example 'Alice Khan'. A partial name is fine if it is unique.")] = None,
    status: Annotated[Status | None, Field(description="Only orders in this status.")] = None,
    since: Annotated[str | None, Field(description="Only orders placed on or after this date, written YYYY-MM-DD.")] = None,
    limit: Annotated[int, Field(ge=1, le=25, description="Most orders to return. Newest come first.")] = 10,
    response_format: Annotated[Literal["concise", "detailed"], Field(description="'concise' gives one line per order. 'detailed' adds the items. Use concise unless you need the items.")] = "concise",
) -> str:
    """Find orders by customer name, status and start date, newest first. Use this for any question about who ordered what and when."""
    wanted = ORDERS
    if customer_name:
        wanted = [o for o in wanted if o["customer_id"] == resolve_customer(customer_name)]
    if status:
        wanted = [o for o in wanted if o["status"] == status]
    if since:
        try:
            start = date.fromisoformat(since).isoformat()
        except ValueError:
            raise ToolError(f"'{since}' is not a date. Write it as YYYY-MM-DD, for example 2026-11-01.") from None
        wanted = [o for o in wanted if o["created_at"][:10] >= start]
    wanted = sorted(wanted, key=lambda o: o["created_at"], reverse=True)
    shown = wanted[:limit]
    render = detail if response_format == "detailed" else line
    text = "\n".join(render(o) for o in shown) or "No orders match."
    summary = f"Showing {len(shown)} of {len(wanted)} matching orders, newest first."
    if len(wanted) > len(shown):
        summary += " Narrow the search with status or since, or raise limit (maximum 25)."
    return f"{summary}\n{text}"


@mcp.tool(name="orders_get", annotations=READ_ONLY)
def orders_get(order_number: Annotated[str, Field(description="An order number such as ORD-1001.")]) -> str:
    """Show one order with its items. Use orders_find first if you do not know the order number."""
    for order in ORDERS:
        if order["order_number"].lower() == order_number.lower():
            return detail(order)
    raise ToolError(f"No order numbered '{order_number}'. Order numbers look like ORD-1001. Use orders_find to search.")
