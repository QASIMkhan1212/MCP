import json
import urllib.error
import urllib.request

URL = "http://127.0.0.1:8765/mcp"
META = {
    "io.modelcontextprotocol/protocolVersion": "2026-07-28",
    "io.modelcontextprotocol/clientInfo": {"name": "probe", "version": "0.1"},
    "io.modelcontextprotocol/clientCapabilities": {},
}
GOOD = {
    "Content-Type": "application/json",
    "Accept": "application/json, text/event-stream",
    "MCP-Protocol-Version": "2026-07-28",
    "Mcp-Method": "tools/call",
    "Mcp-Name": "add",
}


def body(params: dict) -> bytes:
    meta = {**META, **params.pop("_meta", {})}
    return json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {**params, "_meta": meta}}).encode()


def send(label: str, data: bytes | None, headers: dict, method: str = "POST") -> None:
    print(f"--- {label}")
    request = urllib.request.Request(URL, data=data, headers=headers, method=method)
    try:
        response = urllib.request.urlopen(request, timeout=10)
    except urllib.error.HTTPError as error:
        response = error
    text = response.read().decode("utf-8").strip()
    print(f"HTTP {response.status}  content-type: {response.headers.get('content-type')}")
    print(text[:700] if text else "(empty body)")


add = body({"name": "add", "arguments": {"a": 2, "b": 3}})
send("1. a correct request", add, GOOD)
send("2. Mcp-Name header disagrees with the body", add, {**GOOD, "Mcp-Name": "count_to"})
send("3. Mcp-Method header missing", add, {k: v for k, v in GOOD.items() if k != "Mcp-Method"})
future = body({"name": "add", "arguments": {"a": 2, "b": 3}, "_meta": {"io.modelcontextprotocol/protocolVersion": "2031-01-01"}})
send("4. a protocol version the server does not know", future, {**GOOD, "MCP-Protocol-Version": "2031-01-01"})
send("5. GET on the MCP endpoint", None, {"Accept": "text/event-stream"}, method="GET")
send("6. request from a foreign Origin", add, {**GOOD, "Origin": "https://evil.example"})
count = body({"name": "count_to", "arguments": {"n": 2}, "_meta": {"progressToken": "t1"}})
send("7. a tool that reports progress", count, {**GOOD, "Mcp-Name": "count_to"})

legacy = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-11-25", "capabilities": {}, "clientInfo": {"name": "old", "version": "1"}}}).encode()
send("8. an old-style initialize handshake", legacy, {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"})
