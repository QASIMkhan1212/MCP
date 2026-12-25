# Module 2: Architecture and the protocol on the wire

Code excerpts extracted from `MCP_Course.docx`. Source paragraph numbers refer to the document XML order.
Block excerpts preserve their line breaks; inline code is listed separately. Fragments and sample output are not guaranteed to run on their own.

## Block excerpts

### Excerpt 01 (source paragraph 0234)

```json
{"jsonrpc": "2.0", "id": 3, "method": "tools/call",
 "params": {"name": "add", "arguments": {"a": 2, "b": 3},
  "_meta": {"io.modelcontextprotocol/protocolVersion": "2026-07-28",
            "io.modelcontextprotocol/clientInfo": {"name": "hand", "version": "0.1"},
            "io.modelcontextprotocol/clientCapabilities": {}}}}
```

### Excerpt 02 (source paragraph 0236)

```json
{"jsonrpc": "2.0", "id": 3,
 "result": {"resultType": "complete",
            "content": [{"type": "text", "text": "5"}],
            "structuredContent": {"result": 5}, "isError": false,
            "_meta": {"io.modelcontextprotocol/serverInfo": {"name": "Hello", "version": "0.1.0"}}}}
```

### Excerpt 03 (source paragraph 0258)

```json
{"jsonrpc": "2.0", "id": 1,
 "result": {"resultType": "complete",
            "supportedVersions": ["2026-07-28"],
            "capabilities": {"tools": {"listChanged": true},
                             "resources": {"listChanged": true, "subscribe": true},
                             "prompts": {"listChanged": true}},
            "ttlMs": 0, "cacheScope": "private",
            "_meta": {"io.modelcontextprotocol/serverInfo": {"name": "Hello", "version": "0.1.0"}}}}
```

### Excerpt 04 (source paragraph 0260)

```json
{"jsonrpc": "2.0", "id": 1,
 "error": {"code": -32022, "message": "Unsupported protocol version",
           "data": {"supported": ["2026-07-28"], "requested": "1900-01-01"}}}
```

### Excerpt 05 (source paragraph 0337)

```bash
uv init mcp-lab
cd mcp-lab
uv add "mcp>=2,<3"
```

### Excerpt 06 (source paragraph 0339)

```python
from mcp.server.mcpserver import MCPServer

mcp = MCPServer("Hello", version="0.1.0")


@mcp.tool()
def add(a: int, b: int) -> int:
    """Add two integers."""
    return a + b


@mcp.resource("greeting://{name}")
def greeting(name: str) -> str:
    """A personalised greeting."""
    return f"Hello, {name}!"


@mcp.prompt()
def review(code: str) -> str:
    """Ask the model to review a piece of code."""
    return f"Please review this code and list any bugs:\n\n{code}"


if __name__ == "__main__":
    mcp.run()
```

### Excerpt 07 (source paragraph 0341)

```python
import json
import subprocess
import sys

MODE = sys.argv[1] if len(sys.argv) > 1 else "modern"

META = {
    "io.modelcontextprotocol/protocolVersion": "2026-07-28",
    "io.modelcontextprotocol/clientInfo": {"name": "hand", "version": "0.1"},
    "io.modelcontextprotocol/clientCapabilities": {},
}

server = subprocess.Popen(
    [sys.executable, "hello_server.py"],
    stdin=subprocess.PIPE,
    stdout=subprocess.PIPE,
    text=True,
    encoding="utf-8",
)


def send(message: dict, expect_reply: bool = True) -> None:
    line = json.dumps(message)
    print(">>>", line)
    server.stdin.write(line + "\n")
    server.stdin.flush()
    if expect_reply:
        print("<<<", json.dumps(json.loads(server.stdout.readline()), indent=2))


def modern(id_: int, method: str, params: dict | None = None) -> dict:
    return {
        "jsonrpc": "2.0",
        "id": id_,
        "method": method,
        "params": {**(params or {}), "_meta": META},
    }


if MODE == "modern":
    send(modern(1, "server/discover"))
    send(modern(2, "tools/list"))
    send(modern(3, "tools/call", {"name": "add", "arguments": {"a": 2, "b": 3}}))
else:
    send({"jsonrpc": "2.0", "id": 1, "method": "initialize",
          "params": {"protocolVersion": "2025-11-25", "capabilities": {},
                     "clientInfo": {"name": "hand", "version": "0.1"}}})
    send({"jsonrpc": "2.0", "method": "notifications/initialized"}, expect_reply=False)
    send({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    send({"jsonrpc": "2.0", "id": 3, "method": "tools/call",
          "params": {"name": "add", "arguments": {"a": 2, "b": 3}}})

server.stdin.close()  # end of input tells a stdio server to shut down
server.wait(timeout=10)
```

### Excerpt 08 (source paragraph 0343)

```bash
uv run python hand_client.py modern
```

### Excerpt 09 (source paragraph 0345)

```bash
uv run python hand_client.py legacy
```

### Excerpt 10 (source paragraph 0347)

```json
{"jsonrpc": "2.0", "id": 1,
 "result": {"protocolVersion": "2025-11-25",
            "capabilities": {"tools": {"listChanged": false},
                             "resources": {"listChanged": false, "subscribe": false},
                             "prompts": {"listChanged": false}},
            "serverInfo": {"name": "Hello", "version": "0.1.0"}}}
```

## Inline code
