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
