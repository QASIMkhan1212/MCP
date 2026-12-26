# Module 4: Client features: letting the server ask

*MCP Python SDK 2.x edition · Module 4 of 13*

Module 3 was about what a server offers. This module is about a different moment: a server is halfway through a job and needs something only the user, or the client, can supply. A checkout tool wants a yes before it spends real money. A deploy tool needs to know which of three environments you mean. A payment tool needs you to log in to your bank, which no AI application should ever see.

MCP calls these client features, because the client provides them. There are three: elicitation (ask the user), sampling (ask the client's model to write something) and roots (ask which folders matter). Elicitation is the current one. Sampling and roots are deprecated in the 2026-07-28 specification, so you will learn what they were and what replaced them, and build nothing new on them.

The idea to hold onto is how a server asks. Before 2026-07-28 it sent a request of its own to the client while your request was still open. From 2026-07-28 it returns the question as the answer to your request, and the client calls again with the reply. That one change shapes everything below, so it comes first.

### Goals

By the end of this module you can:

- explain why a server now returns a question instead of calling the client back;
- read an `input_required` result and write the retry request by hand;
- say what `requestState` is and why the server must protect it;
- choose between form mode and URL mode, and name what must never be asked in a form;
- handle all three answers a user can give: accept, decline and cancel;
- say what sampling and roots were, and what to use instead;
- report progress from a long tool, and explain how cancellation works on each transport;
- write one tool that asks a question and works for both old and new clients.

### The problem: a tool that needs an answer

Take the bookshop's checkout. Small orders should simply go through. An expensive one deserves a confirmation: the total is 20.98 dollars, place the order? The tool is already running when it learns it needs an answer. What should it do?

**The old way: call back.** In the legacy protocol eras the server sent a new request of its own to the client (`elicitation/create` for a question) while the original `tools/call` was still open, then waited. That works, but the server has to hold the original request open, and the reply has to find its way back to the copy of the server that is waiting. Behind a load balancer that means sticky routing or shared storage. It also means a server sending requests to a client, which is the opposite of how the rest of the protocol works.

**The new way: return, then retry.** In 2026-07-28 the server answers the original request with a result that means "I need more input first" and carries the question. That request is finished. The client asks the user, then sends the same call again with the answer attached. Every message is an ordinary client-to-server request, and the server that handles the retry needs nothing except what the retry contains. The specification calls this **multi round-trip requests** (MRTR). It replaces server-initiated requests, and it is a breaking change: on a 2026-07-28 connection the old way is no longer supported. SDKs hide the difference, as Lab 4 shows.

### Multi round-trip requests

Only three client requests can be answered with a question: `tools/call`, `prompts/get` and `resources/read`. A server must not do it for any other request. This is the whole exchange for a tool call:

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

Four fields do the work:

| Field | Sent by | What it holds |
| --- | --- | --- |
| `resultType` | server | `"complete"` for a normal result, `"input_required"` when the server needs something first |
| `inputRequests` | server | A map. Each key is a name the server chose. Each value is a request the client must fulfil: an elicitation, a sampling request or a roots request |
| `requestState` | server, then echoed by the client | An opaque string that only the server understands. The client must send it back exactly as received and must not read, parse or change it |
| `inputResponses` | client | A map with the same keys as `inputRequests`. Each value is the client's answer to that request |

The rules are short. A server must include at least one of `inputRequests` and `requestState` in every question it returns. It must never ask for something the client did not declare it supports: a client that cannot show forms must not be sent a form. It must not assume the client will answer or come back. If the retry arrives with answers missing, it should ask again instead of failing. A server may ask more than once, for example one question after another.

A client must fulfil every entry in `inputRequests` before retrying. It must echo `requestState` exactly if one was sent, and must not invent one if none was sent. The retry is a new request, so its JSON-RPC `id` must differ from the first. The state and the answers belong to that one retry and must not be used on other requests running in parallel.

**`requestState`**** is attacker-controlled input.** The client holds it between the two requests, so a buggy or malicious client can change it, replay an old one, or carry it to a different request. The specification therefore says to treat it as untrusted. If it influences authorization, resource access or business logic, the server must protect its integrity (for example with an HMAC or authenticated encryption) and reject state that fails verification. To limit replay, servers should put three things inside the protected state and check them on receipt: the authenticated user, a short expiry, and an identifier of the original request (the method plus a digest of its main parameters). These checks stop reuse by another user or on another request. They do not make state single-use, so if something must happen at most once, such as redeeming a voucher, the server has to enforce that itself. Python's `MCPServer` seals the state for you. Lab 4 shows what that looks like from outside, and one way it can bite.

### Elicitation: asking the user

Elicitation is a question from the server to the user, passed through the client. It has two modes, and the choice is mostly about whether the answer may pass through the client.

| Mode | Use it for | Does the answer pass through the client? |
| --- | --- | --- |
| Form | A value you need: a confirmation, a choice, a date, a quantity | Yes. The client renders a form and returns the values |
| URL | Anything that must not pass through the client: passwords, API keys, payment details, a third party's OAuth consent | No. The client only sees the address, and the user does the rest in a browser |

**Form mode.** The server sends a `message` and a `requestedSchema`. The schema is deliberately small: a flat object whose properties are strings, numbers (or integers), booleans or enums. The only arrays allowed are multi-select enums. Strings can set `minLength`, `maxLength` and a `format` of `email`, `uri`, `date` or `date-time`. Numbers can set `minimum` and `maximum`. Any property can carry a `default` that the client uses to pre-fill the field. There is no nesting. If an answer needs more structure than that, the question should probably have been a tool argument, because you are interrupting a person in the middle of their task.

**What never goes in a form.** A server must not use form mode to ask for passwords, API keys, access tokens or payment credentials. Everyday details such as a name or an email address are allowed, and the user can review, change or decline them. Anything secret goes through URL mode. A server must also never treat what a user types as proof of who they are: "I am joe@example.com" in a form proves nothing. Identify users through authorization (Module 9).

**URL mode.** The server sends `mode: "url"`, a `message` and a `url`. The client shows the full address, asks for consent, opens the page in a way that neither the client nor the model can see what the user types there, and answers `accept`. Accepting only means the user agreed to open the page. The client is not told what happened on it. When the client retries the original request, the server works out (from the echoed `requestState` or its own records) whether the out-of-band step is finished, and then returns the result or asks again. Typical uses are entering an API key on the server's own secure page, paying, or letting the server connect to a third-party service with OAuth.

The specification sets rules on both sides:

- Server: never put sensitive data about the user in the URL, never send a pre-authenticated URL that would let whoever holds it act as the user, and use HTTPS outside development.
- Client: never fetch the URL or its metadata in advance, never open it without explicit consent, and show the whole address before asking. It should also highlight the domain and warn about suspicious addresses, for example ones that use Punycode.
- Server, again: before accepting anything from the page, check that the person who opened the link is the same user who triggered the question. Otherwise an attacker can send the link to a victim and end up with the victim's credentials tied to the attacker's session. A common way is to send the user first to your own "connect" page, which checks the session cookie and only then redirects to the third party.

URL mode is not how an MCP client signs in to an MCP server. That is MCP authorization, covered in Module 9. URL mode is for when the server needs something on the user's behalf from somewhere else, such as a third-party API. Two rules follow: third-party credentials must never pass through the client, and the server must never hand the client's own token to the third party (that is called token passthrough, and it is forbidden).

**Capabilities.** A client states what it can do in `io.modelcontextprotocol/clientCapabilities` on every request, for example `{"elicitation": {"form": {}, "url": {}}}`. An empty `{"elicitation": {}}` means form mode only, for backwards compatibility. A server must never send a mode the client did not declare. When the capability is missing the server cannot ask at all, so every tool that asks needs a plan for "what if I cannot ask?". Lab 4 shows what the Python SDK does by default.

**Three answers.** A user can respond in three ways, in both modes:

| `action` | Meaning | `content` |
| --- | --- | --- |
| `accept` | The user submitted the form, or agreed to open the link | Form: the submitted values. URL: none |
| `decline` | The user said no | Normally omitted |
| `cancel` | The user dismissed the question without choosing: closed the dialog, pressed Escape, or the browser failed to load | Normally omitted |

A refusal is not an error. Your tool decides what each answer means. A decline usually means "do not go ahead", perhaps with alternatives. A cancel can mean "ask again later".

### Sampling and roots: deprecated

Two older client features are still in the 2026-07-28 specification but marked **Deprecated** (SEP-2577). New implementations should not adopt them and existing ones should migrate. They stay for at least twelve months. The earliest they can be removed is the first specification revision released on or after 2027-07-28, and removal is a later decision by the maintainers.

| Feature | What it did | What the specification says to use instead |
| --- | --- | --- |
| Sampling (`sampling/createMessage`) | A server asked the client to run a language model request for it, so the server needed no API key of its own. A person was meant to be able to review the request and the answer | Integrate directly with LLM provider APIs |
| Roots (`roots/list`) | A client told the server which folders or files it considered relevant. This was guidance only; the protocol never enforced it | Pass directories or files as tool parameters, resource URIs or server configuration |

Why learn them at all? Older servers and clients still use them, and in 2026-07-28 they travel through the same mechanism as elicitation: a sampling or roots request is just another entry in `inputRequests`. The Python client keeps a callback for each (`sampling_callback`, `list_roots_callback`) next to `elicitation_callback`. Appendix D lists everything deprecated so far.

### Progress and cancellation

**Progress.** A tool that says nothing for thirty seconds looks broken. A client that wants updates adds a `progressToken` to the `_meta` of its request. The token is a string or integer and must be unique among the client's active requests. The server may then send `notifications/progress` messages containing that token, a `progress` number, an optional `total` and an optional human-readable `message`. `progress` must increase with every notification, even when the total is unknown, and both numbers may be fractions. Notifications must stop when the request finishes. A server may send none, and both sides should rate-limit. In Python a tool takes a `Context` parameter and calls `await ctx.report_progress(done, total=n, message="...")`, and the client passes `progress_callback=` to `call_tool`. If the client did not ask for progress the call does nothing, so a tool can report unconditionally. A three-step test tool on mcp 2.3.0, over both a 2025-11-25 and a 2026-07-28 connection, delivered three updates in order each time.

**Cancellation.** A client that gives up on a request sends `notifications/cancelled` with the id of that request and an optional `reason`. How it signals this depends on the transport:

| Transport | How the client cancels |
| --- | --- |
| stdio | It must send the `notifications/cancelled` notification, because there is no per-request stream to close |
| Streamable HTTP | It closes the response stream for that request. The server must treat the disconnect as cancellation, and no notification is sent |

A server should stop the work, free what it holds and send no response for a cancelled request. Cancellation can race with completion, so both sides must cope with a notification that arrives too late and ignore ids they do not know. Everyone should set timeouts on requests and cancel when one runs out, with a maximum even if progress keeps arriving. Servers must not send `notifications/cancelled` for anything except closing a `subscriptions/listen` stream. According to the Python SDK docs, the SDK cancels your handler for you: an `async def` tool should clean up in a `finally` block, and a plain `def` tool, which runs in a thread, has to call `anyio.from_thread.check_cancelled()` between units of work to notice. This course does not run a cancellation lab, so treat that paragraph as the specification and the SDK docs speaking, not something observed here.

### One server for both eras

A server you write today can meet clients of either era. The Python SDK's answer is the **resolver**. You attach the question to a parameter of the tool with `Annotated[T, Resolve(fn)]`, and the SDK asks it in whichever way the connection allows. On a legacy connection it sends the question directly. On a 2026-07-28 connection it returns an input-required result. Your function never knows which happened. The other two ways to ask belong to one era each. Each cell below marked as run was observed on mcp 2.3.0:

| How the server asks | Legacy connection (2025-11-25) | Modern connection (2026-07-28) |
| --- | --- | --- |
| A resolver parameter, `Resolve(fn)` | Works (run) | Works (run) |
| `await ctx.elicit(...)` inside the tool body | Works (run) | Fails (run) with protocol error -32600: Cannot send 'elicitation/create': this transport context has no back-channel for server-initiated requests |
| An `InputRequiredResult` returned by hand from a handler | Fails with -32603 (SDK docs, not run here) | Works (SDK docs, not run here) |

The client side is simpler: one `elicitation_callback` serves both eras, because the same question arrives either as a direct request or as an entry in `inputRequests`. Lab 4 runs one callback against both.

### Lab 4: A checkout that asks before spending

You will build a checkout server whose `place_order` tool asks for confirmation only when the order total is over 15 dollars. Then you will watch the exchange two ways: by hand over stdio, where every message and field is visible, and through the SDK's `Client`, which runs the retry loop for you. The prices are made up and nothing is bought. Use the same project as Lab 3, the one where `uv run python` can import `mcp`.

**Step 1:** save this as `checkout_server.py`. The resolver `confirm_order` reads the tool's own `skus` argument by name. For a cheap order it returns the answer itself and nothing is asked. For an expensive one it returns `Elicit(...)`, which tells the SDK to ask the user. In the tool, `confirm` is annotated `ElicitationResult[Confirm]`, so the whole outcome is injected and the tool handles all four cases: accepted yes, accepted no, declined and cancelled.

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

**Step 2:** check what the model is shown. Save this as `schema_peek.py` and run `uv run python schema_peek.py`.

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

The schema lists only `skus`, as an array of the three allowed SKUs:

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

There is no `confirm` field. The model fills in `skus` and nothing else, so it cannot answer the question for the user or skip it. The question belongs to the server and the person.

**Step 3:** talk to the server by hand. This script starts it over stdio and speaks the 2026-07-28 protocol with no SDK client in between, so you see every field. Save it as `ask_wire.py` and run `uv run python ask_wire.py`.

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

Expected output on mcp 2.3.0. The text after `v1.` in `requestState` is different on every run.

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

Read the output against the module:

- **Cheap order.** `resultType` is `complete` and the order is placed. The resolver found the total under the limit and answered for itself, so no question was asked.
- **A client that cannot be asked.** This request declared `clientCapabilities` as `{}`. The server refused with -32021, the specification's code for a missing client capability, and said in `data` which capability it needed. It does not return a question the client could not show.
- **Expensive order.** `resultType` is `input_required` and `inputRequests` has one entry. The SDK builds its key from the resolver's module and name, which is `__main__:confirm_order` here because the script runs as the main program. The value is an `elicitation/create` request in form mode, with the message and a schema generated from the `Confirm` model. `requestState` is the sealed token, shortened here for display only.
- **Retry with the answer.** A new id, the same tool name and arguments, `inputResponses` under the same key, and the state echoed back. The result is `complete`.
- **Retry, user says no.** The same state is reused with `{"action": "decline"}`. The tool returns a normal result saying the order was not placed. A decline is an answer, not an error. The state also worked a second time, which shows what the module said: sealed state is genuine and bound to this request, but it is not single-use.
- **Tampered state.** The last four characters were changed. The server answers -32602 `Invalid or expired requestState`, with `data.reason` set to `invalid_request_state`. According to the SDK docs it uses one message for every kind of failure, so the wire never reveals which check failed, and the real reason goes to the server log.

**Step 4:** use the SDK client. `Client` runs the retry loop for you, so the only thing you write is the callback that answers the question. Save this as `ask_client.py` and run `uv run python ask_client.py`.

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

Expected output:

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

In the first two runs the client found out that the server speaks 2026-07-28, received the input-required result, called your function once, retried with the answer and the echoed state, and returned a plain result. You never saw the retry. The third run forces `mode="legacy"`, which speaks 2025-11-25: the server asked the question directly instead, the same callback answered, and the outcome is identical. That is what "one server for both eras" means in practice. The last run registered no callback, so the client never declared the elicitation capability and the call failed with -32021 before any question was asked. Here the resolver key reads `checkout_server:confirm_order` because the module was imported, not run as the main program.

**Step 5:** break things on purpose. Each result below was observed on this server.

**Experiment 1: replay the state.** Save this as `replay.py`. It gets a question, answers it, and then presents the same state again in two other situations: with different arguments, and to a freshly restarted server.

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

```text
same arguments, same process      -> complete: Order placed for 2 book(s).
different arguments, same process -> error -32602 Invalid or expired requestState
same arguments, restarted server  -> error -32602 Invalid or expired requestState
```

The state is bound to the original request, so changed arguments are refused. The default key is generated when the server process starts, so after a restart no state from before can be verified, and the client has to start the order again. This is the failure you will actually meet in practice, and it is not an attack. Several server copies behind a load balancer hit the same wall, because each copy has its own key.

**Experiment 2: share a key.** In `checkout_server.py`, add `RequestStateSecurity` to the import list from `mcp.server.mcpserver`, and replace the line that creates the server with these two lines. Then run `replay.py` again.

```text
KEY = b"lab-only-secret-0123456789-abcdefghijklmnop"  # at least 32 bytes; keep real keys out of source code
mcp = MCPServer("Checkout", version="0.1.0", request_state_security=RequestStateSecurity(keys=[KEY]))
```

The third line of output now reads `complete: Order placed for 2 book(s).` while the second still fails. With one shared key, any copy of the server can verify state minted by another, and state survives a restart. Real keys come from a secret store, are at least 32 bytes and never sit in source code. The SDK docs describe how to rotate them without dropping requests in flight: `keys[0]` signs new state and every key in the list verifies, so you list the new key second, then first, then retire the old one. Undo the edit if you want the original behaviour back.

**Experiment 3: the fourth case.** The tool handles accept-yes, accept-no, decline and cancel. So far the lab only produced the first three. In `ask_client.py`, add this function above `order`, and add the `await` line inside `main()` just before the last one.

```python
async def dismiss(context: ClientRequestContext, params: ElicitRequestParams) -> ElicitResult:
    print("   the server asks:", params.message)
    return ElicitResult(action="cancel")


# inside main(), before the "no callback registered" line:
await order("auto mode, user dismisses the question", elicitation_callback=dismiss)
```

The new run prints this:

```text
auto mode, user dismisses the question  [protocol 2026-07-28]
   the server asks: The total is $20.98. Place the order?
   result: Order not placed: the user dismissed the question.
```

A tool that handles only the yes case would misread the other three. Each answer is a real thing a person does, and each needs a deliberate meaning.

### Check yourself

1. Why did the specification replace server-initiated requests with returning a question? What does the server no longer have to do?
1. A client receives `resultType: "input_required"` with `inputRequests` and a `requestState`. What must its retry contain, and what must differ from the first request?
1. Why must a server protect `requestState`? Name two things the protection does not give you.
1. A tool needs the user's API key for a weather service. Form mode or URL mode, and why?
1. The user closes the question dialog without pressing any button. Which action does the client send, and how does it differ from decline?
1. A client declared no elicitation capability. What can a tool not do, and what did the Python SDK do in the lab?
1. Which client features are deprecated, and what does the specification say to use instead of each?
1. A tool written with `await ctx.elicit(...)` passes its tests with `mode="legacy"` but fails for a modern client. Why, and what is the fix?

Answers (cover them while you work):

1. A server that calls the client back has to keep the original request open, and the reply has to return to the same copy of the server, which needs sticky routing or shared storage. Returning the question ends the first request, and the retry carries everything the server needs, so the server can stay stateless.
1. The same method and arguments, plus `inputResponses` with the same keys as `inputRequests`, plus the exact `requestState`. The JSON-RPC id must be new, because the retry is a separate request.
1. The client holds the state and can change it, replay an old one, or use it on a different request or as a different user, so it is attacker-controlled input. Sealing it and binding it to the user, an expiry and the original request stops that. It does not make state single-use, and with the SDK's default key it does not survive a restart or reach another server copy unless keys are shared.
1. URL mode. An API key is a credential, and form mode must not be used for those because the value would pass through the client. In URL mode the user types it on the server's own page and it never reaches the client or the model.
1. `cancel`. A decline is an explicit no, so the tool should not simply ask again. A cancel means the user dismissed the question without choosing, so the tool can ask again later.
1. The server must not send a question the client cannot receive, so the tool cannot ask at all and needs a decision for that case in advance. In the lab the SDK failed the call with -32021 before asking anything.
1. Sampling (use LLM provider APIs directly) and roots (pass directories or files as tool parameters, resource URIs or server configuration). Elicitation is not deprecated.
1. `ctx.elicit` is a server-to-client request, and a 2026-07-28 connection has no channel for those, so it fails with -32600. Use a resolver (`Resolve`), which works on both eras.

Sources: [Multi Round-Trip Requests, spec 2026-07-28](https://modelcontextprotocol.io/specification/2026-07-28/basic/patterns/mrtr), [Elicitation](https://modelcontextprotocol.io/specification/2026-07-28/client/elicitation), [Roots](https://modelcontextprotocol.io/specification/2026-07-28/client/roots), [Sampling](https://modelcontextprotocol.io/specification/2026-07-28/client/sampling), [Deprecated features](https://modelcontextprotocol.io/specification/2026-07-28/deprecated), [Progress](https://modelcontextprotocol.io/specification/2026-07-28/basic/patterns/progress), [Cancellation](https://modelcontextprotocol.io/specification/2026-07-28/basic/patterns/cancellation), Python SDK docs: [Elicitation](https://github.com/modelcontextprotocol/python-sdk/blob/main/docs/handlers/elicitation.md), [Multi-round-trip requests](https://github.com/modelcontextprotocol/python-sdk/blob/main/docs/handlers/multi-round-trip.md), [Progress](https://github.com/modelcontextprotocol/python-sdk/blob/main/docs/handlers/progress.md), [Cancellation](https://github.com/modelcontextprotocol/python-sdk/blob/main/docs/handlers/cancellation.md).

---

**Runnable code and tests:** [`examples/`](examples/).

[Previous: Module 03 — Server features: tools, resources and prompts](../03-server-features/) · [Next: Module 05 — Transports: stdio and Streamable HTTP](../05-transports/)
