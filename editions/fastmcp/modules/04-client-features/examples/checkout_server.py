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

    responses = ctx.input_responses or {}
    answer = responses.get("confirmation")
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
