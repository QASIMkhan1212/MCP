import http.client
import json

META = {"io.modelcontextprotocol/protocolVersion": "2026-07-28", "io.modelcontextprotocol/clientInfo": {"name": "probe", "version": "0.1"}, "io.modelcontextprotocol/clientCapabilities": {}}
BODY = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {"_meta": META}})
HEADERS = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream", "MCP-Protocol-Version": "2026-07-28", "Mcp-Method": "tools/list"}

for label, host in [("Host: mcp.example.com", "mcp.example.com"), ("Host: mcp.example.com:8443", "mcp.example.com:8443"), ("Host: 127.0.0.1:8002 (what a local test uses)", "127.0.0.1:8002"), ("Host: evil.example", "evil.example")]:
    connection = http.client.HTTPConnection("127.0.0.1", 8002, timeout=10)
    connection.request("POST", "/mcp", body=BODY, headers=dict(HEADERS, Host=host))
    response = connection.getresponse()
    text = response.read().decode().strip()
    print(f"{label:48} -> HTTP {response.status} {'(tools listed)' if response.status == 200 else text[:60]}")
