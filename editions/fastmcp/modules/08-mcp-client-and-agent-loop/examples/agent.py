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
