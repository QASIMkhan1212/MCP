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
