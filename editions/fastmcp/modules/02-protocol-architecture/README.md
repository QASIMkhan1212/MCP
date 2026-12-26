# Module 2: Architecture and the protocol on the wire

*FastMCP 4.x edition · Module 2 of 13*

MCP connects a host application to servers through one client per server, and the two sides exchange JSON-RPC 2.0 messages. In the current specification, 2026-07-28, every request is self-contained: there is no handshake and no session.

### Goals

By the end of this module you can:

- name the host, client and server, and say which one creates which;
- separate the data layer from the transport layer;
- read the four JSON-RPC message shapes MCP uses, including the required `resultType`;
- explain how version and capabilities travel in `_meta` on every request, and what `server/discover` is for;
- recognize the legacy `initialize` handshake and know when you will still meet it.

### The three roles

| Role | What it is | Examples |
| --- | --- | --- |
| Host | The AI application. It creates and coordinates clients, enforces consent and security policy, and decides how the model is used | Claude Desktop, Claude Code, Visual Studio Code |
| Client | A component inside the host that keeps a dedicated connection to exactly one server | One client object per connected server |
| Server | A program that provides context to clients, running on your machine or remotely | A local filesystem server, Sentry's remote server |

The client-to-server relationship is strictly one to one, so a host connected to three servers runs three clients ([spec architecture](https://modelcontextprotocol.io/specification/2026-07-28/architecture), [architecture overview](https://modelcontextprotocol.io/docs/2026-07-28/learn/architecture)). Local servers on stdio usually serve one client; remote servers on Streamable HTTP usually serve many.

![host, clients and servers · 1 host, 3 clients, 3 servers](../../assets/image3.png)

The host is the AI application you use. It creates one client for each server, and MCP is only the double-headed arrows between each client and its server. The link to the model provider is not part of MCP.

The spec lists four design principles behind this split: servers are easy to build, servers are composable, servers cannot read the whole conversation or see into each other, and features are added progressively. The third is why the host, not the server, holds the conversation and enforces boundaries.

### Two layers

The data layer defines what the messages mean: JSON-RPC 2.0 requests, discovery, the server features (tools, resources, prompts), the client feature elicitation, and utilities such as notifications and progress.

The transport layer defines how the messages travel. MCP has two transports: stdio, which uses a local process's input and output streams, and Streamable HTTP, which uses HTTP POST with optional Server-Sent Events for streaming. The same JSON messages cross either one ([architecture overview](https://modelcontextprotocol.io/docs/2026-07-28/learn/architecture)).

### The four message shapes

Every message is JSON-RPC 2.0 ([base protocol](https://modelcontextprotocol.io/specification/2026-07-28/basic)):

1. Request: sent by the client to start an operation. It has an `id` (a string or integer, never null), a `method` and optional `params`.
1. Result response: carries the same `id` and a `result` object, which must include a `resultType` field.
1. Error response: carries the same `id` and an `error` with an integer `code`, a `message` and optional `data`.
1. Notification: a one-way message with no `id`. The receiver never replies.

Here is a real request and result, captured from the lab server you will build below:

```json
{"jsonrpc": "2.0", "id": 3, "method": "tools/call",
 "params": {"name": "add", "arguments": {"a": 2, "b": 3},
  "_meta": {"io.modelcontextprotocol/protocolVersion": "2026-07-28",
            "io.modelcontextprotocol/clientInfo": {"name": "hand", "version": "0.1"},
            "io.modelcontextprotocol/clientCapabilities": {}}}}
```

```json
{"jsonrpc": "2.0", "id": 3,
 "result": {"resultType": "complete",
            "content": [{"type": "text", "text": "5"}],
            "structuredContent": {"result": 5}, "isError": false,
            "_meta": {"io.modelcontextprotocol/serverInfo": {"name": "Hello", "version": "0.1.0"}}}}
```

The `resultType` field says how to read the result. `"complete"` means the request finished and the result holds the final content. `"input_required"` means the server needs more from the client first, which Module 4 covers. Clients must treat a missing `resultType` from an older server as `"complete"`.

Replies can arrive in any order when several requests are in flight, so always match a reply to its request by `id`.

### Every request describes itself

In 2026-07-28 there is no handshake to agree on settings. Each client request carries what the server needs in its `_meta` field ([base protocol](https://modelcontextprotocol.io/specification/2026-07-28/basic)):

| `_meta` key | Required | Meaning |
| --- | --- | --- |
| `io.modelcontextprotocol/protocolVersion` | Yes | The protocol version for this request, such as `2026-07-28` |
| `io.modelcontextprotocol/clientCapabilities` | Yes | What the client can handle for this request |
| `io.modelcontextprotocol/clientInfo` | No, but clients should send it | Client name and version |
| `io.modelcontextprotocol/logLevel` | No | Minimum log level for this request (logging is deprecated) |

Servers should return `io.modelcontextprotocol/serverInfo` in each result's `_meta`. Both info fields are self-reported and unverified, so never base a security decision on them. A request missing a required field is malformed: the server answers with error `-32602`, and over HTTP with status 400.

**Discovery.** Every server must implement `server/discover`, and a client may call it before anything else. The result lists `supportedVersions`, `capabilities`, the server's identity, optional `instructions` for the model, and the caching hints `ttlMs` and `cacheScope` ([discovery](https://modelcontextprotocol.io/specification/2026-07-28/server/discover)). This is the real result from the lab server:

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

**Version negotiation.** There is no negotiation step. The server accepts or rejects each request on its own. If it does not implement the requested version, it returns `UnsupportedProtocolVersionError` (code `-32022`) listing what it does support, and the client retries with one of those ([versioning](https://modelcontextprotocol.io/specification/2026-07-28/basic/versioning)):

```json
{"jsonrpc": "2.0", "id": 1,
 "error": {"code": -32022, "message": "Unsupported protocol version",
           "data": {"supported": ["2026-07-28"], "requested": "1900-01-01"}}}
```

**Capabilities.** Servers declare features such as tools, resources and prompts. Clients declare what they can handle, such as elicitation. A server must not rely on a capability the client did not declare; if a request needs one, the server returns `MissingRequiredClientCapabilityError` (`-32021`) with the missing capabilities in `data.requiredCapabilities`. Optional extensions are negotiated through an `extensions` map inside the capabilities, for example `io.modelcontextprotocol/tasks`.

### Statelessness: what it means for your code

The spec states the rules plainly ([base protocol](https://modelcontextprotocol.io/specification/2026-07-28/basic)):

- A server must not rely on earlier requests on the same connection to know the version, the capabilities or the client's identity.
- A connection, including a stdio process, is not a conversation. Clients may interleave unrelated requests on it.
- State that spans requests, such as a long-running task or an application handle, must be referenced by an explicit identifier the client passes on each request.

In practice any request can land on any server instance behind an ordinary load balancer. If a tool needs state across calls, mint a handle in one tool, such as a `cart_id`, and let the model pass it to the next. The maintainers report this works better than hidden transport state because the model can see the handle ([2026-07-28 release post](https://blog.modelcontextprotocol.io/posts/2026-07-28/)).

### Error codes

| Code | Name | Meaning |
| --- | --- | --- |
| `-32700` | Parse error | The receiver could not parse the JSON |
| `-32600` | Invalid request | The message is not a valid JSON-RPC request |
| `-32601` | Method not found | The method does not exist |
| `-32602` | Invalid params | Bad parameters, a missing required `_meta` field, or (since 2026-07-28) a resource that is not found |
| `-32603` | Internal error | The server failed while handling a valid request |
| `-32020` | HeaderMismatch | An HTTP header disagrees with the request body (Module 5) |
| `-32021` | MissingRequiredClientCapability | The request needs a capability the client did not declare |
| `-32022` | UnsupportedProtocolVersion | The server does not implement the requested version |

The spec reserves `-32020` to `-32099` for itself, treats `-32000` to `-32019` as legacy implementation-defined codes, and asks applications to define their own codes outside the JSON-RPC reserved range. Two older codes are retired in this version and must not be emitted: `-32002` (resource not found, replaced by `-32602`) and `-32042` (URL elicitation required) ([base protocol](https://modelcontextprotocol.io/specification/2026-07-28/basic)).

### The legacy handshake (2025-11-25 and earlier)

Earlier versions open every connection with three steps ([lifecycle, 2025-11-25](https://modelcontextprotocol.io/specification/2025-11-25/basic/lifecycle)). The client sends an `initialize` request with its protocol version, capabilities and identity. The server replies with its own version, capabilities, identity and optional instructions. The client then sends a `notifications/initialized` notification, and normal operation begins.

![legacy and modern connections · 2 sequences side by side](../../assets/image4.png)

On the left, the connection itself remembers what the handshake agreed. On the right there is no handshake: every request, such as `tools/call`, carries its version and capabilities in `_meta`, so any server instance can answer it. A client may call `server/discover` first to learn what a server supports, but it does not have to.

| Topic | Legacy (2025-11-25 and earlier) | Modern (2026-07-28) |
| --- | --- | --- |
| Opening | `initialize` request and result, then `notifications/initialized` | No handshake; optional `server/discover` |
| Version | Agreed once during the handshake | Declared on every request; error `-32022` if unsupported |
| Capabilities | Exchanged once | Client sends them per request; server advertises them in `server/discover` |
| HTTP session | `Mcp-Session-Id` header | Removed; use explicit handles in tool arguments |
| Server asks the client | `sampling/createMessage`, `elicitation/create`, `roots/list` requests | Multi Round-Trip Requests (Module 4) |
| Liveness and logging | `ping`, `logging/setLevel` | Removed; per-request log level, and logging is deprecated |
| Results | No `resultType` | Required `resultType`; a missing value means complete |
| Resource not found | `-32002` | `-32602` |

The rows come from the [2026-07-28 changelog](https://modelcontextprotocol.io/specification/2026-07-28/changelog). The spec calls the two eras modern and legacy, and an implementation that speaks both is dual-era ([versioning](https://modelcontextprotocol.io/specification/2026-07-28/basic/versioning)). Four outcomes matter in practice:

- Modern client with modern server, or with a dual-era server: works.
- Modern client with a legacy-only server: fails. On stdio the client should send `server/discover` first so it fails cleanly.
- Dual-era client with any server: works. On stdio it probes with `server/discover` and falls back to `initialize`; on HTTP it tries a modern request and inspects the body of a 400 response before falling back.
- Legacy client with a modern-only server: fails, because a legacy client has no way to move forward.

FastMCP 4 serves both protocol eras, and its `Client` defaults to `mode="auto"`, which probes with `server/discover` and falls back to `initialize` ([protocol version support](https://github.com/modelcontextprotocol/python-sdk/blob/main/docs/protocol-versions.md)). This does not make every client feature automatically compatible: Module 4 uses the modern multi-round-trip API and explains the explicit work needed for legacy elicitation.

### Lab 2: Run a handshake by hand

You will start a real MCP server and talk to it with nothing but raw JSON, once in each era. Tested on 2026-12-09 with Python 3.13 and `mcp` 2.3.0. You need Python 3.10 or newer and `uv`, a Python package manager. If you have not installed it yet, follow Set up your computer in Start here.

Step 1: create a project and install FastMCP 4.2 or newer, which provides the client and server APIs used in this course.

```bash
uv init mcp-lab
cd mcp-lab
uv add "fastmcp>=4.2.11,<5"
```

Step 2: save this server as `hello_server.py`. It has one tool, one resource template and one prompt.

```python
from fastmcp import FastMCP

mcp = FastMCP("Hello", version="0.1.0")


@mcp.tool
def add(a: int, b: int) -> int:
    """Add two integers."""
    return a + b


@mcp.resource("greeting://{name}")
def greeting(name: str) -> str:
    """A personalised greeting."""
    return f"Hello, {name}!"


@mcp.prompt
def review(code: str) -> str:
    """Ask the model to review a piece of code."""
    return f"Please review this code and list any bugs:\n\n{code}"


if __name__ == "__main__":
    mcp.run()
```

Step 3: save this driver as `hand_client.py`. It starts the server as a child process, writes one JSON message per line to its input, and prints each raw reply. That is all the stdio transport is.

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

Step 4: run the modern session. You should see the discovery result shown earlier, the tool list with the `add` tool and its generated schema, and the result `5`.

```bash
uv run python hand_client.py modern
```

Step 5: run the legacy session and compare.

```bash
uv run python hand_client.py legacy
```

The legacy run opens with an `initialize` result like this, and its later results have no `resultType` and no `serverInfo` in `_meta`:

```json
{"jsonrpc": "2.0", "id": 1,
 "result": {"protocolVersion": "2025-11-25",
            "capabilities": {"tools": {"listChanged": false},
                             "resources": {"listChanged": false, "subscribe": false},
                             "prompts": {"listChanged": false}},
            "serverInfo": {"name": "Hello", "version": "0.1.0"}}}
```

The same server answered both eras, which confirms what the SDK documents.

Step 6: break things on purpose. Each experiment below was run against this server, and the results are what it returned.

- Delete the `_meta` from one modern request. The server returns error `-32602` with the message Invalid request parameters.
- Change `protocolVersion` in `META` to `1900-01-01`. The server returns `-32022` and lists `["2026-07-28"]` as supported.
- Call `add` with `"a": "x"`. The reply is a normal result with `"isError": true` and a validation message, not a protocol error. Module 3 explains why.
- Close stdin before reading a reply. The server shuts down and the reply never arrives, because a stdio server lives only as long as its input stays open.

### Check yourself

1. In the modern protocol, which two `_meta` fields must every request carry?
1. A client sends `protocolVersion` `1900-01-01`. What does a compliant server return, and what should the client do next?
1. What does `"resultType": "complete"` tell the client, and what should it assume when the field is missing?
1. Why can any request land on any server instance in 2026-07-28?
1. Name three things the legacy `initialize` handshake did that the modern protocol handles differently.
1. A modern client must talk to a stdio server of unknown age. What should it send first, and why?

Answers (cover them while you work):

1. `io.modelcontextprotocol/protocolVersion` and `io.modelcontextprotocol/clientCapabilities`.
1. `UnsupportedProtocolVersionError` with code `-32022`, listing supported versions in `data.supported`. The client retries with a version from that list.
1. The request finished and the result holds the final content. A missing value from an older server means complete.
1. Each request carries its own version and capabilities, and there is no protocol session, so no instance holds state another instance lacks.
1. Any three of: agreeing the version, exchanging capabilities, exchanging identity, creating an HTTP session, and the `initialized` notification.
1. `server/discover`. A modern server answers it or returns a modern error; any other error means a legacy server, and the client falls back to `initialize`.

Sources: [Architecture, spec 2026-07-28](https://modelcontextprotocol.io/specification/2026-07-28/architecture), [Base protocol](https://modelcontextprotocol.io/specification/2026-07-28/basic), [Versioning and compatibility](https://modelcontextprotocol.io/specification/2026-07-28/basic/versioning), [Discovery](https://modelcontextprotocol.io/specification/2026-07-28/server/discover), [Changelog](https://modelcontextprotocol.io/specification/2026-07-28/changelog), [Lifecycle, 2025-11-25](https://modelcontextprotocol.io/specification/2025-11-25/basic/lifecycle), [Architecture overview](https://modelcontextprotocol.io/docs/2026-07-28/learn/architecture), [FastMCP protocol versions](https://github.com/modelcontextprotocol/python-sdk/blob/main/docs/protocol-versions.md).

---

**Runnable code and tests:** [`examples/`](examples/).

[Previous: Module 01 — Why MCP exists](../01-why-mcp-exists/) · [Next: Module 03 — Server features: tools, resources and prompts](../03-server-features/)
