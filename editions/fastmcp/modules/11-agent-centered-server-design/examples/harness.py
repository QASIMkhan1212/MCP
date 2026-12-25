"""A tiny evaluation harness: run the same questions against two server designs and measure the work."""
import json
import re
from collections.abc import Awaitable, Callable

from fastmcp import Client
from mcp.types import CallToolResult, TextContent

import orders_designed
import orders_naive
from shop_data import CUSTOMERS, ORDERS

ALICE = next(c for c in CUSTOMERS if c["name"] == "Alice Khan")
ALICE_ORDERS = sorted((o for o in ORDERS if o["customer_id"] == ALICE["id"]), key=lambda o: o["created_at"], reverse=True)

# The right answers, worked out straight from the data.
PENDING = [o for o in ALICE_ORDERS if o["status"] == "pending"]
EXPECTED_PENDING = (len(PENDING), sum(o["total_cents"] for o in PENDING))
NEWEST = ALICE_ORDERS[0]
EXPECTED_NEWEST = (NEWEST["order_number"], sorted((i["name"], i["quantity"]) for i in NEWEST["items"]))


def flatten(result: CallToolResult) -> str:
    return "\n".join(b.text for b in result.content if isinstance(b, TextContent))


class Metered:
    """Wraps a Client. Records every tool call and how many characters of text came back."""

    def __init__(self, client: Client) -> None:
        self.client = client
        self.calls: list[tuple[str, int]] = []

    async def list_tools(self):
        return await self.client.list_tools()

    async def call_tool(self, name, arguments):
        result = await self.client.call_tool(name, arguments, raise_on_error=False)
        self.calls.append((name, len(flatten(result))))
        return result


# What a sensible agent would do with each design. These plans are written by hand, not chosen by a model.
async def naive_pending(c: Metered):
    users = (await c.call_tool("list_users", {})).structured_content["result"]
    alice = next(u["id"] for u in users if u["name"] == "Alice Khan")
    orders = (await c.call_tool("list_orders", {"user_id": alice})).structured_content["result"]
    pending = [o for o in orders if o["status"] == "pending"]
    return len(pending), sum(o["total_cents"] for o in pending)


async def naive_newest(c: Metered):
    users = (await c.call_tool("list_users", {})).structured_content["result"]
    alice = next(u["id"] for u in users if u["name"] == "Alice Khan")
    orders = (await c.call_tool("list_orders", {"user_id": alice})).structured_content["result"]
    newest = max(orders, key=lambda o: o["created_at"])
    order = (await c.call_tool("get_order", {"order_id": newest["id"]})).structured_content
    return order["order_number"], sorted((i["name"], i["quantity"]) for i in order["items"])


async def designed_pending(c: Metered):
    text = flatten(await c.call_tool("orders_find", {"customer_name": "Alice Khan", "status": "pending", "limit": 25}))
    rows = [ln for ln in text.splitlines() if ln.startswith("ORD-")]
    return len(rows), sum(round(float(ln.rsplit("|", 1)[1].split()[0]) * 100) for ln in rows)


async def designed_newest(c: Metered):
    text = flatten(await c.call_tool("orders_find", {"customer_name": "Alice Khan", "limit": 1, "response_format": "detailed"}))
    lines = text.splitlines()
    number = next(ln.split(" | ")[0] for ln in lines if ln.startswith("ORD-"))
    items = [re.match(r"\s+- (\d+) x (.+) at ", ln).groups() for ln in lines if ln.startswith("  - ")]
    return number, sorted((name, int(qty)) for qty, name in items)


TASKS = [
    ("How many of Alice's orders are pending, and what are they worth?", EXPECTED_PENDING, naive_pending, designed_pending),
    ("What was in Alice's newest order?", EXPECTED_NEWEST, naive_newest, designed_newest),
]


async def measure(server, plan: Callable[[Metered], Awaitable]):
    async with Client(server) as client:
        metered = Metered(client)
        answer = await plan(metered)
        definitions = len(json.dumps([t.model_dump(mode="json", by_alias=True, exclude_none=True) for t in await client.list_tools()]))
    return answer, metered.calls, definitions


async def main() -> None:
    print(f"{'question':64} {'design':9} {'calls':>5} {'chars returned':>15} {'correct':>8}")
    for question, expected, naive_plan, designed_plan in TASKS:
        for label, server, plan in (("naive", orders_naive.mcp, naive_plan), ("designed", orders_designed.mcp, designed_plan)):
            answer, calls, _ = await measure(server, plan)
            print(f"{question:64} {label:9} {len(calls):>5} {sum(n for _, n in calls):>15,} {str(answer == expected):>8}")
    for label, server in (("naive", orders_naive.mcp), ("designed", orders_designed.mcp)):
        _, _, definitions = await measure(server, lambda c: c.list_tools())
        print(f"tool definitions the model must read up front, {label}: {definitions:,} characters")


if __name__ == "__main__":
    import anyio

    anyio.run(main)
