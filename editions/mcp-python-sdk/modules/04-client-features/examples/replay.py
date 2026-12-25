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
