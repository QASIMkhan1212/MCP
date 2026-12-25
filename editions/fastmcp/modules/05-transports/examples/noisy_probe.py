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
