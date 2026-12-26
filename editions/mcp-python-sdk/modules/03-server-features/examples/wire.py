import json
import subprocess
import sys

META = {
    "io.modelcontextprotocol/protocolVersion": "2026-07-28",
    "io.modelcontextprotocol/clientInfo": {"name": "wire", "version": "0.1"},
    "io.modelcontextprotocol/clientCapabilities": {},
}

server = subprocess.Popen(
    [sys.executable, "bookshop_server.py"],
    stdin=subprocess.PIPE,
    stdout=subprocess.PIPE,
    stderr=subprocess.DEVNULL,
    text=True,
    encoding="utf-8",
)
next_id = 0


def call(label: str, method: str, params: dict | None = None) -> dict:
    global next_id
    next_id += 1
    request = {"jsonrpc": "2.0", "id": next_id, "method": method, "params": {**(params or {}), "_meta": META}}
    server.stdin.write(json.dumps(request) + "\n")
    server.stdin.flush()
    reply = json.loads(server.stdout.readline())
    body = reply.get("error") or {k: v for k, v in reply["result"].items() if k != "_meta"}
    print(f"--- {label}\n{json.dumps(body)[:400]}")
    return reply


call("unknown tool", "tools/call", {"name": "no_such_tool", "arguments": {}})
call("bad argument", "tools/call", {"name": "search_books", "arguments": {"query": "x", "limit": 999}})
call("missing argument", "tools/call", {"name": "get_book", "arguments": {}})
call("tool error", "tools/call", {"name": "get_book", "arguments": {"sku": "BK-999"}})
call("resource not found", "resources/read", {"uri": "books://BK-999"})
call("no template matches", "resources/read", {"uri": "nothing://here"})
for uri in [
    "manuals://returns.md",
    "manuals://../bookshop_server.py",
    "manuals://..%2Fbookshop_server.py",
    "manuals://%2E%2E/bookshop_server.py",
    "manuals://sub/../../bookshop_server.py",
    "manuals:///etc/passwd",
]:
    call(uri, "resources/read", {"uri": uri})
call("prompt missing argument", "prompts/get", {"name": "recommend", "arguments": {}})
call("prompt unknown", "prompts/get", {"name": "nope", "arguments": {}})
call("method not found", "tools/delete", {})
server.stdin.close()
server.wait(timeout=10)
