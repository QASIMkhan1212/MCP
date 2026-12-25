# Module 4: FastMCP elicitation examples

These examples use FastMCP 4.2's modern multi-round-trip elicitation API. The course explains the protocol and the reason the legacy resolver snippets do not apply to FastMCP 4.

## Checkout server

```python
from fastmcp import Context, FastMCP
from fastmcp.exceptions import ToolError
from mcp.types import ElicitRequest, ElicitRequestFormParams, ElicitResult, InputRequiredResult
from pydantic import BaseModel, Field

mcp = FastMCP("Checkout", version="0.1.0")
PRICES = {"BK-001": 9.99, "BK-002": 8.99, "BK-003": 10.99}


class Confirmation(BaseModel):
    ok: bool = Field(description="Place this order?")


@mcp.tool
def place_order(skus: list[str], ctx: Context) -> str | InputRequiredResult:
    """Place an order, asking before spending more than $15."""
    if any(sku not in PRICES for sku in skus):
        raise ToolError("Unknown SKU. Choose one of the listed books.")
    total = round(sum(PRICES[sku] for sku in skus), 2)
    if total <= 15:
        return f"Order placed for {len(skus)} book(s)."

    answer = (ctx.input_responses or {}).get("confirmation")
    if answer is None:
        return InputRequiredResult(
            inputRequests={
                "confirmation": ElicitRequest(
                    params=ElicitRequestFormParams(
                        message=f"The total is ${total:.2f}. Place the order?",
                        requestedSchema=Confirmation.model_json_schema(),
                    )
                )
            },
            requestState=str(total),
        )
    if not isinstance(answer, ElicitResult):
        raise ToolError("The confirmation response was missing or invalid.")
    if answer.action == "accept" and answer.content and answer.content.get("ok") is True:
        return f"Order placed for {len(skus)} book(s)."
    if answer.action == "cancel":
        return "Order not placed: confirmation was cancelled."
    return "Order not placed: confirmation was declined."


if __name__ == "__main__":
    mcp.run()
```

## FastMCP client

```python
import anyio

from fastmcp import Client
from checkout_server import mcp


async def confirm_yes(message, response_type, params, context):
    print("The server asks:", message)
    return {"ok": True}


async def main() -> None:
    async with Client(mcp, elicitation_handler=confirm_yes) as client:
        result = await client.call_tool("place_order", {"skus": ["BK-001", "BK-003"]})
        print(result.content[0].text)


anyio.run(main)
```

For this input, the client handles the question and retry automatically; the output is `Order placed for 2 book(s).` The course's [Module 4 lab](../../course.md#lab-4-a-checkout-that-asks-before-spending) includes the explanation and safety notes.
