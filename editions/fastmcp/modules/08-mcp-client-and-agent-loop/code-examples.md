# Module 8: Build a client and an agent loop

Code excerpts FastMCP adaptation of `MCP_Course.docx`. Source paragraph numbers refer to the document XML order.
Block excerpts preserve their line breaks; inline code is listed separately. Fragments and sample output are not guaranteed to run on their own.

## Block excerpts

### Excerpt 01 (source paragraph 1131)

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

### Excerpt 02 (source paragraph 1188)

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

### Excerpt 03 (source paragraph 1194)

```bash
uv add anthropic
```

### Excerpt 04 (source paragraph 1197)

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

### Excerpt 05 (source paragraph 1200)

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

### Excerpt 06 (source paragraph 1202)

```json
  [approval asked for delete_note {'note_id': 1}] -> no
model saw (messages, tools): [(1, ['add_note', 'search_notes', 'delete_note', 'export_notes']), (3, ['add_note', 'search_notes', 'delete_note', 'export_notes']), (5, ['add_note', 'search_notes', 'delete_note', 'export_notes'])]
final answer: I saved the note, but you declined deleting it.
notes still in database: ['buy milk']
```

### Excerpt 07 (source paragraph 1205)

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

### Excerpt 08 (source paragraph 1207)

```text
answer: Done.
model: claude-sonnet-5-5 | tools: ['add_note', 'search_notes', 'delete_note', 'export_notes']
add_note tool as sent: {"name": "add_note", "description": "Save a new note and return it with its id.", "input_schema": {"type": "object", "properties": {"text": {"description": "The note itself.", "maxLength": 500, "minLength": 1, "title": "Text", "ty ...
second request, last message: {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "toolu_1", "content": "{\n  \"id\": 1,\n  \"text\": \"buy milk\",\n  \"tags\": []\n}", "is_error": false}]}
```

### Excerpt 09 (source paragraph 1210)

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

### Excerpt 10 (source paragraph 1212)

```text
TypeError: "Could not resolve authentication method. Expected one of api_key, auth_token, or credentials to be set. Or for the `Authorization` header to be explicitly omitted"
```

## Inline code

- Source paragraph 1135, span 1: `tool.name`
- Source paragraph 1136, span 1: `name`
- Source paragraph 1137, span 1: `tool.description`
- Source paragraph 1138, span 1: `description`
- Source paragraph 1139, span 1: `tool.input_schema`
- Source paragraph 1140, span 1: `input_schema`
- Source paragraph 1141, span 1: `tool_use`
- Source paragraph 1141, span 2: `name`
- Source paragraph 1141, span 3: `input`
- Source paragraph 1142, span 1: `client.call_tool(name, input)`
- Source paragraph 1143, span 1: `result.content`
- Source paragraph 1144, span 1: `content`
- Source paragraph 1144, span 2: `tool_result`
- Source paragraph 1145, span 1: `result.is_error`
- Source paragraph 1146, span 1: `is_error`
- Source paragraph 1146, span 2: `tool_result`
- Source paragraph 1147, span 1: `tool_use`
- Source paragraph 1147, span 2: `id`
- Source paragraph 1148, span 1: `tool_use_id`
- Source paragraph 1148, span 2: `tool_result`
- Source paragraph 1149, span 1: `user`
- Source paragraph 1149, span 2: `tool_result`
- Source paragraph 1149, span 3: `tool_use`
- Source paragraph 1149, span 4: `tool_result`
- Source paragraph 1149, span 5: `is_error`
- Source paragraph 1149, span 6: `ToolError`
- Source paragraph 1155, span 1: `destructive_hint`
- Source paragraph 1155, span 2: `approve`
- Source paragraph 1157, span 1: `MAX_TURNS = 8`
- Source paragraph 1164, span 1: `destructive_hint=False`
- Source paragraph 1174, span 1: `https://`
- Source paragraph 1180, span 1: `authorization_token`
- Source paragraph 1189, span 1: `mcp_servers`
- Source paragraph 1189, span 2: `mcp_toolset`
- Source paragraph 1189, span 3: `tools`
- Source paragraph 1189, span 4: `mcp_server_name`
- Source paragraph 1189, span 5: `default_config`
- Source paragraph 1189, span 6: `configs`
- Source paragraph 1189, span 7: `enabled`
- Source paragraph 1189, span 8: `defer_loading`
- Source paragraph 1190, span 1: `anthropic.lib.tools.mcp`
- Source paragraph 1190, span 2: `async_mcp_tool`
- Source paragraph 1193, span 1: `notebook`
- Source paragraph 1195, span 1: `fastmcp==4.2.11`
- Source paragraph 1195, span 2: `anthropic`
- Source paragraph 1195, span 3: `httpx2`
- Source paragraph 1195, span 4: `httpx`
- Source paragraph 1195, span 5: `httpx2`
- Source paragraph 1196, span 1: `agent.py`
- Source paragraph 1196, span 2: `server.py`
- Source paragraph 1198, span 1: `run_agent`
- Source paragraph 1198, span 2: `tool_use`
- Source paragraph 1198, span 3: `if`
- Source paragraph 1198, span 4: `ask`
- Source paragraph 1198, span 5: `approve`
- Source paragraph 1199, span 1: `run_offline.py`
- Source paragraph 1199, span 2: `anthropic`
- Source paragraph 1199, span 3: `Message`
- Source paragraph 1201, span 1: `uv run python run_offline.py`
- Source paragraph 1203, span 1: `delete_note`
- Source paragraph 1204, span 1: `run_wire.py`
- Source paragraph 1204, span 2: `anthropic_ask`
- Source paragraph 1208, span 1: `input_schema`
- Source paragraph 1208, span 2: `tool_result`
- Source paragraph 1208, span 3: `tool_use_id`
- Source paragraph 1208, span 4: `tool_use`
- Source paragraph 1208, span 5: `ctx`
- Source paragraph 1209, span 1: `ANTHROPIC_API_KEY`
- Source paragraph 1209, span 2: `run_real.py`
- Source paragraph 1211, span 1: `uv run python run_real.py "Save a note to buy milk, then show me all my notes"`
- Source paragraph 1213, span 1: `add_note`
- Source paragraph 1213, span 2: `search_notes`
- Source paragraph 1213, span 3: `notes.db`
- Source paragraph 1213, span 4: `env=`
- Source paragraph 1215, span 1: `run_offline.py`
- Source paragraph 1215, span 2: `approve_no`
- Source paragraph 1215, span 3: `True`
- Source paragraph 1216, span 1: `tool_use`
- Source paragraph 1216, span 2: `MAX_TURNS`
- Source paragraph 1217, span 1: `drop_everything`
- Source paragraph 1217, span 2: `tool_result`
- Source paragraph 1217, span 3: `Unknown tool drop_everything.`
- Source paragraph 1217, span 4: `is_error`
- Source paragraph 1221, span 1: `tool_result`
- Source paragraph 1221, span 2: `is_error`
- Source paragraph 1222, span 1: `tool_use_id`
- Source paragraph 1223, span 1: `destructive_hint`
- Source paragraph 1226, span 1: `env=`
- Source paragraph 1228, span 1: `tools/list`
- Source paragraph 1228, span 2: `tools/call`
- Source paragraph 1229, span 1: `name`
- Source paragraph 1229, span 2: `description`
- Source paragraph 1229, span 3: `input_schema`
- Source paragraph 1231, span 1: `tool_result`
- Source paragraph 1231, span 2: `tool_use`
- Source paragraph 1233, span 1: `Message`
- Source paragraph 1234, span 1: `https://`
