# Module 8: Build a client and an agent loop

*FastMCP 4.x edition · Module 8 of 13*

Until now Claude Code and Claude Desktop have been the host, and you only built servers. In this module you build the other half: a small host of your own. It connects to a server, shows the model the server's tools, runs the tools the model asks for, and feeds the results back until the model is done. That loop is what every MCP-capable assistant does, and writing it once removes most of the mystery from the whole protocol.

There is also a shortcut where Anthropic's API connects to a server for you. You will learn when that fits and when it does not.

### Goals

By the end of this module you can:

- explain the agent loop and which part of it MCP provides and which part the model API provides;
- translate MCP tool definitions into the Messages API format and tool results back;
- write a host that asks for approval before a destructive tool runs, caps its turns and caps tool output;
- test the whole loop without a model, using a scripted stand-in, and check the real HTTP request without a network;
- choose between your own client and the API's MCP connector.

### The loop

MCP does not call the model, and the model does not speak MCP. The host sits between them and translates. Here is one run of the loop:

```text
host                          model API                      MCP server
 |  list_tools() ------------------------------------------->  |
 |  <------------------------------------- tool definitions -- |
 |  messages + tools --------->|                               |
 |  <--- stop_reason: tool_use, block: add_note({...}) --------|
 |  call_tool("add_note", {...}) ----------------------------> |
 |  <-------------------------------------- CallToolResult --- |
 |  messages + tool_result --->|                               |
 |  <--- stop_reason: end_turn, text: "Saved." ---             |
```

The host repeats the middle until the model stops asking for tools. Every part of the translation is small:

| MCP side | Messages API side |
| --- | --- |
| `tool.name` | the tool's `name` |
| `tool.description` | the tool's `description` |
| `tool.input_schema` | the tool's `input_schema`, unchanged, because both are JSON Schema |
| a `tool_use` block with `name` and `input` | `client.call_tool(name, input)` |
| `result.content` (text blocks) | the `content` of a `tool_result` block |
| `result.is_error` | `is_error` on the `tool_result` block |
| the model's `tool_use` block `id` | `tool_use_id` on the `tool_result`, so the model can match answer to request |

Two details in that table matter. First, the tool results go back in one `user` message, with one `tool_result` block per `tool_use` block the model produced. Second, a tool that failed is not an exception in your host: it is a `tool_result` with `is_error` set, so the model reads the problem and tries again. That is the same design as Module 7's `ToolError`, seen from the other side.

### What a host is responsible for

The loop is easy. The responsibilities around it are what make a host safe, and they are your job, not the server's:

| Responsibility | What the lab does about it |
| --- | --- |
| Do not run destructive tools without asking | Reads `destructive_hint` from the tool's annotations and calls an `approve` function first. A refusal goes back to the model as an error result |
| Do not loop forever | `MAX_TURNS = 8`, then stop with an honest message |
| Do not flood the model's context | Truncates any tool result over 20,000 characters |
| Handle a tool name the model invented | Returns an error result instead of crashing |
| Treat tool output as untrusted | The loop never gives tool text more authority than any other text. Module 10 explains why this matters |

Annotations are hints. A server can claim `destructive_hint=False` for a tool that deletes things, so a hint decides when to ask a person, never whether a tool is safe.

### Two ways to give Claude your tools

|  | Your own client (this lab) | The API's MCP connector |
| --- | --- | --- |
| Who connects to the server | Your code | Anthropic's API, on your behalf |
| Servers it can reach | stdio, local, private, anything your code can start or reach | A publicly reachable `https://` URL only. No local stdio servers |
| MCP features | Everything the SDK supports | Tool calls only |
| Authorization | Your client does the OAuth flow | You obtain the token yourself and pass it as `authorization_token` |
| Control over each call | Full: approvals, logging, truncation, retries | The API runs the calls; you configure which tools are enabled |
| Setup | A loop like the one below | A request parameter and a beta header |

The connector looks like this in the request. It was taken from Anthropic's documentation and not run here, because it needs a public server and an API key:

```text
response = client.beta.messages.create(
    model="claude-sonnet-5-5",
    max_tokens=1000,
    messages=[{"role": "user", "content": "What tools do you have available?"}],
    mcp_servers=[
        {
            "type": "url",
            "url": "https://your-server.example.com/mcp",
            "name": "example-mcp",
            "authorization_token": "YOUR_TOKEN",
        }
    ],
    tools=[{"type": "mcp_toolset", "mcp_server_name": "example-mcp"}],
    betas=["mcp-client-2025-11-20"],
)
```

Each server in `mcp_servers` must be used by exactly one `mcp_toolset` in `tools`, whose `mcp_server_name` matches. Per-tool settings go in the toolset's `default_config` and `configs`, for example `enabled` and `defer_loading`. The documentation page also says the connector is not covered by zero data retention arrangements. Beta header names change over time, so check the connector page before you copy this. Choose your own client when the server is local or private, when you need approvals, or when you need more than tools. Choose the connector for a quick integration with a public, tools-only server.

The Anthropic FastMCP also ships helpers in `anthropic.lib.tools.mcp` (`async_mcp_tool` and others) that convert MCP tools for its tool runner. They exist in the installed version, but this course writes the loop by hand because the hand-written version is how you learn what the helper hides. I did not run the helpers.

### Lab 8: Your own agent host

You will build a host on top of the Notebook server from Lab 7. It has four testable layers: the loop, a scripted stand-in for the model, a mock of the real HTTP API, and a real run that needs your own API key. Everything except the last was run on FastMCP 4.2.11 (MCP SDK 2.3.0) with anthropic 2.19.0.

**Step 1: add the Anthropic SDK.** In your `notebook` project folder from Lab 7:

```bash
uv add anthropic
```

uv keeps `fastmcp==4.2.11` and adds `anthropic`. Both packages pull in an HTTP library. As of these versions both use `httpx2`, the successor to `httpx` that the MCP SDK's docs mention, and that is why the mock in Step 4 imports `httpx2`.

**Step 2: write the loop.** Save this as `agent.py` next to `server.py`:

```python
import json
from collections.abc import Awaitable, Callable
from typing import Any

import anthropic
from anthropic.types import Message

from fastmcp import Client
from mcp.types import CallToolResult, TextContent, Tool

MODEL = "claude-sonnet-5-5"
MAX_TURNS = 8
MAX_RESULT_CHARS = 20_000

# A "model" is anything that takes the conversation and the tool list and returns a Message.
Ask = Callable[[list[dict[str, Any]], list[dict[str, Any]]], Awaitable[Message]]
Approve = Callable[[Tool, dict[str, Any]], Awaitable[bool]]


def to_api_tool(tool: Tool) -> dict[str, Any]:
    """Translate an MCP tool definition into the shape the Messages API expects."""
    return {"name": tool.name, "description": tool.description or "", "input_schema": tool.input_schema}


def result_text(result: CallToolResult) -> str:
    """Flatten a tool result into text for the model, and cap its size."""
    parts = [b.text for b in result.content if isinstance(b, TextContent)]
    if not parts and result.structured_content is not None:
        parts = [json.dumps(result.structured_content)]
    text = "\n".join(parts) or "(the tool returned no text)"
    if len(text) > MAX_RESULT_CHARS:
        text = text[:MAX_RESULT_CHARS] + "\n[truncated]"
    return text


def anthropic_ask(**client_options: Any) -> Ask:
    api = anthropic.AsyncAnthropic(**client_options)  # reads ANTHROPIC_API_KEY from the environment

    async def ask(messages: list[dict[str, Any]], tools: list[dict[str, Any]]) -> Message:
        return await api.messages.create(model=MODEL, max_tokens=1024, tools=tools, messages=messages)

    return ask


async def run_agent(client: Client, ask: Ask, prompt: str, approve: Approve) -> str:
    listed = await client.list_tools()
    by_name = {t.name: t for t in listed}
    api_tools = [to_api_tool(t) for t in listed]
    messages: list[dict[str, Any]] = [{"role": "user", "content": prompt}]

    for _ in range(MAX_TURNS):
        reply = await ask(messages, api_tools)
        messages.append({"role": "assistant", "content": reply.content})

        if reply.stop_reason != "tool_use":
            return "".join(b.text for b in reply.content if b.type == "text")

        results: list[dict[str, Any]] = []
        for block in reply.content:
            if block.type != "tool_use":
                continue
            tool = by_name.get(block.name)
            if tool is None:
                outcome, is_error = f"Unknown tool {block.name}.", True
            elif tool.annotations and tool.annotations.destructive_hint and not await approve(tool, block.input):
                outcome, is_error = "The user declined to run this tool.", True
            else:
                result = await client.call_tool(block.name, block.input, raise_on_error=False)
                outcome, is_error = result_text(result), bool(result.is_error)
            results.append({"type": "tool_result", "tool_use_id": block.id, "content": outcome, "is_error": is_error})
        messages.append({"role": "user", "content": results})

    return f"Stopped after {MAX_TURNS} turns without a final answer."
```

Read `run_agent` top to bottom. It lists the server's tools once and translates them. Each turn it asks the model, stores the model's reply in the conversation, and returns the text when the model is not asking for a tool. Otherwise it answers every `tool_use` block, with the three possible outcomes visible in the `if`: an unknown name, a destructive tool the person refused, or a real call. `ask` and `approve` are parameters, not hard-coded, which is what makes the next two steps possible. The model is just a function from conversation to message.

**Step 3: run it without any model.** Save this as `run_offline.py`. It builds a pretend model that returns three prepared replies: save a note, try to delete it, then give a final answer. The replies are real `anthropic` `Message` objects, so the loop sees the same types it would see from the API.

```python
import anyio
from anthropic.types import Message, TextBlock, ToolUseBlock, Usage

from fastmcp import Client

from agent import run_agent
from server import mcp


def message(*blocks, stop_reason):
    return Message(id="msg_fake", type="message", role="assistant", model="scripted", content=list(blocks),
                   stop_reason=stop_reason, stop_sequence=None, usage=Usage(input_tokens=0, output_tokens=0))


def scripted(*replies):
    """A pretend model that returns the prepared replies in order and records what it was shown."""
    queue, seen = list(replies), []

    async def ask(messages, tools):
        seen.append((len(messages), [t["name"] for t in tools]))
        return queue.pop(0)

    ask.seen = seen
    return ask


async def approve_no(tool, args):
    print(f"  [approval asked for {tool.name} {args}] -> no")
    return False


async def main():
    ask = scripted(
        message(TextBlock(type="text", text="Saving that."), ToolUseBlock(type="tool_use", id="toolu_1", name="add_note", input={"text": "buy milk"}), stop_reason="tool_use"),
        message(ToolUseBlock(type="tool_use", id="toolu_2", name="delete_note", input={"note_id": 1}), stop_reason="tool_use"),
        message(TextBlock(type="text", text="I saved the note, but you declined deleting it."), stop_reason="end_turn"),
    )
    async with Client(mcp) as client:
        answer = await run_agent(client, ask, "Save 'buy milk' then delete it.", approve_no)
        left = await client.call_tool("search_notes", {"query": "milk"})
    print("model saw (messages, tools):", ask.seen)
    print("final answer:", answer)
    print("notes still in database:", [n["text"] for n in left.structured_content["result"]])

anyio.run(main)
```

Run `uv run python run_offline.py`. The lines that matter:

```json
  [approval asked for delete_note {'note_id': 1}] -> no
model saw (messages, tools): [(1, ['add_note', 'search_notes', 'delete_note', 'export_notes']), (3, ['add_note', 'search_notes', 'delete_note', 'export_notes']), (5, ['add_note', 'search_notes', 'delete_note', 'export_notes'])]
final answer: I saved the note, but you declined deleting it.
notes still in database: ['buy milk']
```

The database log lines also appear, on stderr. Read the result against the loop. The pretend model was shown 1 message, then 3 (the original, its own reply and the tool result), then 5, and it saw all four tools every time. The destructive `delete_note` triggered the approval question, the answer was no, and the note is still in the database. The run needed no key and no network, so you can put this exact pattern in a test suite.

**Step 4: check the real request.** The scripted model skips the real API client, so the next script keeps it and replaces only the network. Save this as `run_wire.py`. It points the real `anthropic_ask` at a fake HTTP server that answers with two canned replies, and prints what your host sent.

```python
import json

import anyio
import httpx2 as httpx

from fastmcp import Client

from agent import anthropic_ask, run_agent
from server import mcp

requests = []
replies = [
    {"id": "msg_1", "type": "message", "role": "assistant", "model": "claude-sonnet-5-5", "stop_reason": "tool_use", "stop_sequence": None,
     "content": [{"type": "tool_use", "id": "toolu_1", "name": "add_note", "input": {"text": "buy milk"}}], "usage": {"input_tokens": 1, "output_tokens": 1}},
    {"id": "msg_2", "type": "message", "role": "assistant", "model": "claude-sonnet-5-5", "stop_reason": "end_turn", "stop_sequence": None,
     "content": [{"type": "text", "text": "Done."}], "usage": {"input_tokens": 1, "output_tokens": 1}},
]


def handler(request: httpx.Request) -> httpx.Response:
    requests.append(json.loads(request.content))
    return httpx.Response(200, json=replies.pop(0))


async def deny(tool, args):
    return False


async def main():
    ask = anthropic_ask(api_key="not-a-real-key", http_client=httpx.AsyncClient(transport=httpx.MockTransport(handler)))
    async with Client(mcp) as client:
        print("answer:", await run_agent(client, ask, "Save 'buy milk'.", deny))
    first, second = requests
    print("model:", first["model"], "| tools:", [t["name"] for t in first["tools"]])
    print("add_note tool as sent:", json.dumps(first["tools"][0])[:230], "...")
    print("second request, last message:", json.dumps(second["messages"][-1]))

anyio.run(main)
```

```text
answer: Done.
model: claude-sonnet-5-5 | tools: ['add_note', 'search_notes', 'delete_note', 'export_notes']
add_note tool as sent: {"name": "add_note", "description": "Save a new note and return it with its id.", "input_schema": {"type": "object", "properties": {"text": {"description": "The note itself.", "maxLength": 500, "minLength": 1, "title": "Text", "ty ...
second request, last message: {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "toolu_1", "content": "{\n  \"id\": 1,\n  \"text\": \"buy milk\",\n  \"tags\": []\n}", "is_error": false}]}
```

This is the proof that the translation is right at the byte level. The `input_schema` is the server's own schema, with the 500-character limit from Lab 7 intact. The second request ends with a `tool_result` whose `tool_use_id` matches the model's `tool_use` id. The `ctx` parameter from Lab 7 is not in the schema, as promised. The log lines from the HTTP library are also printed.

**Step 5: run it for real.** This step needs your own API key and spends a little of your API credit, so it is the one part I could not run for you. Create a key in the Anthropic Console, then set it in your shell as `ANTHROPIC_API_KEY`. Never paste a key into a file you might commit. Save this as `run_real.py`. This version launches the server as a subprocess over stdio, exactly as Claude Desktop does, and asks you in the terminal before any destructive call:

```python
import os
import sys

import anyio

from fastmcp import Client
from fastmcp.client.transports import StdioTransport

from agent import anthropic_ask, run_agent


async def approve_by_asking(tool, args) -> bool:
    answer = await anyio.to_thread.run_sync(input, f"Allow {tool.name} {args}? [y/N] ")
    return answer.strip().lower() == "y"


async def main(prompt: str) -> None:
    server = StdioTransport(
        command="uv",
        args=["run", "server.py"],
        env={"NOTEBOOK_DB": os.path.abspath("notes.db")},
    )
    async with Client(server) as client:
        print(await run_agent(client, anthropic_ask(), prompt, approve_by_asking))


anyio.run(main, " ".join(sys.argv[1:]) or "What notes do I have?")
```

Run `uv run python run_real.py "Save a note to buy milk, then show me all my notes"`. What I verified without a key: the stdio launch works (the server starts, lists its four tools and accepts a call), and with no key set the script stops with this error rather than doing anything:

```text
TypeError: "Could not resolve authentication method. Expected one of api_key, auth_token, or credentials to be set. Or for the `Authorization` header to be explicitly omitted"
```

What I could not verify is the model's real behaviour, so your output will differ from any example. A good model will call `add_note` and then `search_notes`, and you will watch the notes accumulate in `notes.db`. Notice the `env=` argument. The server subprocess does not inherit your environment, only a small allow-list, so the database path has to be passed explicitly. That is a security feature, and it is also why a server that works in your terminal can fail under a host.

**Step 6: experiments.**

**Experiment 1: remove the approval.** In `run_offline.py` change `approve_no` to return `True` and run it again. The note is deleted and the final database is empty. That one line is the whole difference between a host that protects its user and one that does not.

**Experiment 2: a model that never stops.** Make the scripted model return the same `tool_use` reply 20 times. The loop ends after 8 turns with the message that it stopped without a final answer. Without `MAX_TURNS` a confused model could run up your bill.

**Experiment 3: an invented tool.** Make the scripted model call a tool named `drop_everything`. Print the `tool_result` that the loop builds. The model receives `Unknown tool drop_everything.` with `is_error` set, instead of your program crashing.

### Check yourself

1. Which parts of the agent loop does MCP define, and which does it not?
1. How does an MCP tool definition become a Messages API tool?
1. Why does a failed tool call go back as a `tool_result` with `is_error` instead of raising an exception in the host?
1. What does `tool_use_id` do?
1. Why does the lab check `destructive_hint`, and why is the hint not enough to make a tool safe?
1. Why can the scripted model and the mocked HTTP server test the loop without an API key?
1. Name three limits of the API's MCP connector compared with your own client.
1. Why did the stdio server in Step 5 need `env=`?

Answers (cover them while you work):

1. MCP defines how the host discovers tools (`tools/list`) and calls them (`tools/call`) and what comes back. It does not define how a model is called, how tool definitions reach the model or when to stop. The host writes those.
1. Copy `name`, `description` and `input_schema`. Both sides use JSON Schema, so the schema needs no conversion.
1. A failed call is information the model can act on, such as a wrong id. The model reads the error text and tries again. Raising would end the whole conversation for something recoverable.
1. It ties each `tool_result` to the `tool_use` request it answers, so the model knows which answer belongs to which call, especially when it asks for several tools in one turn.
1. The hint tells the host when to ask a person before running the tool. It is a claim made by the server, which may be wrong or dishonest, so it cannot prove that a tool is safe.
1. The loop only needs something that returns a `Message`. A scripted function returns the same types the real client does, and the mock HTTP transport sits below the real client, so no network or key is used.
1. It reaches only public `https://` servers, so no local stdio servers. It supports only tool calls, not resources or prompts. You give it an OAuth token yourself and handle refreshing, and you have less control over each call.
1. A stdio server gets only a small allow-list of your environment variables, not the whole environment. The database path therefore has to be passed explicitly.

Sources: [MCP SDK protocol reference: The Client](https://github.com/modelcontextprotocol/python-sdk/blob/main/docs/client/index.md), [Client transports](https://github.com/modelcontextprotocol/python-sdk/blob/main/docs/client/transports.md), [Client callbacks](https://github.com/modelcontextprotocol/python-sdk/blob/main/docs/client/callbacks.md), [Anthropic: MCP connector](https://platform.claude.com/docs/en/agents-and-tools/mcp-connector). The loop, the scripted run and the mocked-HTTP run were executed on FastMCP 4.2.11 (MCP SDK 2.3.0) with anthropic 2.19.0; the real-model run and the connector example were not.

---

**Runnable code and tests:** [`examples/`](examples/).

[Previous: Module 07 — Build a real Python server](../07-python-server/) · [Next: Module 09 — Remote servers and authorization](../09-remote-authorization/)
