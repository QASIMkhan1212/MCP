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
