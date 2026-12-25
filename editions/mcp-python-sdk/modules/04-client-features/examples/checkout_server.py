from typing import Annotated, Literal

from pydantic import BaseModel, Field

from mcp.server import MCPServer
from mcp.server.mcpserver import (
    AcceptedElicitation,
    CancelledElicitation,
    DeclinedElicitation,
    Elicit,
    ElicitationResult,
    Resolve,
)

mcp = MCPServer("Checkout", version="0.1.0")

PRICES = {"BK-001": 9.99, "BK-002": 8.99, "BK-003": 10.99}
LIMIT = 15.00
Sku = Literal["BK-001", "BK-002", "BK-003"]


class Confirm(BaseModel):
    ok: bool = Field(description="Place this order?")


async def confirm_order(skus: list[Sku]) -> Confirm | Elicit[Confirm]:
    """Resolver: only ask when the order is expensive."""
    total = round(sum(PRICES[s] for s in skus), 2)
    if total <= LIMIT:
        return Confirm(ok=True)
    return Elicit(f"The total is ${total:.2f}. Place the order?", Confirm)


@mcp.tool()
async def place_order(
    skus: list[Sku],
    confirm: Annotated[ElicitationResult[Confirm], Resolve(confirm_order)],
) -> str:
    """Place an order for the given SKUs. Asks the user first when the total is over $15."""
    match confirm:
        case AcceptedElicitation(data=Confirm(ok=True)):
            return f"Order placed for {len(skus)} book(s)."
        case AcceptedElicitation():
            return "Order not placed: you chose not to."
        case DeclinedElicitation():
            return "Order not placed: the user declined."
        case CancelledElicitation():
            return "Order not placed: the user dismissed the question."


if __name__ == "__main__":
    mcp.run()
