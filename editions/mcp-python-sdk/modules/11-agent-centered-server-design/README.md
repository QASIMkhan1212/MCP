# Module 11: Designing servers that agents use well

*MCP Python SDK 2.x edition · Module 11 of 13*

Module 7 gave you a server that works, and Module 8 put a model in front of it. A server can pass every test and still be hard for a model to use. The model has to choose the right tool from a name and a sentence, fill in arguments from a short description, and then read the whole result inside a limited context window. Anthropic's engineers describe a tool as a contract between deterministic software and a non-deterministic agent. This module is about writing that contract for the reader who will actually use it.

The lab builds the same small shop server twice. One version wraps a web API the way most people first would. The other is shaped around what an agent is trying to do. You look at what each one returns, measure both on the same two questions, pin the better design with nine tests, and then break three design decisions on purpose to watch the tests catch them. No API key is needed.

### Goals

By the end of this module you can:

- explain why a tool for a model is not the same thing as an API endpoint;
- apply seven design rules: task-shaped tools, clear names, results written for reading, budgeted results, errors that teach, descriptions written for a new colleague, and honest annotations;
- estimate what a design costs in context, for tool definitions and for results, and say what a host such as Claude Code does about each;
- write tests that pin down a design decision, and a small harness that compares two designs on the same tasks;
- describe how to evaluate a server with real model runs, and say what a hand-written harness cannot tell you.

### What changes when the caller is a model

Most API design assumes a programmer on the other side. The programmer reads the documentation once, writes code that copes with any size of response, and branches on error codes. A model is a different kind of reader.

|  | A program calling an API | A model calling a tool |
| --- | --- | --- |
| How it learns what exists | The developer reads the docs once | It reads tool names, descriptions and schemas as part of its input |
| Choosing a tool | Fixed in the code | A judgement made from names and descriptions, among every tool it can see |
| Identifiers | Free to carry around | Long random strings it must read and copy without a typo |
| Large responses | Held in memory and filtered by code | Every character is read by the model and stays in the conversation |
| Errors | Status codes, handled by branches written in advance | Text the model reads, reasons about and acts on |

Two consequences run through the rest of the module. First, a model can learn about your server only through what the server shows it, so the words in names, descriptions and error messages are part of the interface. Second, everything the server returns costs context, so the best result is the smallest one that still lets the model take its next step.

### Seven design rules

These rules combine the MCP specification with Anthropic's engineering article on writing tools for agents (both are in Sources). Each one shows up as a decision in the lab.

| Rule | What it looks like | Why |
| --- | --- | --- |
| 1. Build for the task, not the endpoint | One `orders_find` that takes a customer name, a status and a date, instead of `list_users`, then `list_orders`, then filtering in the model's head | Every extra call is another chance to go wrong and another result in the context. Anthropic's example is one `schedule_event` tool that checks availability and books the slot, in place of `list_users`, `list_events` and `create_event` |
| 2. Give each tool one clear purpose and a name that groups | `orders_find` and `orders_get` share a prefix and do not overlap | A shared prefix, such as `asana_search` and `jira_search`, helps a model choose when many tools are loaded. Anthropic found that prefix versus suffix naming changes results and varies by model, so it advises testing your own. The spec says names should be 1 to 128 characters from letters, digits, underscore, hyphen and dot, and unique within a server |
| 3. Return what the model needs, in words | One line per order with the customer's name and the status, never a UUID. A `response_format` parameter: concise by default, detailed on request | Anthropic reports that replacing opaque identifiers with meaningful names significantly improves retrieval precision by reducing hallucinations. In its Slack example the concise format used 72 tokens where the detailed one used 206 |
| 4. Budget the result | A default `limit`, a hard maximum, and a first line that says how many were shown, how many matched and how to narrow the search | A model told 'Showing 10 of 48 matching orders. Narrow the search with status or since' knows what to do next. A model handed 48 rows reads all 48 |
| 5. Write errors that teach | No customer matches 'Alise Khan'. Did you mean: Alice Khan? | A tool execution error is read by the model, which can correct itself and try again. Say what was wrong, show what a valid input looks like, and say where to go next |
| 6. Describe the tool to a new colleague | A sentence on what the tool is for, a pointer to its sibling, and a description with an example on every parameter. Parameter names that say what they hold, such as `customer_name` | The model has nothing else to go on. Anthropic advises `user_id` over a bare `user`, and gives an example where Claude kept adding the year 2025 to web search queries until the tool description was rewritten |
| 7. Be honest in annotations | `read_only_hint=True` and `open_world_hint=False` on tools that only read this server's own data | Hosts may use hints to decide when to ask the user. The spec says clients must treat annotations as untrusted unless they come from a trusted server, so a hint is a promise from a server you chose to trust, not a guarantee. Mark destructive tools honestly: Module 8's approval step relied on it |

### Two kinds of error

The specification separates the errors a tool call can produce into two kinds, and the difference matters for rule 5.

|  | Protocol error | Tool execution error |
| --- | --- | --- |
| What it means | The request itself is broken, in a way the model is unlikely to fix: an unknown tool, a malformed request, a server error | The tool ran, or tried to, and something went wrong that the model can act on: an API failure, invalid input such as a date in the wrong format or a value out of range, a business rule |
| How it travels | A standard JSON-RPC error, for example code -32602 with the message 'Unknown tool: invalid_tool_name' | A normal result with `isError: true` and text explaining the problem |
| What clients should do | They may pass it to the model, though recovery is less likely | They should pass it to the model so it can correct itself |

In the lab, raising `ToolError` is how you produce a tool execution error. The SDK turns the exception into a result with `is_error` true and puts `Error executing tool orders_find:` in front of your message, and you will see that text in Step 4. Every error in Design B has the same shape: what was wrong, what a valid input looks like, where to go next. Keep it short. Claude Code cuts an error longer than about 11,000 characters down to its first 5,000 and last 5,000.

### Text for models, structure for programs

A tool result is a list of content items: text, images, audio, links to resources, or whole embedded resources. A result can also carry `structuredContent`, JSON that an optional `outputSchema` describes. If a tool declares an output schema, the server must return results that conform to it and clients should validate them. For backwards compatibility, a tool that returns structured content should also put the serialized JSON in a text block.

Choose by reader. When the reader is a model and the answer is short, return text, as Design B does. When a program will consume the result, return structured content, which is what Design A's tools do (the SDK returns structured content for their return types, and the harness reads it from `structured_content`). When the result is large and the model may not need all of it, a tool may return a link to a resource instead. Whether a host fetches linked resources by itself is up to the host.

### What your design costs in context

Two things use up the model's context. **Definitions** are the names, descriptions and schemas of the tools it can see, and they are paid on every request. **Results** are what each call returns, paid when the call happens and again on every later turn while the result stays in the conversation. Hosts now manage both, which tells you what they expect from servers.

|  | Tool definitions | Tool results |
| --- | --- | --- |
| When it is paid | Every request, before the model reads the question | On each call, and again on later turns |
| What you control | How many tools you expose, how long the descriptions are, how big the schemas are | Defaults, limits, concise formats, the truncation message |
| What hosts do | Defer them. Claude Code, by default, loads only tool names and server instructions at the start and finds the rest on demand with a search tool. The Claude API offers the same idea with `defer_loading` and a tool search tool | Cap them. Claude Code warns above 10,000 tokens, allows 25,000 by default (`MAX_MCP_OUTPUT_TOKENS`), and saves a text result longer than 50,000 characters to a file, giving the model the file path instead |

The numbers make the point. Anthropic's tool search documentation says a typical multi-server setup (GitHub, Slack, Sentry, Grafana and Splunk) can use about 55,000 tokens on definitions before the model does any work, that tool search typically cuts that by more than 85 percent, and that the model's ability to pick the right tool degrades once more than 30 to 50 are available. Claude Code's documentation adds limits that matter to server authors. It cuts server instructions and the descriptions of tools that load upfront at 4,096 characters, and the descriptions of tools found through search at 16,384, and the model sees only the text before the cut. Its advice is to keep descriptions concise, put the critical details first, and put the words someone would search for near the start. With tool search on, the server instructions matter more: use them to say what kinds of task your tools handle and when the model should look for them. Other hosts behave differently, so read your host's documentation.

There is a bigger step for workflows where even good results add up. In a second article, Anthropic describes presenting MCP servers to an agent as a code API: the tools become files the agent reads on demand, and the agent writes code that calls them inside a sandbox, so intermediate data stays in the sandbox and never passes through the model. In its worked example, a workflow that cost about 150,000 tokens came down to about 2,000, a saving of 98.7 percent. The price is a secure execution environment, with sandboxing, resource limits and monitoring for code the agent wrote. That is a choice for whoever builds the agent or host, not a switch a server author flips, but it explains why well-organised tools and compact results stay valuable.

### Evaluate with real tasks

Rules give you a start, and evaluation tells you whether they worked. Anthropic's article describes a loop you can adopt as it is.

**Step 1:** build a quick prototype and connect it to a client so you can try it.

**Step 2:** write evaluation tasks that look like real requests and have a checkable answer. Realistic, multi-step tasks find more problems than toy ones.

**Step 3:** run each task with a real model, in a loop like the one from Module 8, and record accuracy, total runtime, the number of tool calls, token use and tool errors.

**Step 4:** read the transcripts, not only the scores. Where the model was confused, or called a tool it did not need, is where a name, a description or a result needs work. Anthropic also suggests letting Claude read the transcripts and propose changes.

**Step 5:** change the tools and run again, and keep some tasks held out so you are not just tuning to your own test.

The lab below is a miniature of Step 3 with no model in it: the same two questions, run against two designs, with the work counted.

### Lab 11: One shop, two designs

Everything here runs offline on mcp 2.3.0 with Python 3.13, using the in-memory client from Module 7. Work in the `notebook` project from Lab 7, which already has pytest, and save the files next to each other. Your numbers may differ a little from mine on another Python version, because the standard library does not promise the same random sequence across versions. The pattern will not change.

**Step 1: Make the shop data.** Save this as `shop_data.py`. It builds six customers and 48 orders from a fixed random seed, so every run sees the same shop. The orders carry the clutter real ones do: UUID identifiers, two addresses, a warehouse bin and an audit trail. Endpoint wrappers tend to hand all of it to the model.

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

**Step 2: Design A, the endpoint wrapper.** Save this as `orders_naive.py`. Each tool is one API endpoint, wrapped the way a first attempt would wrap it. Nothing in it is a bug. It is what you get when each endpoint becomes a tool one for one: the descriptions say nothing the names do not, `list_orders` needs an opaque `user_id` that only `list_users` can supply, every result is the raw record, and `get_order` fails with `not found`, which tells the model nothing about what to do next.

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

**Step 3: Design B, the task-shaped server.** Save this as `orders_designed.py`. It offers the same data through two tools, built from the seven rules.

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

What to notice in Design B:

- One search tool and one fetch tool, not three endpoint tools (rule 1). `orders_find` takes the words people use: a name, a status, a date.
- The names share a prefix, and each docstring says when to use the tool and, for `orders_get`, which tool to try first (rules 2 and 6).
- `Status` is a `Literal`, so the schema lists the four allowed values and the model does not have to guess them (rule 6).
- `limit` has a default of 10 and a maximum of 25, and the result starts with 'Showing N of M' and says how to narrow (rule 4).
- `response_format` lets the model choose concise or detailed. Rows hold names, dates and money written as `40.10 USD`, never UUIDs or cents (rule 3).
- `resolve_customer` accepts a partial name when it is unique, and otherwise raises a `ToolError` that says what is wrong and what to do. `difflib.get_close_matches`, from the standard library, supplies the 'Did you mean' suggestion (rule 5).
- Both tools carry `READ_ONLY`, a `ToolAnnotations` with `read_only_hint=True` and `open_world_hint=False` (rule 7).

**Step 4: Look at what the model would read.** Save this as `peek.py`. It prints the start of two Design A results and three Design B results, one of them an error.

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

It imports `flatten` from `harness.py`, which you save in Step 5, so create that file first, then run:

```bash
uv run python peek.py
```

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

Read it as the model would. From Design A it gets an email address, a marketing flag and an internal risk score for a customer, then a warehouse and an audit trail for an order, and it has to dig Alice's UUID out of the first result before it can ask for the second. From Design B it gets lines it could read aloud. The error names the problem and offers the fix. The line that starts `Tool 'orders_find' failed` is the SDK logging the error on the server side. The line after the next `DESIGNED` header is what the model receives.

**Step 5: Measure both designs.** Save this as `harness.py`. It has four parts. The expected answers are worked out straight from the data, not from either server. `Metered` wraps a client and records each tool call and how many characters of text came back. The four plans, `naive_pending`, `naive_newest`, `designed_pending` and `designed_newest`, are the calls a sensible agent would make with each design, written by hand. `measure` runs a plan against a server and also counts the characters in the tool definitions the model would have to read.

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

Run it:

```bash
uv run python harness.py
```

```text
question                                                         design    calls  chars returned  correct
How many of Alice's orders are pending, and what are they worth? naive         2           7,797     True
How many of Alice's orders are pending, and what are they worth? designed      1             247     True
What was in Alice's newest order?                                naive         3           9,227     True
What was in Alice's newest order?                                designed      1             243     True
tool definitions the model must read up front, naive: 1,091 characters
tool definitions the model must read up front, designed: 2,026 characters
```

**Step 6: Pin the design with tests.** Save this as `test_design.py` and run it. Each test turns one of the rules into something that fails when someone breaks it.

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

```bash
uv run pytest -q test_design.py
```

```text
.........                                                                [100%]
9 passed in 0.53s
```

The nine tests, and the rule each one pins:

| Test | Rule |
| --- | --- |
| `test_concise_is_clearly_smaller_than_detailed` | 3: the cheap format is the default and really is cheaper |
| `test_a_broad_search_is_cut_short_and_says_how_to_narrow_it` | 4: budget the result and say how to narrow it |
| `test_a_misspelt_name_comes_back_with_a_suggestion` | 5: errors that teach |
| `test_a_bad_date_comes_back_with_an_example` | 5: the error shows a valid input |
| `test_an_unknown_order_number_points_to_the_search_tool` | 5 and 2: the error names the sibling tool |
| `test_the_model_is_never_shown_an_internal_identifier` | 3: words, not UUIDs |
| `test_every_parameter_and_tool_explains_itself` | 6: descriptions on every tool and parameter |
| `test_the_designed_server_needs_fewer_calls_and_less_text` (two cases) | 1: task-shaped tools, with both designs required to give the right answer |

Rule 7 is in the code (`READ_ONLY`) but has no test here. A test that checks the annotations on each listed tool would pin it.

**Experiment 1: a generic error.** In `resolve_customer`, replace the last line, `raise ToolError(f"No customer matches '{text}'.{hint}")`, with `raise ToolError("Error: not found")`. Run `uv run pytest -q test_design.py`. One test fails. The output below is trimmed, because pytest also prints the code around the failure, and your timings will differ. The message shows what the model would now be told:

```text
..F......                                                                [100%]
E       AssertionError: assert 'Did you mean: Alice Khan' in 'Error executing tool orders_find: Error: not found'
...
FAILED test_design.py::test_a_misspelt_name_comes_back_with_a_suggestion - As...
1 failed, 8 passed in 0.48s
```

That message is true and useless. It does not say what was not found, or what to try. Put the line back before the next experiment.

**Experiment 2: an identifier slips in.** In `line()`, replace `{NAME_OF[order['customer_id']]}` with `{order['customer_id']}`. It is an easy mistake, because the id is what the data holds. Run the tests again:

```text
.....F...                                                                [100%]
E           AssertionError: assert not <re.Match object; span=(128, 164), match='9531985d-5d9d-49f8-9818-e811892f902b'>
...
FAILED test_design.py::test_the_model_is_never_shown_an_internal_identifier
1 failed, 8 passed in 0.64s
```

The failure message prints the text the tool returned, so look in it for a row like `ORD-1029 | 90c192cf-d3ac-44af-8f21-ddb66cad4a26 | pending | 2026-10-07 | 3 items | 155.50 USD`, with an id where the customer's name used to be. Your UUIDs may differ from mine. Notice that the comparison with Design A still passes, because both answers are still right and the result is still far smaller. Only the test written for the rule caught it. Undo the change.

**Experiment 3: a missing description.** In `orders_find`, replace the whole annotation of `since` with a bare type, so the line reads `since: str | None = None,`. Run the tests again:

```text
......F..                                                                [100%]
E               AssertionError: orders_find.since has no description
...
FAILED test_design.py::test_every_parameter_and_tool_explains_itself - Assert...
1 failed, 8 passed in 0.51s
```

Without the description, the model sees a parameter named `since` that takes a string or nothing, with no hint that it wants a date or what format. Undo the change, and run `uv run pytest -q` once more to confirm that all the tests in the project pass.

**Read the output against the module.**

- **Calls.** Design A needed two calls for the first question and three for the second, because each question names a person and its tools want an id. Design B needed one call each. That is rule 1.
- **Characters returned.** 7,797 against 247 for the first question, and 9,227 against 243 for the second: about 32 and 38 times less text for the same correct answer. In my run the three Design A calls returned 1,269, 6,528 and 1,430 characters, and the answers needed a name and a status out of them. That is rules 3 and 4.
- **Definitions.** Design B's definitions are about twice the size of Design A's, 2,026 characters against 1,091, because every parameter now explains itself. That cost is paid on every request, whether or not the tool is used. Here the saving in results dwarfs it: the `list_orders` result alone, at 6,528 characters, is more than three times the size of all of Design B's definitions. With dozens of tools the arithmetic changes, which is why hosts defer definitions and why rule 1 asks for fewer, task-shaped tools.
- **Correct.** Every row says True. Both designs answer both questions correctly. The difference is the work each one demands, not the answer.
- **What a harness cannot see.** In Experiment 2 the harness comparison kept passing while a design rule was broken. A harness that measures outcomes cannot see a rule being broken. A test that reads what the model reads can. You need both.

**What this lab does not show.**

- The plans are written by hand. They show the least work each design demands, not what a model would do. A real model might make extra calls, mistype an id, or write a better query than I scripted.
- Characters are a rough stand-in for tokens. A real evaluation reads token counts from the `usage` field the API returns with each response.
- Two questions, one dataset, one author. An evaluation worth trusting uses many realistic tasks, including some you did not write while looking at your own server, and holds some back.
- No model ran. I had no API key in this environment. `Metered` has the two methods the Module 8 loop calls on a client, so you can pass `Metered(client)` to `run_agent` in place of `client` and record a real model's calls and result sizes while it works. I checked that wrapper only against the scripted model from Module 8.

### Check yourself

1. A teammate says: our API already has `GET /users`, `GET /users/{id}/orders` and `GET /orders/{id}`, so we will expose those three as tools. Give two reasons that is a weak design for a model, and say what you would build instead.
1. Why does Design B return `Alice Khan` instead of her customer UUID, even though the data has both?
1. A search matches 48 rows. What should the tool return, and what should it tell the model about the rest?
1. Should `No customer matches 'Alise Khan'` be a protocol error or a tool execution error? What does the spec say a client should do with it?
1. Design B's tool definitions are about twice as large as Design A's, yet the lab calls it the better design. Explain.
1. What does Claude Code do by default with MCP tool definitions, and what does that mean for how you write the first lines of a tool description?
1. In Experiment 2 a design rule is broken, yet the comparison test with Design A still passes. What does that tell you about what a harness can and cannot catch?
1. The lab's plans are written by hand. Name two things a real evaluation would measure that the lab does not, and say how you would run one with the tools from Module 8.

Answers (cover them while you work):

1. Each endpoint becomes a step the model has to chain, so a question about a person needs a lookup, then a list, then perhaps a fetch. That means more calls, more places to go wrong, and every intermediate result sitting in the context. The endpoints also return every field, including ones the model never needs. Build one task-shaped tool, such as `orders_find`, that takes a name, a status and a date and returns a short, readable answer (rules 1 and 3).
1. A name is something the model can read, reason about and say back to the user. A UUID is a long random string it has to copy exactly. Anthropic reports that replacing opaque identifiers with meaningful names improves retrieval precision by reducing hallucinations. When a follow-up call needs a handle, accept one a person would recognise, as `orders_get` takes an order number (rule 3).
1. Return a limited number of rows, with a sensible default and a hard maximum. Say how many were shown and how many matched, and say how to narrow the search or raise the limit: 'Showing 10 of 48 matching orders. Narrow the search with status or since, or raise limit (maximum 25).' The note turns a dead end into a next step (rule 4).
1. A tool execution error. It travels as an ordinary result with `isError: true`, so the model can read the message and try again. The spec says clients should pass tool execution errors to the model so it can correct itself. Protocol errors are for problems like an unknown tool or a malformed request, which the model is unlikely to fix.
1. Because every parameter now explains itself, the definitions cost more characters, and the model pays that on every request. The saving is in the results: about 250 characters per question against 7,800 to 9,200, and one call instead of two or three. The trade only reverses when definitions are so many or so wordy that they outweigh the results, which is why hosts defer them and why descriptions should be precise rather than long.
1. It defers them: by default only tool names and server instructions load at the start, and a search brings in a tool's definition when it is needed. It also cuts server instructions and upfront descriptions at 4,096 characters and search-loaded descriptions at 16,384, so the model sees only the text before the cut. Put the purpose and the words someone would search for at the start of each description, and use the server instructions to say what kinds of task the tools handle.
1. The comparison test checks that the answers are right and that the result is far smaller than Design A's. A UUID in each row leaves both true. Only the test written for that rule noticed. A harness that measures outcomes cannot see a design rule being broken, and a test that reads what the model reads can. You need both.
1. For example: accuracy across many realistic tasks, including tasks you did not write while looking at your server; the number of tool calls and tokens each task uses; how long it takes; and how often tools return errors. Read the transcripts too, to see why the model chose what it chose. To run it, give the Module 8 loop a real model, wrap the client in `Metered` so each call and its size are recorded, check each final answer against a value computed from the data, and hold some tasks back so you do not tune descriptions to your own test.

Sources: [Writing effective tools for AI agents](https://anthropic.com/engineering/writing-tools-for-agents) and [Code execution with MCP](https://www.anthropic.com/engineering/code-execution-with-mcp) (Anthropic Engineering), [MCP specification: Tools (2026-07-28)](https://modelcontextprotocol.io/specification/2026-07-28/server/tools), [Claude Code: Connect to tools via MCP](https://code.claude.com/docs/en/mcp) for output limits, description limits and tool search, and [Claude API docs: Tool search tool](https://platform.claude.com/docs/en/agents-and-tools/tool-use/tool-search-tool). Run for this module: both servers, the harness, the peek script, all nine tests and the three experiments, on mcp 2.3.0 and Python 3.13. Not run: any model against these tools (no API key was available), `Metered` with a real model (only with the scripted model from Module 8), and the tool search and code execution patterns, which are described from Anthropic's documentation.

---

**Runnable code and tests:** [`examples/`](examples/).

[Previous: Module 10 — Security](../10-security/) · [Next: Module 12 — The MCP ecosystem and where it is going](../12-ecosystem-and-publishing/)
