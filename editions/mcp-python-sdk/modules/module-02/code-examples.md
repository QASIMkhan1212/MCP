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

- Source paragraph 0204, span 1: `resultType`
- Source paragraph 0205, span 1: `_meta`
- Source paragraph 0205, span 2: `server/discover`
- Source paragraph 0206, span 1: `initialize`
- Source paragraph 0229, span 1: `id`
- Source paragraph 0229, span 2: `method`
- Source paragraph 0229, span 3: `params`
- Source paragraph 0230, span 1: `id`
- Source paragraph 0230, span 2: `result`
- Source paragraph 0230, span 3: `resultType`
- Source paragraph 0231, span 1: `id`
- Source paragraph 0231, span 2: `error`
- Source paragraph 0231, span 3: `code`
- Source paragraph 0231, span 4: `message`
- Source paragraph 0231, span 5: `data`
- Source paragraph 0232, span 1: `id`
- Source paragraph 0237, span 1: `resultType`
- Source paragraph 0237, span 2: `"complete"`
- Source paragraph 0237, span 3: `"input_required"`
- Source paragraph 0237, span 4: `resultType`
- Source paragraph 0237, span 5: `"complete"`
- Source paragraph 0238, span 1: `id`
- Source paragraph 0240, span 1: `_meta`
- Source paragraph 0241, span 1: `_meta`
- Source paragraph 0244, span 1: `io.modelcontextprotocol/protocolVersion`
- Source paragraph 0246, span 1: `2026-07-28`
- Source paragraph 0247, span 1: `io.modelcontextprotocol/clientCapabilities`
- Source paragraph 0250, span 1: `io.modelcontextprotocol/clientInfo`
- Source paragraph 0253, span 1: `io.modelcontextprotocol/logLevel`
- Source paragraph 0256, span 1: `io.modelcontextprotocol/serverInfo`
- Source paragraph 0256, span 2: `_meta`
- Source paragraph 0256, span 3: `-32602`
- Source paragraph 0257, span 1: `server/discover`
- Source paragraph 0257, span 2: `supportedVersions`
- Source paragraph 0257, span 3: `capabilities`
- Source paragraph 0257, span 4: `instructions`
- Source paragraph 0257, span 5: `ttlMs`
- Source paragraph 0257, span 6: `cacheScope`
- Source paragraph 0259, span 1: `UnsupportedProtocolVersionError`
- Source paragraph 0259, span 2: `-32022`
- Source paragraph 0261, span 1: `MissingRequiredClientCapabilityError`
- Source paragraph 0261, span 2: `-32021`
- Source paragraph 0261, span 3: `data.requiredCapabilities`
- Source paragraph 0261, span 4: `extensions`
- Source paragraph 0261, span 5: `io.modelcontextprotocol/tasks`
- Source paragraph 0267, span 1: `cart_id`
- Source paragraph 0272, span 1: `-32700`
- Source paragraph 0275, span 1: `-32600`
- Source paragraph 0278, span 1: `-32601`
- Source paragraph 0281, span 1: `-32602`
- Source paragraph 0283, span 1: `_meta`
- Source paragraph 0284, span 1: `-32603`
- Source paragraph 0287, span 1: `-32020`
- Source paragraph 0290, span 1: `-32021`
- Source paragraph 0293, span 1: `-32022`
- Source paragraph 0296, span 1: `-32020`
- Source paragraph 0296, span 2: `-32099`
- Source paragraph 0296, span 3: `-32000`
- Source paragraph 0296, span 4: `-32019`
- Source paragraph 0296, span 5: `-32002`
- Source paragraph 0296, span 6: `-32602`
- Source paragraph 0296, span 7: `-32042`
- Source paragraph 0298, span 1: `initialize`
- Source paragraph 0298, span 2: `notifications/initialized`
- Source paragraph 0300, span 1: `tools/call`
- Source paragraph 0300, span 2: `_meta`
- Source paragraph 0300, span 3: `server/discover`
- Source paragraph 0305, span 1: `initialize`
- Source paragraph 0305, span 2: `notifications/initialized`
- Source paragraph 0306, span 1: `server/discover`
- Source paragraph 0309, span 1: `-32022`
- Source paragraph 0312, span 1: `server/discover`
- Source paragraph 0314, span 1: `Mcp-Session-Id`
- Source paragraph 0317, span 1: `sampling/createMessage`
- Source paragraph 0317, span 2: `elicitation/create`
- Source paragraph 0317, span 3: `roots/list`
- Source paragraph 0320, span 1: `ping`
- Source paragraph 0320, span 2: `logging/setLevel`
- Source paragraph 0323, span 1: `resultType`
- Source paragraph 0324, span 1: `resultType`
- Source paragraph 0326, span 1: `-32002`
- Source paragraph 0327, span 1: `-32602`
- Source paragraph 0330, span 1: `server/discover`
- Source paragraph 0331, span 1: `server/discover`
- Source paragraph 0331, span 2: `initialize`
- Source paragraph 0333, span 1: `Client`
- Source paragraph 0333, span 2: `mode="auto"`
- Source paragraph 0333, span 3: `server/discover`
- Source paragraph 0333, span 4: `initialize`
- Source paragraph 0333, span 5: `MCPServer`
- Source paragraph 0335, span 1: `mcp`
- Source paragraph 0335, span 2: `uv`
- Source paragraph 0338, span 1: `hello_server.py`
- Source paragraph 0340, span 1: `hand_client.py`
- Source paragraph 0342, span 1: `add`
- Source paragraph 0342, span 2: `5`
- Source paragraph 0346, span 1: `initialize`
- Source paragraph 0346, span 2: `resultType`
- Source paragraph 0346, span 3: `serverInfo`
- Source paragraph 0346, span 4: `_meta`
- Source paragraph 0350, span 1: `_meta`
- Source paragraph 0350, span 2: `-32602`
- Source paragraph 0351, span 1: `protocolVersion`
- Source paragraph 0351, span 2: `META`
- Source paragraph 0351, span 3: `1900-01-01`
- Source paragraph 0351, span 4: `-32022`
- Source paragraph 0351, span 5: `["2026-07-28"]`
- Source paragraph 0352, span 1: `add`
- Source paragraph 0352, span 2: `"a": "x"`
- Source paragraph 0352, span 3: `"isError": true`
- Source paragraph 0355, span 1: `_meta`
- Source paragraph 0356, span 1: `protocolVersion`
- Source paragraph 0356, span 2: `1900-01-01`
- Source paragraph 0357, span 1: `"resultType": "complete"`
- Source paragraph 0359, span 1: `initialize`
- Source paragraph 0362, span 1: `io.modelcontextprotocol/protocolVersion`
- Source paragraph 0362, span 2: `io.modelcontextprotocol/clientCapabilities`
- Source paragraph 0363, span 1: `UnsupportedProtocolVersionError`
- Source paragraph 0363, span 2: `-32022`
- Source paragraph 0363, span 3: `data.supported`
- Source paragraph 0366, span 1: `initialized`
- Source paragraph 0367, span 1: `server/discover`
- Source paragraph 0367, span 2: `initialize`
