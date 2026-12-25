# Module 4: Client features: letting the server ask

Code excerpts extracted from `MCP_Course.docx`. Source paragraph numbers refer to the document XML order.
Block excerpts preserve their line breaks; inline code is listed separately. Fragments and sample output are not guaranteed to run on their own.

## Block excerpts

### Excerpt 01 (source paragraph 0606)

```text
Client                                    Server
  |  tools/call place_order (id 1)          |
  |---------------------------------------->|  needs an answer first
  |  resultType: input_required             |
  |  inputRequests + requestState           |
  |<----------------------------------------|  request 1 is finished
  |                                         |
  |  (the client asks the user)             |
  |                                         |
  |  tools/call place_order (id 2)          |
  |  same arguments                         |
  |  + inputResponses + requestState        |
  |---------------------------------------->|  has everything it needs
  |  resultType: complete                   |
  |<----------------------------------------|
```

### Excerpt 02 (source paragraph 0700)

```python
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
```

### Excerpt 03 (source paragraph 0702)

```python
import json

import anyio

from mcp import Client

from checkout_server import mcp


async def main() -> None:
    async with Client(mcp) as client:
        tools = await client.list_tools()
        print(json.dumps(tools.tools[0].input_schema, indent=2))


anyio.run(main)
```

### Excerpt 04 (source paragraph 0704)

```json
{
  "type": "object",
  "properties": {
    "skus": {
      "items": {
        "enum": [
          "BK-001",
          "BK-002",
          "BK-003"
        ],
        "type": "string"
      },
      "title": "Skus",
      "type": "array"
    }
  },
  "required": [
    "skus"
  ],
  "title": "place_orderArguments"
}
```

### Excerpt 05 (source paragraph 0707)

```python
import json
import subprocess
import sys

BASE = {
    "io.modelcontextprotocol/protocolVersion": "2026-07-28",
    "io.modelcontextprotocol/clientInfo": {"name": "ask", "version": "0.1"},
}
CAN_ASK = {"io.modelcontextprotocol/clientCapabilities": {"elicitation": {"form": {}}}}
CANNOT_ASK = {"io.modelcontextprotocol/clientCapabilities": {}}

server = subprocess.Popen(
    [sys.executable, "checkout_server.py"],
    stdin=subprocess.PIPE,
    stdout=subprocess.PIPE,
    stderr=subprocess.DEVNULL,
    text=True,
    encoding="utf-8",
)
next_id = 0


def call(label: str, params: dict, caps: dict = CAN_ASK) -> dict:
    global next_id
    next_id += 1
    request = {"jsonrpc": "2.0", "id": next_id, "method": "tools/call", "params": {**params, "_meta": {**BASE, **caps}}}
    print(f"--- {label} (id {next_id})")
    server.stdin.write(json.dumps(request) + "\n")
    server.stdin.flush()
    reply = json.loads(server.stdout.readline())
    body = reply.get("error") or {k: v for k, v in reply["result"].items() if k != "_meta"}
    if "requestState" in body:
        body["requestState"] = body["requestState"][:20] + "..."  # shortened for display only
    print(json.dumps(body, indent=2) if "inputRequests" in body else json.dumps(body))
    return reply


cheap = {"name": "place_order", "arguments": {"skus": ["BK-001"]}}
pricey = {"name": "place_order", "arguments": {"skus": ["BK-001", "BK-003"]}}

call("cheap order: no question needed", cheap)
call("client that cannot be asked", pricey, CANNOT_ASK)
first = call("pricey order: the server returns a question", pricey)
result = first["result"]
(key,) = result["inputRequests"]
state = result["requestState"]
answer = {"action": "accept", "content": {"ok": True}}
call("retry with the answer", {**pricey, "inputResponses": {key: answer}, "requestState": state})
call("retry again, user says no", {**pricey, "inputResponses": {key: {"action": "decline"}}, "requestState": state})
call("retry with a tampered state", {**pricey, "inputResponses": {key: answer}, "requestState": state[:-4] + "AAAA"})
server.stdin.close()
server.wait(timeout=10)
```

### Excerpt 06 (source paragraph 0709)

```text
--- cheap order: no question needed (id 1)
{"content": [{"text": "Order placed for 1 book(s).", "type": "text"}], "isError": false, "resultType": "complete", "structuredContent": {"result": "Order placed for 1 book(s)."}}
--- client that cannot be asked (id 2)
{"code": -32021, "message": "Client did not declare the form elicitation capability required by resolver '__main__:confirm_order'", "data": {"requiredCapabilities": {"elicitation": {"form": {}}}}}
--- pricey order: the server returns a question (id 3)
{
  "inputRequests": {
    "__main__:confirm_order": {
      "method": "elicitation/create",
      "params": {
        "message": "The total is $20.98. Place the order?",
        "mode": "form",
        "requestedSchema": {
          "properties": {
            "ok": {
              "description": "Place this order?",
              "title": "Ok",
              "type": "boolean"
            }
          },
          "required": [
            "ok"
          ],
          "type": "object"
        }
      }
    }
  },
  "requestState": "v1.IeExSNLUN75sdp3qA...",
  "resultType": "input_required"
}
--- retry with the answer (id 4)
{"content": [{"text": "Order placed for 2 book(s).", "type": "text"}], "isError": false, "resultType": "complete", "structuredContent": {"result": "Order placed for 2 book(s)."}}
--- retry again, user says no (id 5)
{"content": [{"text": "Order not placed: the user declined.", "type": "text"}], "isError": false, "resultType": "complete", "structuredContent": {"result": "Order not placed: the user declined."}}
--- retry with a tampered state (id 6)
{"code": -32602, "message": "Invalid or expired requestState", "data": {"reason": "invalid_request_state"}}
```

### Excerpt 07 (source paragraph 0718)

```python
import anyio

from mcp import Client, MCPError
from mcp.client import ClientRequestContext
from mcp.types import ElicitRequestParams, ElicitResult

from checkout_server import mcp


async def say_yes(context: ClientRequestContext, params: ElicitRequestParams) -> ElicitResult:
    print("   the server asks:", params.message)
    return ElicitResult(action="accept", content={"ok": True})


async def say_no(context: ClientRequestContext, params: ElicitRequestParams) -> ElicitResult:
    print("   the server asks:", params.message)
    return ElicitResult(action="decline")


async def order(label: str, **client_options) -> None:
    async with Client(mcp, **client_options) as client:
        print(f"{label}  [protocol {client.protocol_version}]")
        try:
            result = await client.call_tool("place_order", {"skus": ["BK-001", "BK-003"]})
            print("   result:", result.content[0].text)
        except MCPError as exc:
            print("   MCPError:", exc.code, exc.message)


async def main() -> None:
    await order("auto mode, user says yes", elicitation_callback=say_yes)
    await order("auto mode, user says no", elicitation_callback=say_no)
    await order("legacy mode, user says yes", mode="legacy", elicitation_callback=say_yes)
    await order("auto mode, no callback registered")


anyio.run(main)
```

### Excerpt 08 (source paragraph 0720)

```text
auto mode, user says yes  [protocol 2026-07-28]
   the server asks: The total is $20.98. Place the order?
   result: Order placed for 2 book(s).
auto mode, user says no  [protocol 2026-07-28]
   the server asks: The total is $20.98. Place the order?
   result: Order not placed: the user declined.
legacy mode, user says yes  [protocol 2025-11-25]
   the server asks: The total is $20.98. Place the order?
   result: Order placed for 2 book(s).
auto mode, no callback registered  [protocol 2026-07-28]
   MCPError: -32021 Client did not declare the form elicitation capability required by resolver 'checkout_server:confirm_order'
```

### Excerpt 09 (source paragraph 0724)

```python
import json
import subprocess
import sys

BASE = {
    "io.modelcontextprotocol/protocolVersion": "2026-07-28",
    "io.modelcontextprotocol/clientInfo": {"name": "exp", "version": "0.1"},
    "io.modelcontextprotocol/clientCapabilities": {"elicitation": {"form": {}}},
}


def start():
    return subprocess.Popen([sys.executable, "checkout_server.py"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                            stderr=subprocess.DEVNULL, text=True, encoding="utf-8")


def call(p, id_, params):
    p.stdin.write(json.dumps({"jsonrpc": "2.0", "id": id_, "method": "tools/call", "params": {**params, "_meta": BASE}}) + "\n")
    p.stdin.flush()
    return json.loads(p.stdout.readline())


def summary(reply):
    if "error" in reply:
        return f"error {reply['error']['code']} {reply['error']['message']}"
    r = reply["result"]
    return f"{r['resultType']}: {r['content'][0]['text'] if 'content' in r else '(question)'}"


a = start()
q = call(a, 1, {"name": "place_order", "arguments": {"skus": ["BK-001", "BK-003"]}})["result"]
(key,) = q["inputRequests"]
ok = {key: {"action": "accept", "content": {"ok": True}}}
print("same arguments, same process      ->", summary(call(a, 2, {"name": "place_order", "arguments": {"skus": ["BK-001", "BK-003"]}, "inputResponses": ok, "requestState": q["requestState"]})))
print("different arguments, same process ->", summary(call(a, 3, {"name": "place_order", "arguments": {"skus": ["BK-002", "BK-003"]}, "inputResponses": ok, "requestState": q["requestState"]})))
a.stdin.close(); a.wait(timeout=10)
b = start()
print("same arguments, restarted server  ->", summary(call(b, 1, {"name": "place_order", "arguments": {"skus": ["BK-001", "BK-003"]}, "inputResponses": ok, "requestState": q["requestState"]})))
b.stdin.close(); b.wait(timeout=10)
```

### Excerpt 10 (source paragraph 0726)

```text
same arguments, same process      -> complete: Order placed for 2 book(s).
different arguments, same process -> error -32602 Invalid or expired requestState
same arguments, restarted server  -> error -32602 Invalid or expired requestState
```

### Excerpt 11 (source paragraph 0729)

```text
KEY = b"lab-only-secret-0123456789-abcdefghijklmnop"  # at least 32 bytes; keep real keys out of source code
mcp = MCPServer("Checkout", version="0.1.0", request_state_security=RequestStateSecurity(keys=[KEY]))
```

### Excerpt 12 (source paragraph 0732)

```python
async def dismiss(context: ClientRequestContext, params: ElicitRequestParams) -> ElicitResult:
    print("   the server asks:", params.message)
    return ElicitResult(action="cancel")


# inside main(), before the "no callback registered" line:
await order("auto mode, user dismisses the question", elicitation_callback=dismiss)
```

### Excerpt 13 (source paragraph 0734)

```text
auto mode, user dismisses the question  [protocol 2026-07-28]
   the server asks: The total is $20.98. Place the order?
   result: Order not placed: the user dismissed the question.
```

## Inline code

- Source paragraph 0593, span 1: `input_required`
- Source paragraph 0594, span 1: `requestState`
- Source paragraph 0602, span 1: `elicitation/create`
- Source paragraph 0602, span 2: `tools/call`
- Source paragraph 0605, span 1: `tools/call`
- Source paragraph 0605, span 2: `prompts/get`
- Source paragraph 0605, span 3: `resources/read`
- Source paragraph 0611, span 1: `resultType`
- Source paragraph 0613, span 1: `"complete"`
- Source paragraph 0613, span 2: `"input_required"`
- Source paragraph 0614, span 1: `inputRequests`
- Source paragraph 0617, span 1: `requestState`
- Source paragraph 0620, span 1: `inputResponses`
- Source paragraph 0622, span 1: `inputRequests`
- Source paragraph 0623, span 1: `inputRequests`
- Source paragraph 0623, span 2: `requestState`
- Source paragraph 0624, span 1: `inputRequests`
- Source paragraph 0624, span 2: `requestState`
- Source paragraph 0624, span 3: `id`
- Source paragraph 0625, span 1: `requestState`
- Source paragraph 0625, span 2: `MCPServer`
- Source paragraph 0637, span 1: `message`
- Source paragraph 0637, span 2: `requestedSchema`
- Source paragraph 0637, span 3: `minLength`
- Source paragraph 0637, span 4: `maxLength`
- Source paragraph 0637, span 5: `format`
- Source paragraph 0637, span 6: `email`
- Source paragraph 0637, span 7: `uri`
- Source paragraph 0637, span 8: `date`
- Source paragraph 0637, span 9: `date-time`
- Source paragraph 0637, span 10: `minimum`
- Source paragraph 0637, span 11: `maximum`
- Source paragraph 0637, span 12: `default`
- Source paragraph 0639, span 1: `mode: "url"`
- Source paragraph 0639, span 2: `message`
- Source paragraph 0639, span 3: `url`
- Source paragraph 0639, span 4: `accept`
- Source paragraph 0639, span 5: `requestState`
- Source paragraph 0645, span 1: `io.modelcontextprotocol/clientCapabilities`
- Source paragraph 0645, span 2: `{"elicitation": {"form": {}, "url": {}}}`
- Source paragraph 0645, span 3: `{"elicitation": {}}`
- Source paragraph 0647, span 1: `action`
- Source paragraph 0649, span 1: `content`
- Source paragraph 0650, span 1: `accept`
- Source paragraph 0653, span 1: `decline`
- Source paragraph 0656, span 1: `cancel`
- Source paragraph 0665, span 1: `sampling/createMessage`
- Source paragraph 0668, span 1: `roots/list`
- Source paragraph 0671, span 1: `inputRequests`
- Source paragraph 0671, span 2: `sampling_callback`
- Source paragraph 0671, span 3: `list_roots_callback`
- Source paragraph 0671, span 4: `elicitation_callback`
- Source paragraph 0673, span 1: `progressToken`
- Source paragraph 0673, span 2: `_meta`
- Source paragraph 0673, span 3: `notifications/progress`
- Source paragraph 0673, span 4: `progress`
- Source paragraph 0673, span 5: `total`
- Source paragraph 0673, span 6: `message`
- Source paragraph 0673, span 7: `progress`
- Source paragraph 0673, span 8: `Context`
- Source paragraph 0673, span 9: `await ctx.report_progress(done, total=n, message="...")`
- Source paragraph 0673, span 10: `progress_callback=`
- Source paragraph 0673, span 11: `call_tool`
- Source paragraph 0674, span 1: `notifications/cancelled`
- Source paragraph 0674, span 2: `reason`
- Source paragraph 0678, span 1: `notifications/cancelled`
- Source paragraph 0681, span 1: `notifications/cancelled`
- Source paragraph 0681, span 2: `subscriptions/listen`
- Source paragraph 0681, span 3: `async def`
- Source paragraph 0681, span 4: `finally`
- Source paragraph 0681, span 5: `def`
- Source paragraph 0681, span 6: `anyio.from_thread.check_cancelled()`
- Source paragraph 0683, span 1: `Annotated[T, Resolve(fn)]`
- Source paragraph 0687, span 1: `Resolve(fn)`
- Source paragraph 0690, span 1: `await ctx.elicit(...)`
- Source paragraph 0693, span 1: `InputRequiredResult`
- Source paragraph 0696, span 1: `elicitation_callback`
- Source paragraph 0696, span 2: `inputRequests`
- Source paragraph 0698, span 1: `place_order`
- Source paragraph 0698, span 2: `Client`
- Source paragraph 0698, span 3: `uv run python`
- Source paragraph 0698, span 4: `mcp`
- Source paragraph 0699, span 1: `checkout_server.py`
- Source paragraph 0699, span 2: `confirm_order`
- Source paragraph 0699, span 3: `skus`
- Source paragraph 0699, span 4: `Elicit(...)`
- Source paragraph 0699, span 5: `confirm`
- Source paragraph 0699, span 6: `ElicitationResult[Confirm]`
- Source paragraph 0701, span 1: `schema_peek.py`
- Source paragraph 0701, span 2: `uv run python schema_peek.py`
- Source paragraph 0703, span 1: `skus`
- Source paragraph 0705, span 1: `confirm`
- Source paragraph 0705, span 2: `skus`
- Source paragraph 0706, span 1: `ask_wire.py`
- Source paragraph 0706, span 2: `uv run python ask_wire.py`
- Source paragraph 0708, span 1: `v1.`
- Source paragraph 0708, span 2: `requestState`
- Source paragraph 0711, span 1: `resultType`
- Source paragraph 0711, span 2: `complete`
- Source paragraph 0712, span 1: `clientCapabilities`
- Source paragraph 0712, span 2: `{}`
- Source paragraph 0712, span 3: `data`
- Source paragraph 0713, span 1: `resultType`
- Source paragraph 0713, span 2: `input_required`
- Source paragraph 0713, span 3: `inputRequests`
- Source paragraph 0713, span 4: `__main__:confirm_order`
- Source paragraph 0713, span 5: `elicitation/create`
- Source paragraph 0713, span 6: `Confirm`
- Source paragraph 0713, span 7: `requestState`
- Source paragraph 0714, span 1: `inputResponses`
- Source paragraph 0714, span 2: `complete`
- Source paragraph 0715, span 1: `{"action": "decline"}`
- Source paragraph 0716, span 1: `Invalid or expired requestState`
- Source paragraph 0716, span 2: `data.reason`
- Source paragraph 0716, span 3: `invalid_request_state`
- Source paragraph 0717, span 1: `Client`
- Source paragraph 0717, span 2: `ask_client.py`
- Source paragraph 0717, span 3: `uv run python ask_client.py`
- Source paragraph 0721, span 1: `mode="legacy"`
- Source paragraph 0721, span 2: `checkout_server:confirm_order`
- Source paragraph 0723, span 1: `replay.py`
- Source paragraph 0728, span 1: `checkout_server.py`
- Source paragraph 0728, span 2: `RequestStateSecurity`
- Source paragraph 0728, span 3: `mcp.server.mcpserver`
- Source paragraph 0728, span 4: `replay.py`
- Source paragraph 0730, span 1: `complete: Order placed for 2 book(s).`
- Source paragraph 0730, span 2: `keys[0]`
- Source paragraph 0731, span 1: `ask_client.py`
- Source paragraph 0731, span 2: `order`
- Source paragraph 0731, span 3: `await`
- Source paragraph 0731, span 4: `main()`
- Source paragraph 0738, span 1: `resultType: "input_required"`
- Source paragraph 0738, span 2: `inputRequests`
- Source paragraph 0738, span 3: `requestState`
- Source paragraph 0739, span 1: `requestState`
- Source paragraph 0744, span 1: `await ctx.elicit(...)`
- Source paragraph 0744, span 2: `mode="legacy"`
- Source paragraph 0747, span 1: `inputResponses`
- Source paragraph 0747, span 2: `inputRequests`
- Source paragraph 0747, span 3: `requestState`
- Source paragraph 0750, span 1: `cancel`
- Source paragraph 0753, span 1: `ctx.elicit`
- Source paragraph 0753, span 2: `Resolve`
