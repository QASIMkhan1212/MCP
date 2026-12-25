# Module 5: Transports: stdio and Streamable HTTP

Code excerpts extracted from `MCP_Course.docx`. Source paragraph numbers refer to the document XML order.
Block excerpts preserve their line breaks; inline code is listed separately. Fragments and sample output are not guaranteed to run on their own.

## Block excerpts

### Excerpt 01 (source paragraph 0849)

```python
from mcp.server import MCPServer

print("starting up...", flush=True)  # a harmless-looking line

mcp = MCPServer("Noisy")


@mcp.tool()
def ping() -> str:
    """Say pong."""
    print("handling ping", flush=True)
    return "pong"


if __name__ == "__main__":
    mcp.run()
```

### Excerpt 02 (source paragraph 0851)

```python
import json
import subprocess
import sys

server = subprocess.Popen([sys.executable, "noisy_server.py"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, text=True, encoding="utf-8")
meta = {"io.modelcontextprotocol/protocolVersion": "2026-07-28", "io.modelcontextprotocol/clientInfo": {"name": "p", "version": "1"},
        "io.modelcontextprotocol/clientCapabilities": {}}
server.stdin.write(json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "ping", "arguments": {}, "_meta": meta}}) + "\n")
server.stdin.flush()
for number in (1, 2):
    line = server.stdout.readline()
    print(f"stdout line {number}: {line.strip()[:110]}")
    try:
        json.loads(line)
        print("   -> valid JSON")
    except json.JSONDecodeError:
        print("   -> NOT JSON: a client would fail here")
server.stdin.close()
server.wait(timeout=10)
print("stderr:", server.stderr.read().strip()[:200])
```

### Excerpt 03 (source paragraph 0853)

```text
stdout line 1: starting up...
   -> NOT JSON: a client would fail here
stdout line 2: {"jsonrpc":"2.0","id":1,"result":{"content":[{"text":"pong","type":"text"}],"isError":false,"resultType":"comp
   -> valid JSON
stderr: handling ping
```

### Excerpt 04 (source paragraph 0856)

```python
from mcp.server import MCPServer
from mcp.server.mcpserver import Context

mcp = MCPServer("Transports", version="0.1.0")


@mcp.tool()
def add(a: int, b: int) -> int:
    """Add two numbers."""
    return a + b


@mcp.tool()
async def count_to(n: int, ctx: Context) -> str:
    """Count to n, reporting progress after every step."""
    for i in range(1, n + 1):
        await ctx.report_progress(i, total=n, message=f"step {i}")
    return f"counted to {n}"


if __name__ == "__main__":
    mcp.run(transport="streamable-http", host="127.0.0.1", port=8765)
```

### Excerpt 05 (source paragraph 0858)

```python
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
```

### Excerpt 06 (source paragraph 0860)

```text
--- 1. a correct request
HTTP 200  content-type: application/json
{"jsonrpc":"2.0","id":1,"result":{"content":[{"text":"5","type":"text"}],"isError":false,"resultType":"complete","structuredContent":{"result":5},"_meta":{"io.modelcontextprotocol/serverInfo":{"name":"Transports","version":"0.1.0"}}}}
--- 2. Mcp-Name header disagrees with the body
HTTP 400  content-type: application/json
{"jsonrpc":"2.0","id":1,"error":{"code":-32020,"message":"mcp-name header does not match the request body's 'name' parameter"}}
--- 3. Mcp-Method header missing
HTTP 400  content-type: application/json
{"jsonrpc":"2.0","id":1,"error":{"code":-32020,"message":"mcp-method header does not match the request body's method"}}
--- 4. a protocol version the server does not know
HTTP 400  content-type: application/json
{"jsonrpc":"2.0","id":1,"error":{"code":-32022,"message":"Unsupported protocol version","data":{"supported":["2026-07-28"],"requested":"2031-01-01"}}}
--- 5. GET on the MCP endpoint
HTTP 400  content-type: application/json
{"jsonrpc":"2.0","id":null,"error":{"code":-32600,"message":"Bad Request: Missing session ID"}}
--- 6. request from a foreign Origin
HTTP 403  content-type: None
Invalid Origin header
--- 7. a tool that reports progress
HTTP 200  content-type: text/event-stream
event: message
data: {"jsonrpc":"2.0","method":"notifications/progress","params":{"progressToken":"t1","progress":1,"total":2,"message":"step 1"}}

event: message
data: {"jsonrpc":"2.0","method":"notifications/progress","params":{"progressToken":"t1","progress":2,"total":2,"message":"step 2"}}

event: message
data: {"jsonrpc":"2.0","id":1,"result":{"content":[{"text":"counted to 2","type":"text"}],"isError":false,"resultType":"complete","structuredContent":{"result":"counted to 2"},"_meta":{"io.modelcontextprotocol/serverInfo":{"name":"Transports","version":"0.1.0"}}}}
--- 8. an old-style initialize handshake
HTTP 200  content-type: text/event-stream
event: message
data: {"jsonrpc":"2.0","id":1,"result":{"capabilities":{"prompts":{"listChanged":false},"resources":{"listChanged":false,"subscribe":false},"tools":{"listChanged":false}},"protocolVersion":"2025-11-25","serverInfo":{"name":"Transports","version":"0.1.0"}}}
```

### Excerpt 07 (source paragraph 0870)

```python
import anyio

from mcp import Client


async def show(progress: float, total: float | None, message: str | None) -> None:
    print(f"   progress {progress}/{total}: {message}")


async def main() -> None:
    for mode in ("auto", "legacy"):
        async with Client("http://127.0.0.1:8765/mcp", mode=mode) as client:
            print(f"[{mode}] protocol {client.protocol_version}")
            result = await client.call_tool("count_to", {"n": 2}, progress_callback=show)
            print("   result:", result.content[0].text)


anyio.run(main)
```

### Excerpt 08 (source paragraph 0872)

```json
[auto] protocol 2026-07-28
   progress 1.0/2.0: step 1
   progress 2.0/2.0: step 2
   result: counted to 2
[legacy] protocol 2025-11-25
   progress 1.0/2.0: step 1
   progress 2.0/2.0: step 2
   result: counted to 2
```

## Inline code

- Source paragraph 0762, span 1: `Mcp-Method`
- Source paragraph 0762, span 2: `Mcp-Name`
- Source paragraph 0763, span 1: `Origin`
- Source paragraph 0766, span 1: `run()`
- Source paragraph 0780, span 1: `https://example.com/mcp`
- Source paragraph 0788, span 1: `notifications/cancelled`
- Source paragraph 0801, span 1: `print()`
- Source paragraph 0804, span 1: `Content-Type: application/json`
- Source paragraph 0805, span 1: `Content-Type: text/event-stream`
- Source paragraph 0806, span 1: `Accept`
- Source paragraph 0807, span 1: `Last-Event-ID`
- Source paragraph 0807, span 2: `subscriptions/listen`
- Source paragraph 0807, span 3: `X-Accel-Buffering: no`
- Source paragraph 0809, span 1: `Origin`
- Source paragraph 0816, span 1: `MCP-Protocol-Version`
- Source paragraph 0817, span 1: `_meta`
- Source paragraph 0819, span 1: `Mcp-Method`
- Source paragraph 0820, span 1: `method`
- Source paragraph 0822, span 1: `Mcp-Name`
- Source paragraph 0823, span 1: `params.name`
- Source paragraph 0823, span 2: `params.uri`
- Source paragraph 0824, span 1: `tools/call`
- Source paragraph 0824, span 2: `prompts/get`
- Source paragraph 0824, span 3: `resources/read`
- Source paragraph 0825, span 1: `Mcp-Param-{Name}`
- Source paragraph 0826, span 1: `x-mcp-header`
- Source paragraph 0827, span 1: `tools/call`
- Source paragraph 0828, span 1: `HeaderMismatch`
- Source paragraph 0828, span 2: `=?base64?...?=`
- Source paragraph 0828, span 3: `UnsupportedProtocolVersion`
- Source paragraph 0838, span 1: `Mcp-Session-Id`
- Source paragraph 0843, span 1: `Last-Event-ID`
- Source paragraph 0843, span 2: `initialize`
- Source paragraph 0843, span 3: `server/discover`
- Source paragraph 0843, span 4: `Client`
- Source paragraph 0843, span 5: `auto`
- Source paragraph 0845, span 1: `mcp.run(transport="streamable-http")`
- Source paragraph 0845, span 2: `host`
- Source paragraph 0845, span 3: `port`
- Source paragraph 0845, span 4: `streamable_http_path`
- Source paragraph 0845, span 5: `run()`
- Source paragraph 0845, span 6: `MCPServer(...)`
- Source paragraph 0845, span 7: `json_response=True`
- Source paragraph 0845, span 8: `stateless_http=True`
- Source paragraph 0848, span 1: `noisy_server.py`
- Source paragraph 0850, span 1: `noisy_probe.py`
- Source paragraph 0852, span 1: `uv run python noisy_probe.py`
- Source paragraph 0854, span 1: `print`
- Source paragraph 0854, span 2: `print`
- Source paragraph 0854, span 3: `print(..., file=sys.stderr)`
- Source paragraph 0854, span 4: `logging`
- Source paragraph 0855, span 1: `http_server.py`
- Source paragraph 0855, span 2: `uv run python http_server.py`
- Source paragraph 0857, span 1: `probe.py`
- Source paragraph 0857, span 2: `uv run python probe.py`
- Source paragraph 0862, span 1: `resultType: complete`
- Source paragraph 0862, span 2: `_meta`
- Source paragraph 0866, span 1: `Origin`
- Source paragraph 0867, span 1: `progressToken`
- Source paragraph 0867, span 2: `_meta`
- Source paragraph 0868, span 1: `initialize`
- Source paragraph 0869, span 1: `http_client.py`
- Source paragraph 0869, span 2: `uv run python http_client.py`
- Source paragraph 0869, span 3: `Client`
- Source paragraph 0874, span 1: `http_server.py`
- Source paragraph 0874, span 2: `mcp.run(transport="streamable-http", host="127.0.0.1", port=8765, json_response=True)`
- Source paragraph 0874, span 3: `probe.py`
- Source paragraph 0874, span 4: `content-type: application/json`
- Source paragraph 0874, span 5: `{"...","result":{"content":[{"text":"counted to 2"...`
- Source paragraph 0875, span 1: `probe.py`
- Source paragraph 0878, span 1: `print`
- Source paragraph 0880, span 1: `Mcp-Name: delete_everything`
- Source paragraph 0880, span 2: `add`
- Source paragraph 0881, span 1: `Origin`
- Source paragraph 0888, span 1: `application/json`
- Source paragraph 0888, span 2: `text/event-stream`
- Source paragraph 0889, span 1: `HeaderMismatch`
- Source paragraph 0891, span 1: `notifications/cancelled`
- Source paragraph 0892, span 1: `Mcp-Session-Id`
- Source paragraph 0892, span 2: `Last-Event-ID`
