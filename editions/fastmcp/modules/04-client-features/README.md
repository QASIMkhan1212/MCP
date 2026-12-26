# Module 4: Client features: letting the server ask

*FastMCP 4.x edition · Module 4 of 13*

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

**`requestState`**** is attacker-controlled input.** The client holds it between the two requests, so a buggy or malicious client can change it, replay an old one, or carry it to a different request. The specification therefore says to treat it as untrusted. If it influences authorization, resource access or business logic, the server must protect its integrity (for example with an HMAC or authenticated encryption) and reject state that fails verification. To limit replay, servers should put three things inside the protected state and check them on receipt: the authenticated user, a short expiry, and an identifier of the original request (the method plus a digest of its main parameters). These checks stop reuse by another user or on another request. They do not make state single-use, so if something must happen at most once, such as redeeming a voucher, the server has to enforce that itself. Python's `FastMCP` seals the state for you. Lab 4 shows what that looks like from outside, and one way it can bite.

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

**Capabilities.** A client states what it can do in `io.modelcontextprotocol/clientCapabilities` on every request, for example `{"elicitation": {"form": {}, "url": {}}}`. An empty `{"elicitation": {}}` means form mode only, for backwards compatibility. A server must never send a mode the client did not declare. When the capability is missing the server cannot ask at all, so every tool that asks needs a plan for "what if I cannot ask?". Lab 4 shows what FastMCP does by default.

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

**Progress.** A tool that says nothing for thirty seconds looks broken. A client that wants updates adds a `progressToken` to the `_meta` of its request. The token is a string or integer and must be unique among the client's active requests. The server may then send `notifications/progress` messages containing that token, a `progress` number, an optional `total` and an optional human-readable `message`. `progress` must increase with every notification, even when the total is unknown, and both numbers may be fractions. Notifications must stop when the request finishes. A server may send none, and both sides should rate-limit. In Python a tool takes a `Context` parameter and calls `await ctx.report_progress(done, total=n, message="...")`, and the client passes `progress_handler=` to `call_tool`. If the client did not ask for progress the call does nothing, so a tool can report unconditionally. A three-step test tool on FastMCP 4.2.11 (MCP SDK 2.3.0), over both a 2025-11-25 and a 2026-07-28 connection, delivered three updates in order each time.

**Cancellation.** A client that gives up on a request sends `notifications/cancelled` with the id of that request and an optional `reason`. How it signals this depends on the transport:

| Transport | How the client cancels |
| --- | --- |
| stdio | It must send the `notifications/cancelled` notification, because there is no per-request stream to close |
| Streamable HTTP | It closes the response stream for that request. The server must treat the disconnect as cancellation, and no notification is sent |

A server should stop the work, free what it holds and send no response for a cancelled request. Cancellation can race with completion, so both sides must cope with a notification that arrives too late and ignore ids they do not know. Everyone should set timeouts on requests and cancel when one runs out, with a maximum even if progress keeps arriving. Servers must not send `notifications/cancelled` for anything except closing a `subscriptions/listen` stream. According to FastMCP docs, the SDK cancels your handler for you: an `async def` tool should clean up in a `finally` block, and a plain `def` tool, which runs in a thread, has to call `anyio.from_thread.check_cancelled()` between units of work to notice. This course does not run a cancellation lab, so treat that paragraph as the specification and the SDK docs speaking, not something observed here.

### Modern elicitation with FastMCP 4

FastMCP 4.2 supports the modern multi-round-trip form of elicitation. The tool returns an `InputRequiredResult` containing an `ElicitRequest`; the client displays the form, then retries the tool with the response and sealed request state. FastMCP's `Client` drives that loop. These protocol result types come from `mcp.types`; the server, client and context are FastMCP APIs.

This is not the old resolver API: `Elicit`, `Resolve` and `ElicitationResult` are not FastMCP 4 APIs. The older `ctx.elicit()` back-channel is for legacy clients and cannot be used for a modern multi-round-trip request. If an application must serve both eras, implement and test the compatibility path explicitly rather than assuming one decorator transparently handles both.

### Lab 4: A checkout that asks before spending

The example asks for a confirmation only when the total exceeds $15. It does not place an order until the client returns an accepted answer.

**Step 1: save this server as `checkout_server.py`.**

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
```

`requestState` is opaque to the client and sealed by FastMCP before it crosses the wire. The tool recomputes the total from its validated arguments on retry; it does not trust the state token as authorization.

**Step 2: let FastMCP's client answer the form.** Save this as `ask_client.py` beside the server and run it with `uv run python ask_client.py`.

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

Expected output:

```text
The server asks: The total is $20.98. Place the order?
Order placed for 2 book(s).
```

The handler returns the form response, the client retries with `inputResponses` and `requestState`, and the server resumes the tool. For production, validate the same business rules on every retry and make irreversible actions idempotent so a repeated request cannot double-charge or double-book.

### Check yourself

1. Why did the specification replace server-initiated requests with returning a question? What does the server no longer have to do?
1. A client receives `resultType: "input_required"` with `inputRequests` and a `requestState`. What must its retry contain, and what must differ from the first request?
1. Why must a server protect `requestState`? Name two things the protection does not give you.
1. A tool needs the user's API key for a weather service. Form mode or URL mode, and why?
1. The user closes the question dialog without pressing any button. Which action does the client send, and how does it differ from decline?
1. A client declared no elicitation capability. What can a tool not do, and what did FastMCP do in the lab?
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
1. `ctx.elicit()` is the legacy server-initiated path and modern multi-round-trip clients have no back-channel for it. Return an `InputRequiredResult` containing an `ElicitRequest`; add a separately tested legacy path if the application must support older clients.

Sources: [Multi Round-Trip Requests, spec 2026-07-28](https://modelcontextprotocol.io/specification/2026-07-28/basic/patterns/mrtr), [Elicitation](https://modelcontextprotocol.io/specification/2026-07-28/client/elicitation), [Roots](https://modelcontextprotocol.io/specification/2026-07-28/client/roots), [Sampling](https://modelcontextprotocol.io/specification/2026-07-28/client/sampling), [Deprecated features](https://modelcontextprotocol.io/specification/2026-07-28/deprecated), [Progress](https://modelcontextprotocol.io/specification/2026-07-28/basic/patterns/progress), [Cancellation](https://modelcontextprotocol.io/specification/2026-07-28/basic/patterns/cancellation), and MCP SDK protocol references: [Elicitation](https://gofastmcp.com/servers/elicitation), [Multi-round-trip requests](https://gofastmcp.com/servers/multi-round-trip).

---

**Runnable code and tests:** [`examples/`](examples/).

[Previous: Module 03 — Server features: tools, resources and prompts](../03-server-features/) · [Next: Module 05 — Transports: stdio and Streamable HTTP](../05-transports/)
