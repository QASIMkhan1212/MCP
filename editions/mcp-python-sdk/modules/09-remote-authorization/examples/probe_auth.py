import http.client
import json
import urllib.error
import urllib.request

BASE = "http://127.0.0.1:8000"
URL = BASE + "/mcp"
META = {
    "io.modelcontextprotocol/protocolVersion": "2026-07-28",
    "io.modelcontextprotocol/clientInfo": {"name": "probe", "version": "0.1"},
    "io.modelcontextprotocol/clientCapabilities": {},
}
LIST_TOOLS = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {"_meta": META}}).encode()
HEADERS = {
    "Content-Type": "application/json",
    "Accept": "application/json, text/event-stream",
    "MCP-Protocol-Version": "2026-07-28",
    "Mcp-Method": "tools/list",
}


def send(label: str, url: str = URL, token: str | None = None, extra: dict | None = None) -> None:
    headers = dict(HEADERS, **(extra or {}))
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(url, data=LIST_TOOLS, headers=headers, method="POST")
    try:
        response = urllib.request.urlopen(request, timeout=10)
    except urllib.error.HTTPError as error:
        response = error
    text = response.read().decode("utf-8").strip()
    print(f"--- {label}\nHTTP {response.status}")
    challenge = response.headers.get("www-authenticate")
    if challenge:
        print("WWW-Authenticate:", challenge)
    if response.status == 200:
        tools = json.loads(text)["result"]["tools"]
        print("tools:", [t["name"] for t in tools])
    else:
        print(text[:200])


send("1. no token")
print("--- 2. the metadata document the 401 pointed at")
try:
    with urllib.request.urlopen(BASE + "/.well-known/oauth-protected-resource/mcp", timeout=10) as r:
        print("HTTP", r.status)
        print(json.dumps(json.load(r), indent=2))
except urllib.error.HTTPError as error:
    if error.code != 404:
        raise
    print("HTTP 404: this static token verifier does not publish protected-resource metadata.")
send("3. a token nobody issued", token="made-up-token")
send("4. an expired token", token="expired-token")
send("5. a real token, issued for a different server", token="other-server-token")
send("6. the token in the URL instead of the header", url=URL + "?access_token=read-token")
send("7. a valid token", token="read-token")

print("--- 8. a valid token, but the Host header names another site")
connection = http.client.HTTPConnection("127.0.0.1", 8000, timeout=10)
connection.request("POST", "/mcp", body=LIST_TOOLS, headers=dict(HEADERS, Host="evil.example", Authorization="Bearer read-token"))
response = connection.getresponse()
print("HTTP", response.status, response.read().decode().strip()[:100])
