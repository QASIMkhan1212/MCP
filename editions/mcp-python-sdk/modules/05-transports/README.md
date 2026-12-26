# Module 5: Transports: stdio and Streamable HTTP

*MCP Python SDK 2.x edition · Module 5 of 13*

Until now the lessons ran over stdio or in memory and you never had to think about how the bytes travel. That is by design. A transport only carries messages. It does not change what they mean, so the tools, resources, prompts and questions from Modules 3 and 4 behave the same on every transport. This module covers the two standard ones, what each requires of you, and the mistakes that are easy to make.

### Goals

By the end of this module you can:

- choose between stdio and Streamable HTTP for a given server;
- explain why a server must never write anything but protocol messages to stdout;
- describe a Streamable HTTP exchange: the endpoint, the headers, and when the reply is JSON and when it is a stream;
- say what the `Mcp-Method` and `Mcp-Name` headers are for and what happens when they disagree with the body;
- explain why a server must check the `Origin` header and bind to localhost when it runs locally;
- recognize the older transport shapes (sessions, the GET stream, HTTP+SSE) and know which are gone.

### Two bindings, one protocol

The specification calls a transport a **binding**: it defines how messages are framed and delivered, where per-request metadata travels, and how a client abandons a request. It does not define meaning. A server that works over one binding works over the other with the same code, as the Python SDK shows by letting you change one argument to `run()`.

![stdio and Streamable HTTP · 2 bindings](../../docs/assets/image6.png)

Both bindings carry the same messages. With stdio the client starts the server and talks to it through its input and output streams. With Streamable HTTP the server runs on its own and each client sends its messages to one URL.

|  | stdio | Streamable HTTP |
| --- | --- | --- |
| Who starts the server | The client launches it as a subprocess | You run it as an independent process; clients connect to a URL |
| Clients per server | One | Many |
| Framing | One JSON-RPC message per line on stdin and stdout | Each message is its own HTTP POST to one endpoint, such as `https://example.com/mcp` |
| Where metadata lives | In the message body only | In the body, with some fields mirrored into HTTP headers |
| Reply | Lines on stdout, shared by all requests | A JSON object, or an event stream (SSE) for that one request |
| Cancelling a request | The client sends `notifications/cancelled` | The client closes the response stream |
| Typical use | A local tool on one person's machine | A shared or remote service |

### stdio

In stdio the client starts your server and talks to it through the standard streams. The rules are short:

- The server reads requests from stdin and writes responses to stdout. Each message is one line and must not contain a newline.
- **Stdout carries protocol messages and nothing else.** The server must not print anything to stdout that is not a valid MCP message, and the client must not write anything to stdin that is not one.
- Stderr is free for logs. The client may capture, forward or ignore it, and should not treat stderr output as an error.
- A server must not write requests to stdout. Questions for the user go in an input-required result, as in Module 4.
- To shut down, the client closes the server's stdin and waits, and only forces the process to end if it does not exit. A server should exit promptly when stdin closes.
- If the server dies, the client may restart it. Because the protocol no longer keeps a session, requests that were in flight are lost and can simply be retried against the new process.

The second rule causes most beginner bugs. A `print()` that reaches stdout lands in the middle of the protocol stream. The SDK helps: while serving, output that your code flushes to stdout is diverted to stderr. It cannot help with output produced before serving begins, which is what Lab 5 demonstrates.

### Streamable HTTP

The server exposes one endpoint that accepts POST. Every JSON-RPC request or notification the client sends is its own POST, and the server answers each request in one of two ways, both of which the client must support:

- `Content-Type: application/json`: a single JSON object holding the response.
- `Content-Type: text/event-stream`: a Server-Sent Events stream that belongs to that one request. It may carry notifications for that request, such as progress, and ends with the final response.

The client must list both types in its `Accept` header. Which one the server picks is its choice, per request. A server that never needs to stream can answer with JSON every time.

Three things changed in 2026-07-28 and are worth knowing, because older articles describe the opposite. There are no protocol-level sessions. There is no standalone GET stream for server-initiated messages. And streams cannot be resumed with `Last-Event-ID`. A server that wants to tell clients about changes, such as a new tool, offers a `subscriptions/listen` request whose response is a long-lived stream carrying only the notifications the client asked for. Servers that stream should send the `X-Accel-Buffering: no` header so that proxies such as nginx do not hold events back, and long-lived streams should emit an occasional comment line as a keep-alive.

**Security rules for HTTP servers.** These are in the transport specification, not an add-on:

- A server must validate the `Origin` header on every connection. If it is present and not acceptable, the server must answer 403. This blocks DNS rebinding, where a web page in your browser tricks it into talking to a server running on your own machine.
- A server running locally should bind to 127.0.0.1, not to all network interfaces.
- A server should authenticate connections. Module 9 covers how.

**Request metadata in headers.** Because the body is JSON, a load balancer or gateway would have to parse it to route a request. The transport therefore mirrors a few fields into headers, which the client must send:

| Header | Comes from | Sent on |
| --- | --- | --- |
| `MCP-Protocol-Version` | `_meta` protocol version | Every request |
| `Mcp-Method` | `method` | Every request |
| `Mcp-Name` | `params.name` or `params.uri` | `tools/call`, `prompts/get`, `resources/read` |
| `Mcp-Param-{Name}` | A tool argument the server marked with `x-mcp-header` in its input schema | `tools/call`, only for tools that opt in |

The body stays the source of truth. A server that reads the body must check that every mirrored header matches it and reject the request with HTTP 400 and JSON-RPC error -32020 (`HeaderMismatch`) when it does not. The reason is security: if a gateway routes or rate-limits on the header while the server acts on the body, a client could say one thing to each. Values that are not plain ASCII are sent as `=?base64?...?=`. An unknown protocol version gets 400 with an `UnsupportedProtocolVersion` error that lists what the server supports, and an unknown method gets 404 with the usual -32601.

### Older shapes you will still meet

Three older ways of doing HTTP exist, and clients and servers may need to speak them:

| Era | What it looked like | Status |
| --- | --- | --- |
| 2024-11-05, HTTP+SSE | One endpoint to open an event stream and a second to POST messages | Deprecated since 2025-03-26. Do not build on it |
| 2025-03-26 to 2025-11-25, Streamable HTTP | An `Mcp-Session-Id` header, a GET stream for server messages, DELETE to end a session, resumable streams | Still used by older clients. Not part of 2026-07-28 |
| 2026-07-28, Streamable HTTP | No session, one POST per message, answers as JSON or a per-request stream | Current |

A server that supports only the current revision should answer GET and DELETE with 405, ignore any session header, and ignore `Last-Event-ID`. A client that wants to speak both eras tries a modern request first. If it gets a 400 whose body is a recognized modern error, the server is modern, so the client corrects the request and does not fall back. Only an empty or unrecognized body means a legacy server, and the client then performs the `initialize` handshake. Over stdio the probe is a `server/discover` request instead. The Python SDK does all of this for you in `Client`'s default `auto` mode.

### Choosing a transport

Use stdio when the server is a local tool for one person: it needs no network, no authentication of its own and no deployment. Use Streamable HTTP when several people or applications share the server, when it runs somewhere else, or when it acts on a user's behalf in a remote system. In Python the choice is one argument, `mcp.run(transport="streamable-http")`, and transport options such as `host`, `port` and `streamable_http_path` belong to `run()`, not to `MCPServer(...)`. The SDK docs also describe `json_response=True`, which makes every answer a single JSON body, and `stateless_http=True`, a legacy-era option. Neither changes what your server is.

### Lab 5: See the bytes

Two labs in one: first the stdio trap, then a real HTTP server that you probe with plain requests. Use the same project as before. Everything below uses only the standard library plus the SDK.

**Step 1: the stdout trap.** Save this server as `noisy_server.py`. It looks harmless: a startup message and a print inside the tool.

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

Save this client as `noisy_probe.py`. It sends one request and shows the first two lines the server writes to stdout, and what went to stderr.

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

Run `uv run python noisy_probe.py`. Expected output on mcp 2.3.0:

```text
stdout line 1: starting up...
   -> NOT JSON: a client would fail here
stdout line 2: {"jsonrpc":"2.0","id":1,"result":{"content":[{"text":"pong","type":"text"}],"isError":false,"resultType":"comp
   -> valid JSON
stderr: handling ping
```

Two different things happened. The `print` inside the tool ran while the server was serving, so the SDK diverted it to stderr and the protocol survived. The `print` at the top of the file ran before serving began and went straight onto the wire, where a real client would fail to parse it as its first message. The fix is to delete that line, or send it to stderr with `print(..., file=sys.stderr)` or the `logging` module.

**Step 2: serve over HTTP.** Save this as `http_server.py` and run it with `uv run python http_server.py`. Leave it running; it listens on port 8765.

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

**Step 3: probe it with raw requests.** In a second terminal, save this as `probe.py` and run `uv run python probe.py`. It sends eight requests, some correct and some deliberately wrong, so you can see how the transport rules show up.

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

Expected output on mcp 2.3.0:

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

Read it against the module:

- **1.** A plain request gets one JSON object. The result also carries `resultType: complete`, and server information in `_meta`.
- **2 and 3.** The body is fine but a mirrored header is wrong or absent, so the server answers 400 with -32020. It checks headers against the body even though it never needed the headers to do its work. That is the rule that stops a gateway and a server from disagreeing.
- **4.** The server does not know protocol version 2031-01-01, so it answers 400 with -32022 and lists what it does support. A client uses that list to pick a version and try again.
- **5.** The specification says a modern-only server answers GET with 405. This server answered 400 "Missing session ID" instead. That is the SDK still speaking the older session style on the same endpoint, as test 8 confirms. Either way the answer is an error, because the current protocol has no GET stream.
- **6.** A request that carries a foreign `Origin` is refused with 403 before anything else happens. This is the DNS-rebinding check, on by default for a localhost server.
- **7.** The tool reports progress, so the server chose an event stream. Each progress notification is an SSE event, and the final response is the last event. The client asked for progress by putting `progressToken` in `_meta`.
- **8.** The same endpoint also answers the old `initialize` handshake with version 2025-11-25. This server is dual-era.

**Step 4: use the SDK client.** With the server still running, save this as `http_client.py` and run `uv run python http_client.py`. `Client` accepts a URL, finds the right era by itself, and reassembles the stream into a normal result.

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

**Step 5: break things on purpose.** Stop the server with Ctrl+C.

**Experiment 1: turn off streaming.** Change the last line of `http_server.py` to `mcp.run(transport="streamable-http", host="127.0.0.1", port=8765, json_response=True)`, start it again and rerun `probe.py`. Test 7 now answers with `content-type: application/json` and a single object holding only the final result: `{"...","result":{"content":[{"text":"counted to 2"...`. The progress notifications are gone, because a single JSON body has room for the response and nothing else. The SDK docs add that cancellation signals are also lost with this option. Keep streaming on unless you have a reason, such as a proxy that cannot pass event streams.

**Experiment 2: stop the server and run ****`probe.py`**** again.** Python prints a connection error. A client that sees one should treat it as the server being down, not as a protocol failure, and retry later. Over HTTP the protocol has no session to repair, so a retry is simply the same request.

### Check yourself

1. Why does a transport not change what tools, resources or prompts do?
1. A stdio server prints a debug line at the top of its file. Why does a real client break, while a `print` inside a tool did not?
1. What two content types can the reply to a POST have, and who decides which one is used?
1. A request arrives with `Mcp-Name: delete_everything` but the body names the tool `add`. What does a conforming server do, and why is the rule there?
1. Why must an HTTP server running on your laptop check `Origin` and bind to 127.0.0.1?
1. How does a client cancel a request on stdio, and how on Streamable HTTP?
1. Name two things that were part of Streamable HTTP in 2025-11-25 and are gone in 2026-07-28.
1. When would you choose stdio, and when Streamable HTTP?

Answers (cover them while you work):

1. A transport is a binding: it frames and delivers messages and says where metadata travels. The meaning of the messages is defined by the protocol, which is the same on every transport.
1. Stdout is the protocol channel, so the first line the client reads must be a JSON-RPC message. The top-of-file print runs before serving begins and lands on the wire. The print inside a tool runs while serving, and the SDK diverts it to stderr.
1. `application/json` for a single response, or `text/event-stream` for a stream scoped to that request. The server chooses per request and the client must support both.
1. It rejects the request with HTTP 400 and error -32020 (`HeaderMismatch`). Gateways may route or rate-limit on the header while the server acts on the body, so a mismatch would let a client present one request to one and a different request to the other.
1. A web page in your browser can trick it into sending requests to a server on your own machine (DNS rebinding). The origin check rejects those requests with 403, and binding to 127.0.0.1 keeps other computers on the network away.
1. On stdio it sends a `notifications/cancelled` notification. On Streamable HTTP it closes the response stream for that request, and the server must treat that as cancellation.
1. Any two of: the `Mcp-Session-Id` session, the standalone GET stream for server messages, DELETE to end a session, resumable streams with `Last-Event-ID`, and server-initiated requests on a stream.
1. stdio for a local tool for one person, with no deployment or network. Streamable HTTP when the server is shared, remote, or acts for several users.

Sources: [Transports overview, spec 2026-07-28](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports), [stdio](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/stdio), [Streamable HTTP](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/streamable-http), [Python SDK: Running your server](https://github.com/modelcontextprotocol/python-sdk/blob/main/docs/run/index.md).

---

**Runnable code and tests:** [`examples/`](examples/).

[Previous: Module 04 — Client features: letting the server ask](../04-client-features/) · [Next: Module 06 — Using MCP today: Claude Desktop, Claude Code and connectors](../06-using-mcp-in-practice/)
