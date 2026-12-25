# Module 11: Designing servers that agents use well

Code excerpts extracted from `MCP_Course.docx`. Source paragraph numbers refer to the document XML order.
Block excerpts preserve their line breaks; inline code is listed separately. Fragments and sample output are not guaranteed to run on their own.

## Block excerpts

### Excerpt 01 (source paragraph 1722)

```text
"""Made-up shop data, the same for every run."""
import random
import uuid
from datetime import date, timedelta

CUSTOMER_NAMES = ["Alice Khan", "Bilal Ahmed", "Chen Wei", "Dana Cruz", "Eli Novak", "Fatima Noor"]
PRODUCTS = [("Desk lamp", 2450), ("USB cable", 790), ("Notebook", 520), ("Headphones", 6900), ("Water bottle", 1250), ("Backpack", 4800)]
STATUSES = ["pending", "shipped", "delivered", "cancelled"]
TODAY = date(2026, 12, 1)


def new_id(rng: random.Random) -> str:
    return str(uuid.UUID(int=rng.getrandbits(128), version=4))


def build():
    rng = random.Random(7)
    customers = [{"id": new_id(rng), "name": name, "email": name.lower().replace(" ", ".") + "@example.com", "created_at": "2025-03-14T09:30:00Z",
                  "marketing_opt_in": rng.random() < 0.5, "internal_risk_score": round(rng.random(), 3)} for name in CUSTOMER_NAMES]
    orders = []
    number = 1001
    for customer in customers:
        for _ in range(8):
            placed = TODAY - timedelta(days=rng.randint(0, 120))
            items = []
            for _ in range(rng.randint(1, 4)):
                name, price = rng.choice(PRODUCTS)
                items.append({"sku": new_id(rng), "name": name, "quantity": rng.randint(1, 3), "unit_price_cents": price})
            orders.append({
                "id": new_id(rng), "order_number": f"ORD-{number}", "customer_id": customer["id"], "status": rng.choice(STATUSES),
                "created_at": placed.isoformat() + "T10:15:00Z", "updated_at": placed.isoformat() + "T18:40:00Z", "currency": "USD",
                "items": items, "total_cents": sum(i["quantity"] * i["unit_price_cents"] for i in items),
                "shipping_address": {"line1": "12 Garden Road", "line2": "Block C", "city": "Karachi", "postal_code": "75500", "country": "PK"},
                "billing_address": {"line1": "12 Garden Road", "line2": "Block C", "city": "Karachi", "postal_code": "75500", "country": "PK"},
                "warehouse": {"code": "KHI-02", "bin": f"B{rng.randint(1, 99)}", "picker_id": new_id(rng)},
                "audit": [{"at": placed.isoformat() + "T10:15:01Z", "actor": new_id(rng), "event": "created"},
                          {"at": placed.isoformat() + "T10:16:30Z", "actor": new_id(rng), "event": "payment_captured"},
                          {"at": placed.isoformat() + "T18:40:00Z", "actor": new_id(rng), "event": "packed"}],
            })
            number += 1
    return customers, orders


CUSTOMERS, ORDERS = build()
```

### Excerpt 02 (source paragraph 1724)

```text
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
```

### Excerpt 03 (source paragraph 1726)

```text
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
```

### Excerpt 04 (source paragraph 1736)

```python
import json

import anyio

import orders_designed
import orders_naive
from harness import flatten
from mcp import Client


async def main() -> None:
    async with Client(orders_naive.mcp) as naive:
        users = (await naive.call_tool("list_users", {})).structured_content["result"]
        print("NAIVE list_users, first customer:")
        print(json.dumps(users[0])[:300], "...\n")
        orders = (await naive.call_tool("list_orders", {"user_id": users[0]["id"]})).structured_content["result"]
        print("NAIVE list_orders, first order:")
        print(json.dumps(orders[0])[:300], "...\n")

    async with Client(orders_designed.mcp) as designed:
        for tool, args in [
            ("orders_find", {"customer_name": "Alice Khan", "limit": 3}),
            ("orders_find", {"customer_name": "Alise Khan"}),
            ("orders_get", {"order_number": "ORD-1006"}),
        ]:
            result = await designed.call_tool(tool, args)
            print(f"DESIGNED {tool} {args}  (is_error={result.is_error})")
            print(flatten(result), "\n")


anyio.run(main)
```

### Excerpt 05 (source paragraph 1738)

```bash
uv run python peek.py
```

### Excerpt 06 (source paragraph 1740)

```text
NAIVE list_users, first customer:
{"id": "6513270e-269e-4d37-b2a7-4de452e6b438", "name": "Alice Khan", "email": "alice.khan@example.com", "created_at": "2025-03-14T09:30:00Z", "marketing_opt_in": false, "internal_risk_score": 0.072} ...

NAIVE list_orders, first order:
{"id": "a38fd547-923a-4369-94e3-bf911a61dbe2", "order_number": "ORD-1001", "customer_id": "6513270e-269e-4d37-b2a7-4de452e6b438", "status": "shipped", "total_cents": 1250, "currency": "USD", "created_at": "2026-11-13T10:15:00Z", "updated_at": "2026-11-13T18:40:00Z", "warehouse": {"code": "KHI-02", " ...

DESIGNED orders_find {'customer_name': 'Alice Khan', 'limit': 3}  (is_error=False)
Showing 3 of 8 matching orders, newest first. Narrow the search with status or since, or raise limit (maximum 25).
ORD-1006 | Alice Khan | delivered | 2026-11-24 | 2 items | 40.10 USD
ORD-1003 | Alice Khan | cancelled | 2026-11-23 | 1 item | 5.20 USD
ORD-1001 | Alice Khan | shipped | 2026-11-13 | 1 item | 12.50 USD

Tool 'orders_find' failed: "Error executing tool orders_find: No customer matches 'Alise Khan'. Did you mean: Alice Khan?"
DESIGNED orders_find {'customer_name': 'Alise Khan'}  (is_error=True)
Error executing tool orders_find: No customer matches 'Alise Khan'. Did you mean: Alice Khan?

DESIGNED orders_get {'order_number': 'ORD-1006'}  (is_error=False)
ORD-1006 | Alice Khan | delivered | 2026-11-24 | 2 items | 40.10 USD
  - 1 x Desk lamp at 24.50 USD
  - 3 x Notebook at 5.20 USD
```

### Excerpt 07 (source paragraph 1743)

```text
"""A tiny evaluation harness: run the same questions against two server designs and measure the work."""
import json
import re
from collections.abc import Awaitable, Callable

from mcp import Client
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
        result = await self.client.call_tool(name, arguments)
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
        definitions = len(json.dumps([t.model_dump(mode="json", by_alias=True, exclude_none=True) for t in (await client.list_tools()).tools]))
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
```

### Excerpt 08 (source paragraph 1745)

```bash
uv run python harness.py
```

### Excerpt 09 (source paragraph 1747)

```text
question                                                         design    calls  chars returned  correct
How many of Alice's orders are pending, and what are they worth? naive         2           7,797     True
How many of Alice's orders are pending, and what are they worth? designed      1             247     True
What was in Alice's newest order?                                naive         3           9,227     True
What was in Alice's newest order?                                designed      1             243     True
tool definitions the model must read up front, naive: 1,091 characters
tool definitions the model must read up front, designed: 2,026 characters
```

### Excerpt 10 (source paragraph 1749)

```python
import re

import pytest

import harness
import orders_designed
from harness import flatten
from mcp import Client

UUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
async def client():
    async with Client(orders_designed.mcp) as c:
        yield c


@pytest.mark.anyio
async def test_concise_is_clearly_smaller_than_detailed(client):
    concise = flatten(await client.call_tool("orders_find", {"customer_name": "Alice Khan"}))
    detailed = flatten(await client.call_tool("orders_find", {"customer_name": "Alice Khan", "response_format": "detailed"}))
    assert len(concise) < len(detailed) * 0.6


@pytest.mark.anyio
async def test_a_broad_search_is_cut_short_and_says_how_to_narrow_it(client):
    text = flatten(await client.call_tool("orders_find", {}))
    assert text.startswith("Showing 10 of 48 matching orders")
    assert "Narrow the search with status or since" in text
    assert len([ln for ln in text.splitlines() if ln.startswith("ORD-")]) == 10


@pytest.mark.anyio
async def test_a_misspelt_name_comes_back_with_a_suggestion(client):
    result = await client.call_tool("orders_find", {"customer_name": "Alise Khan"})
    assert result.is_error
    assert "Did you mean: Alice Khan" in flatten(result)


@pytest.mark.anyio
async def test_a_bad_date_comes_back_with_an_example(client):
    result = await client.call_tool("orders_find", {"since": "last week"})
    assert result.is_error
    assert "YYYY-MM-DD" in flatten(result)


@pytest.mark.anyio
async def test_an_unknown_order_number_points_to_the_search_tool(client):
    result = await client.call_tool("orders_get", {"order_number": "1001"})
    assert result.is_error
    assert "orders_find" in flatten(result)


@pytest.mark.anyio
async def test_the_model_is_never_shown_an_internal_identifier(client):
    for fmt in ("concise", "detailed"):
        text = flatten(await client.call_tool("orders_find", {"limit": 25, "response_format": fmt}))
        assert not UUID.search(text)


@pytest.mark.anyio
async def test_every_parameter_and_tool_explains_itself(client):
    for tool in (await client.list_tools()).tools:
        assert tool.description, tool.name
        for name, schema in tool.input_schema["properties"].items():
            assert schema.get("description"), f"{tool.name}.{name} has no description"


@pytest.mark.anyio
@pytest.mark.parametrize("question, expected, naive_plan, designed_plan", harness.TASKS)
async def test_the_designed_server_needs_fewer_calls_and_less_text(question, expected, naive_plan, designed_plan):
    import orders_naive

    naive_answer, naive_calls, _ = await harness.measure(orders_naive.mcp, naive_plan)
    designed_answer, designed_calls, _ = await harness.measure(orders_designed.mcp, designed_plan)
    assert naive_answer == designed_answer == expected
    assert len(designed_calls) < len(naive_calls)
    assert sum(n for _, n in designed_calls) * 10 < sum(n for _, n in naive_calls)
```

### Excerpt 11 (source paragraph 1751)

```bash
uv run pytest -q test_design.py
```

### Excerpt 12 (source paragraph 1753)

```text
.........                                                                [100%]
9 passed in 0.53s
```

### Excerpt 13 (source paragraph 1775)

```text
..F......                                                                [100%]
E       AssertionError: assert 'Did you mean: Alice Khan' in 'Error executing tool orders_find: Error: not found'
...
FAILED test_design.py::test_a_misspelt_name_comes_back_with_a_suggestion - As...
1 failed, 8 passed in 0.48s
```

### Excerpt 14 (source paragraph 1778)

```text
.....F...                                                                [100%]
E           AssertionError: assert not <re.Match object; span=(128, 164), match='9531985d-5d9d-49f8-9818-e811892f902b'>
...
FAILED test_design.py::test_the_model_is_never_shown_an_internal_identifier
1 failed, 8 passed in 0.64s
```

### Excerpt 15 (source paragraph 1781)

```text
......F..                                                                [100%]
E               AssertionError: orders_find.since has no description
...
FAILED test_design.py::test_every_parameter_and_tool_explains_itself - Assert...
1 failed, 8 passed in 0.51s
```

## Inline code

- Source paragraph 1657, span 1: `orders_find`
- Source paragraph 1657, span 2: `list_users`
- Source paragraph 1657, span 3: `list_orders`
- Source paragraph 1658, span 1: `schedule_event`
- Source paragraph 1658, span 2: `list_users`
- Source paragraph 1658, span 3: `list_events`
- Source paragraph 1658, span 4: `create_event`
- Source paragraph 1660, span 1: `orders_find`
- Source paragraph 1660, span 2: `orders_get`
- Source paragraph 1661, span 1: `asana_search`
- Source paragraph 1661, span 2: `jira_search`
- Source paragraph 1663, span 1: `response_format`
- Source paragraph 1666, span 1: `limit`
- Source paragraph 1672, span 1: `customer_name`
- Source paragraph 1673, span 1: `user_id`
- Source paragraph 1673, span 2: `user`
- Source paragraph 1675, span 1: `read_only_hint=True`
- Source paragraph 1675, span 2: `open_world_hint=False`
- Source paragraph 1687, span 1: `isError: true`
- Source paragraph 1691, span 1: `ToolError`
- Source paragraph 1691, span 2: `is_error`
- Source paragraph 1691, span 3: `Error executing tool orders_find:`
- Source paragraph 1693, span 1: `structuredContent`
- Source paragraph 1693, span 2: `outputSchema`
- Source paragraph 1694, span 1: `structured_content`
- Source paragraph 1707, span 1: `defer_loading`
- Source paragraph 1708, span 1: `MAX_MCP_OUTPUT_TOKENS`
- Source paragraph 1720, span 1: `notebook`
- Source paragraph 1721, span 1: `shop_data.py`
- Source paragraph 1723, span 1: `orders_naive.py`
- Source paragraph 1723, span 2: `list_orders`
- Source paragraph 1723, span 3: `user_id`
- Source paragraph 1723, span 4: `list_users`
- Source paragraph 1723, span 5: `get_order`
- Source paragraph 1723, span 6: `not found`
- Source paragraph 1725, span 1: `orders_designed.py`
- Source paragraph 1728, span 1: `orders_find`
- Source paragraph 1729, span 1: `orders_get`
- Source paragraph 1730, span 1: `Status`
- Source paragraph 1730, span 2: `Literal`
- Source paragraph 1731, span 1: `limit`
- Source paragraph 1732, span 1: `response_format`
- Source paragraph 1732, span 2: `40.10 USD`
- Source paragraph 1733, span 1: `resolve_customer`
- Source paragraph 1733, span 2: `ToolError`
- Source paragraph 1733, span 3: `difflib.get_close_matches`
- Source paragraph 1734, span 1: `READ_ONLY`
- Source paragraph 1734, span 2: `ToolAnnotations`
- Source paragraph 1734, span 3: `read_only_hint=True`
- Source paragraph 1734, span 4: `open_world_hint=False`
- Source paragraph 1735, span 1: `peek.py`
- Source paragraph 1737, span 1: `flatten`
- Source paragraph 1737, span 2: `harness.py`
- Source paragraph 1741, span 1: `Tool 'orders_find' failed`
- Source paragraph 1741, span 2: `DESIGNED`
- Source paragraph 1742, span 1: `harness.py`
- Source paragraph 1742, span 2: `Metered`
- Source paragraph 1742, span 3: `naive_pending`
- Source paragraph 1742, span 4: `naive_newest`
- Source paragraph 1742, span 5: `designed_pending`
- Source paragraph 1742, span 6: `designed_newest`
- Source paragraph 1742, span 7: `measure`
- Source paragraph 1748, span 1: `test_design.py`
- Source paragraph 1757, span 1: `test_concise_is_clearly_smaller_than_detailed`
- Source paragraph 1759, span 1: `test_a_broad_search_is_cut_short_and_says_how_to_narrow_it`
- Source paragraph 1761, span 1: `test_a_misspelt_name_comes_back_with_a_suggestion`
- Source paragraph 1763, span 1: `test_a_bad_date_comes_back_with_an_example`
- Source paragraph 1765, span 1: `test_an_unknown_order_number_points_to_the_search_tool`
- Source paragraph 1767, span 1: `test_the_model_is_never_shown_an_internal_identifier`
- Source paragraph 1769, span 1: `test_every_parameter_and_tool_explains_itself`
- Source paragraph 1771, span 1: `test_the_designed_server_needs_fewer_calls_and_less_text`
- Source paragraph 1773, span 1: `READ_ONLY`
- Source paragraph 1774, span 1: `resolve_customer`
- Source paragraph 1774, span 2: `raise ToolError(f"No customer matches '{text}'.{hint}")`
- Source paragraph 1774, span 3: `raise ToolError("Error: not found")`
- Source paragraph 1774, span 4: `uv run pytest -q test_design.py`
- Source paragraph 1777, span 1: `line()`
- Source paragraph 1777, span 2: `{NAME_OF[order['customer_id']]}`
- Source paragraph 1777, span 3: `{order['customer_id']}`
- Source paragraph 1779, span 1: `ORD-1029 | 90c192cf-d3ac-44af-8f21-ddb66cad4a26 | pending | 2026-10-07 | 3 items | 155.50 USD`
- Source paragraph 1780, span 1: `orders_find`
- Source paragraph 1780, span 2: `since`
- Source paragraph 1780, span 3: `since: str | None = None,`
- Source paragraph 1782, span 1: `since`
- Source paragraph 1782, span 2: `uv run pytest -q`
- Source paragraph 1786, span 1: `list_orders`
- Source paragraph 1791, span 1: `usage`
- Source paragraph 1793, span 1: `Metered`
- Source paragraph 1793, span 2: `Metered(client)`
- Source paragraph 1793, span 3: `run_agent`
- Source paragraph 1793, span 4: `client`
- Source paragraph 1795, span 1: `GET /users`
- Source paragraph 1795, span 2: `GET /users/{id}/orders`
- Source paragraph 1795, span 3: `GET /orders/{id}`
- Source paragraph 1796, span 1: `Alice Khan`
- Source paragraph 1798, span 1: `No customer matches 'Alise Khan'`
- Source paragraph 1804, span 1: `orders_find`
- Source paragraph 1805, span 1: `orders_get`
- Source paragraph 1807, span 1: `isError: true`
- Source paragraph 1811, span 1: `Metered`
- Source paragraph 1812, span 1: `Metered`
