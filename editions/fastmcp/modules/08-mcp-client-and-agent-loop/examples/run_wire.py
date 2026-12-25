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
