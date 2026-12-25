# Module 9: Remote servers and authorization

Code excerpts extracted from `MCP_Course.docx`. Source paragraph numbers refer to the document XML order.
Block excerpts preserve their line breaks; inline code is listed separately. Fragments and sample output are not guaranteed to run on their own.

## Block excerpts

### Excerpt 01 (source paragraph 1377)

```python
import time

from pydantic import AnyHttpUrl

from mcp.server import MCPServer
from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.server.auth.provider import AccessToken, TokenVerifier
from mcp.server.auth.settings import AuthSettings
from mcp.server.mcpserver.exceptions import ToolError

RESOURCE = "http://127.0.0.1:8000/mcp"

# Stand-ins for what a real authorization server would have issued.
KNOWN_TOKENS = {
    "read-token": AccessToken(token="read-token", client_id="reader-app", subject="alice", scopes=["notes:read"], resource=RESOURCE),
    "write-token": AccessToken(token="write-token", client_id="editor-app", subject="alice", scopes=["notes:read", "notes:write"], resource=RESOURCE),
    # A genuine token, but issued for a different server. It must not work here.
    "other-server-token": AccessToken(token="other-server-token", client_id="reader-app", subject="alice", scopes=["notes:read"], resource="https://other.example.com/mcp"),
    "expired-token": AccessToken(token="expired-token", client_id="reader-app", subject="alice", scopes=["notes:read"], resource=RESOURCE, expires_at=int(time.time()) - 60),
}


class StaticTokenVerifier(TokenVerifier):
    async def verify_token(self, token: str) -> AccessToken | None:
        found = KNOWN_TOKENS.get(token)
        if found is None:
            return None
        if found.expires_at is not None and found.expires_at < time.time():
            return None
        return found


mcp = MCPServer(
    "SecureNotes",
    token_verifier=StaticTokenVerifier(),
    auth=AuthSettings(
        issuer_url=AnyHttpUrl("https://auth.example.com"),
        resource_server_url=AnyHttpUrl(RESOURCE),
        required_scopes=["notes:read"],
        validate_token_resource=True,
    ),
)

NOTES = ["Buy milk", "Ship the release"]


def require_scope(scope: str) -> str:
    token = get_access_token()
    if token is None or scope not in token.scopes:
        raise ToolError(f"This tool needs the '{scope}' permission, which your token does not have.")
    return token.subject or token.client_id


@mcp.tool()
def list_notes() -> list[str]:
    """List every note in the notebook."""
    return NOTES


@mcp.tool()
def add_note(text: str) -> str:
    """Add a note. Needs the notes:write permission."""
    who = require_scope("notes:write")
    NOTES.append(text)
    return f"{who} added note {len(NOTES)}."


@mcp.tool()
def whoami() -> str:
    """Report which OAuth client is calling."""
    token = get_access_token()
    if token is None:
        return "anonymous"
    return f"{token.client_id} acting for {token.subject} (scopes: {', '.join(token.scopes)})"


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
```

### Excerpt 02 (source paragraph 1381)

```python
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
with urllib.request.urlopen(BASE + "/.well-known/oauth-protected-resource/mcp", timeout=10) as r:
    print("HTTP", r.status)
    print(json.dumps(json.load(r), indent=2))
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
```

### Excerpt 03 (source paragraph 1383)

```text
--- 1. no token
HTTP 401
WWW-Authenticate: Bearer error="invalid_token", error_description="Authentication required", resource_metadata="http://127.0.0.1:8000/.well-known/oauth-protected-resource/mcp"
{"error": "invalid_token", "error_description": "Authentication required"}
--- 2. the metadata document the 401 pointed at
HTTP 200
{
  "resource": "http://127.0.0.1:8000/mcp",
  "authorization_servers": [
    "https://auth.example.com/"
  ],
  "scopes_supported": [
    "notes:read"
  ],
  "bearer_methods_supported": [
    "header"
  ]
}
--- 3, 4, 5 and 6: each prints HTTP 401 with the identical challenge and body shown in step 1
--- 7. a valid token
HTTP 200
tools: ['list_notes', 'add_note', 'whoami']
--- 8. a valid token, but the Host header names another site
HTTP 421 Invalid Host header
```

### Excerpt 04 (source paragraph 1391)

```python
import anyio
import httpx2

from mcp import Client
from mcp.client.streamable_http import streamable_http_client

URL = "http://127.0.0.1:8000/mcp"


def leaves(error: BaseException):
    if isinstance(error, BaseExceptionGroup):
        for inner in error.exceptions:
            yield from leaves(inner)
    else:
        yield error


async def run(label: str, token: str) -> None:
    print(f"--- {label}")
    async with httpx2.AsyncClient(headers={"Authorization": f"Bearer {token}"}, timeout=httpx2.Timeout(30.0, read=300.0)) as http:
        async with Client(streamable_http_client(URL, http_client=http)) as client:
            print("protocol:", client.protocol_version)
            who = await client.call_tool("whoami", {})
            print("whoami ->", who.content[0].text)
            added = await client.call_tool("add_note", {"text": "written over HTTP"})
            print("add_note -> is_error:", added.is_error, "|", added.content[0].text)


async def main() -> None:
    await run("read-only token", "read-token")
    await run("read and write token", "write-token")
    print("--- no token at all")
    async with httpx2.AsyncClient() as http:
        try:
            async with Client(streamable_http_client(URL, http_client=http)) as client:
                await client.list_tools()
        except BaseException as error:
            for leaf in leaves(error):
                print(type(leaf).__name__, "->", leaf)

anyio.run(main)
```

### Excerpt 05 (source paragraph 1393)

```text
--- read-only token
protocol: 2026-07-28
whoami -> reader-app acting for alice (scopes: notes:read)
add_note -> is_error: True | Error executing tool add_note: This tool needs the 'notes:write' permission, which your token does not have.
--- read and write token
protocol: 2026-07-28
whoami -> editor-app acting for alice (scopes: notes:read, notes:write)
add_note -> is_error: False | alice added note 3.
--- no token at all
MCPError -> Server returned an error response
```

### Excerpt 06 (source paragraph 1396)

```text
--- 5. a real token, issued for a different server
HTTP 200
tools: ['list_notes', 'add_note', 'whoami']
```

### Excerpt 07 (source paragraph 1399)

```python
from mcp.server import MCPServer
from mcp.server.transport_security import TransportSecuritySettings

mcp = MCPServer("Notes")


@mcp.tool()
def add_note(text: str) -> str:
    """Save a note."""
    return f"Saved: {text}"


security = TransportSecuritySettings(
    allowed_hosts=["mcp.example.com", "mcp.example.com:*"],
    allowed_origins=["https://app.example.com"],
)
app = mcp.streamable_http_app(transport_security=security)
```

### Excerpt 08 (source paragraph 1401)

```python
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
```

### Excerpt 09 (source paragraph 1403)

```text
Host: mcp.example.com                            -> HTTP 200 (tools listed)
Host: mcp.example.com:8443                       -> HTTP 200 (tools listed)
Host: 127.0.0.1:8002 (what a local test uses)    -> HTTP 421 Invalid Host header
Host: evil.example                               -> HTTP 421 Invalid Host header
```

### Excerpt 10 (source paragraph 1406)

```text
git clone https://github.com/modelcontextprotocol/python-sdk
uv add pydantic-settings click
```

### Excerpt 11 (source paragraph 1408)

```dotenv
PYTHONPATH=/full/path/to/python-sdk/examples/servers/simple-auth uv run python -c "from mcp_simple_auth.auth_server import main; main()" --port=9000

PYTHONPATH=/full/path/to/python-sdk/examples/servers/simple-auth uv run python -c "from mcp_simple_auth.server import main; main()" --port=8001 --auth-server=http://localhost:9000 --transport=streamable-http
```

### Excerpt 12 (source paragraph 1410)

```bash
curl http://localhost:8001/.well-known/oauth-protected-resource/mcp
curl http://localhost:9000/.well-known/oauth-authorization-server
```

### Excerpt 13 (source paragraph 1413)

```text
"""Run the full OAuth flow against the SDK's demo servers, with a script standing in for the browser."""
import sys
from urllib.parse import parse_qs, urlparse

import anyio
import httpx2
from pydantic import AnyUrl

from mcp import Client
from mcp.client.auth import AuthorizationCodeResult, OAuthClientProvider
from mcp.client.streamable_http import streamable_http_client
from mcp.shared.auth import OAuthClientInformationFull, OAuthClientMetadata, OAuthToken

SERVER = "http://localhost:8001/mcp"


class MemoryStorage:
    def __init__(self) -> None:
        self.tokens: OAuthToken | None = None
        self.client_info: OAuthClientInformationFull | None = None

    async def get_tokens(self):
        return self.tokens

    async def set_tokens(self, tokens):
        self.tokens = tokens

    async def get_client_info(self):
        return self.client_info

    async def set_client_info(self, client_info):
        self.client_info = client_info


redirect_result: dict[str, str | None] = {}


async def fake_browser(authorization_url: str) -> None:
    """Do what a person and a browser would do: open the URL, sign in, follow the redirect back."""
    query = parse_qs(urlparse(authorization_url).query)
    print("\nthe client wants a browser to open:", authorization_url.split("?")[0])
    print("  query parameters:", sorted(query))
    print("  code_challenge_method:", query["code_challenge_method"][0], "| resource:", query["resource"][0], "| scope:", query["scope"][0])
    async with httpx2.AsyncClient(follow_redirects=False) as browser:
        first = await browser.get(authorization_url)
        login_url = first.headers["location"]
        print("  authorization endpoint answered", first.status_code, "-> sends the person to", login_url.split("?")[0])
        state = parse_qs(urlparse(login_url).query)["state"][0]
        signed_in = await browser.post(login_url.split("?")[0] + "/callback", data={"username": "demo_user", "password": "demo_password", "state": state})
        back = signed_in.headers["location"]
        print("  after sign-in:", signed_in.status_code, "-> redirect back to", back.split("?")[0], "with parameters", sorted(parse_qs(urlparse(back).query)))
        params = parse_qs(urlparse(back).query)
        redirect_result.update(code=params["code"][0], state=params["state"][0], iss=params["iss"][0] if "iss" in params else None)


async def wait_for_callback() -> AuthorizationCodeResult:
    if "tamper-state" in sys.argv:
        redirect_result["state"] = "not-the-state-we-sent"
    if "tamper-iss" in sys.argv:
        redirect_result["iss"] = "http://evil.example"
    return AuthorizationCodeResult(**redirect_result)


async def log_request(request: httpx2.Request) -> None:
    has_auth = "authorization" in request.headers
    print(f"> {request.method:4} {request.url.path or '/'}  (port {request.url.port}){'  [Bearer token attached]' if has_auth else ''}")


async def log_response(response: httpx2.Response) -> None:
    print(f"< {response.status_code} {response.request.url.path}")


async def main() -> None:
    storage = MemoryStorage()
    oauth = OAuthClientProvider(
        server_url=SERVER,
        client_metadata=OAuthClientMetadata(client_name="Lab Agent", redirect_uris=[AnyUrl("http://localhost:3030/callback")], scope="user"),
        storage=storage,
        redirect_handler=fake_browser,
        callback_handler=wait_for_callback,
    )
    hooks = {"request": [log_request], "response": [log_response]}
    async with httpx2.AsyncClient(auth=oauth, timeout=httpx2.Timeout(30.0, read=300.0), event_hooks=hooks) as http:
        async with Client(streamable_http_client(SERVER, http_client=http)) as client:
            print("\nconnected, protocol", client.protocol_version)
            print("tools:", [t.name for t in (await client.list_tools()).tools])
            result = await client.call_tool("get_time", {})
            print("get_time keys:", sorted(result.structured_content))
    token = storage.tokens
    info = storage.client_info
    print("\nstored token: type", token.token_type, "| expires_in", token.expires_in, "| scope", token.scope, "| has refresh token:", bool(token.refresh_token))
    print("stored client registration: name", info.client_name, "| grant_types", info.grant_types, "| auth method", info.token_endpoint_auth_method)

def leaves(error):
    if isinstance(error, BaseExceptionGroup):
        for inner in error.exceptions:
            yield from leaves(inner)
    else:
        yield error


try:
    anyio.run(main)
except BaseException as error:
    for leaf in leaves(error):
        print("\nFAILED:", type(leaf).__module__ + "." + type(leaf).__name__, "->", str(leaf)[:300])
```

### Excerpt 14 (source paragraph 1415)

```text
> POST /mcp  (port 8001)
< 401 /mcp
> GET  /.well-known/oauth-protected-resource/mcp  (port 8001)
< 200 /.well-known/oauth-protected-resource/mcp
> GET  /.well-known/oauth-authorization-server  (port 9000)
< 200 /.well-known/oauth-authorization-server
> POST /register  (port 9000)
< 201 /register

the client wants a browser to open: http://localhost:9000/authorize
  query parameters: ['client_id', 'code_challenge', 'code_challenge_method', 'redirect_uri', 'resource', 'response_type', 'scope', 'state']
  code_challenge_method: S256 | resource: http://localhost:8001/mcp | scope: user
  authorization endpoint answered 302 -> sends the person to http://localhost:9000/login
  after sign-in: 302 -> redirect back to http://localhost:3030/callback with parameters ['code', 'state']
> POST /token  (port 9000)
< 200 /token
> POST /mcp  (port 8001)  [Bearer token attached]
< 200 /mcp

connected, protocol 2026-07-28
> POST /mcp  (port 8001)  [Bearer token attached]
< 200 /mcp
tools: ['get_time']
> POST /mcp  (port 8001)  [Bearer token attached]
< 200 /mcp
get_time keys: ['current_time', 'formatted', 'timestamp', 'timezone']

stored token: type Bearer | expires_in 3600 | scope user | has refresh token: False
stored client registration: name Lab Agent | grant_types ['authorization_code', 'refresh_token'] | auth method client_secret_post
```

### Excerpt 15 (source paragraph 1418)

```bash
uv run python oauth_dance.py tamper-state
uv run python oauth_dance.py tamper-iss
```

### Excerpt 16 (source paragraph 1420)

```text
FAILED: mcp.client.auth.exceptions.OAuthFlowError -> State parameter mismatch: not-the-state-we-sent != <the random state the client generated>
FAILED: mcp.client.auth.exceptions.OAuthFlowError -> Authorization response iss mismatch: http://evil.example != http://localhost:9000/
```

## Inline code

- Source paragraph 1243, span 1: `401`
- Source paragraph 1249, span 1: `NOTEBOOK_DB`
- Source paragraph 1249, span 2: `env=`
- Source paragraph 1249, span 3: `Authorization`
- Source paragraph 1276, span 1: `401 Unauthorized`
- Source paragraph 1276, span 2: `WWW-Authenticate`
- Source paragraph 1276, span 3: `resource_metadata`
- Source paragraph 1279, span 1: `authorization_servers`
- Source paragraph 1282, span 1: `issuer`
- Source paragraph 1283, span 1: `issuer`
- Source paragraph 1288, span 1: `S256`
- Source paragraph 1288, span 2: `state`
- Source paragraph 1291, span 1: `resource`
- Source paragraph 1294, span 1: `code`
- Source paragraph 1294, span 2: `state`
- Source paragraph 1294, span 3: `iss`
- Source paragraph 1295, span 1: `state`
- Source paragraph 1295, span 2: `iss`
- Source paragraph 1297, span 1: `resource`
- Source paragraph 1300, span 1: `Authorization: Bearer <token>`
- Source paragraph 1316, span 1: `client_id_metadata_document_supported`
- Source paragraph 1319, span 1: `registration_endpoint`
- Source paragraph 1325, span 1: `client_id`
- Source paragraph 1325, span 2: `client_name`
- Source paragraph 1325, span 3: `redirect_uris`
- Source paragraph 1325, span 4: `client_id`
- Source paragraph 1325, span 5: `client_metadata_url`
- Source paragraph 1331, span 1: `resource`
- Source paragraph 1337, span 1: `Authorization`
- Source paragraph 1340, span 1: `401`
- Source paragraph 1343, span 1: `403`
- Source paragraph 1343, span 2: `error="insufficient_scope"`
- Source paragraph 1346, span 1: `S256`
- Source paragraph 1346, span 2: `state`
- Source paragraph 1346, span 3: `iss`
- Source paragraph 1352, span 1: `403`
- Source paragraph 1352, span 2: `WWW-Authenticate`
- Source paragraph 1352, span 3: `error="insufficient_scope"`
- Source paragraph 1352, span 4: `scope`
- Source paragraph 1352, span 5: `required_scopes`
- Source paragraph 1352, span 6: `403`
- Source paragraph 1354, span 1: `127.0.0.1`
- Source paragraph 1359, span 1: `421 Invalid Host header`
- Source paragraph 1360, span 1: `transport_security=TransportSecuritySettings(allowed_hosts=[...], allowed_origins=[...])`
- Source paragraph 1362, span 1: `http://`
- Source paragraph 1363, span 1: `--proxy-headers`
- Source paragraph 1363, span 2: `--forwarded-allow-ips`
- Source paragraph 1366, span 1: `stateless_http=True`
- Source paragraph 1368, span 1: `requestState`
- Source paragraph 1368, span 2: `-32602`
- Source paragraph 1369, span 1: `RequestStateSecurity(keys=[...])`
- Source paragraph 1372, span 1: `SubscriptionBus`
- Source paragraph 1373, span 1: `workers=`
- Source paragraph 1376, span 1: `secure_notes.py`
- Source paragraph 1376, span 2: `notebook`
- Source paragraph 1378, span 1: `token_verifier`
- Source paragraph 1378, span 2: `AccessToken`
- Source paragraph 1378, span 3: `None`
- Source paragraph 1378, span 4: `AuthSettings`
- Source paragraph 1378, span 5: `issuer_url`
- Source paragraph 1378, span 6: `resource_server_url`
- Source paragraph 1378, span 7: `required_scopes`
- Source paragraph 1378, span 8: `validate_token_resource=True`
- Source paragraph 1378, span 9: `resource`
- Source paragraph 1378, span 10: `get_access_token()`
- Source paragraph 1378, span 11: `whoami`
- Source paragraph 1378, span 12: `NOTES`
- Source paragraph 1378, span 13: `token.subject`
- Source paragraph 1379, span 1: `uv run python secure_notes.py`
- Source paragraph 1379, span 2: `http://127.0.0.1:8000/mcp`
- Source paragraph 1380, span 1: `probe_auth.py`
- Source paragraph 1380, span 2: `uv run python probe_auth.py`
- Source paragraph 1385, span 1: `resource_metadata`
- Source paragraph 1385, span 2: `AuthSettings`
- Source paragraph 1390, span 1: `client_auth.py`
- Source paragraph 1390, span 2: `httpx2.AsyncClient`
- Source paragraph 1390, span 3: `headers=`
- Source paragraph 1394, span 1: `401`
- Source paragraph 1394, span 2: `MCPError`
- Source paragraph 1394, span 3: `async with`
- Source paragraph 1394, span 4: `probe_auth.py`
- Source paragraph 1395, span 1: `validate_token_resource=True`
- Source paragraph 1395, span 2: `False`
- Source paragraph 1395, span 3: `secure_notes.py`
- Source paragraph 1395, span 4: `probe_auth.py`
- Source paragraph 1397, span 1: `https://other.example.com/mcp`
- Source paragraph 1397, span 2: `False`
- Source paragraph 1397, span 3: `True`
- Source paragraph 1397, span 4: `resource`
- Source paragraph 1397, span 5: `aud`
- Source paragraph 1397, span 6: `None`
- Source paragraph 1398, span 1: `secure_notes.py`
- Source paragraph 1398, span 2: `deployed_notes.py`
- Source paragraph 1400, span 1: `host_probe.py`
- Source paragraph 1400, span 2: `uv run uvicorn deployed_notes:app --port 8002`
- Source paragraph 1404, span 1: `127.0.0.1`
- Source paragraph 1404, span 2: `421`
- Source paragraph 1407, span 1: `PYTHONPATH=`
- Source paragraph 1407, span 2: `$env:PYTHONPATH = "C:/full/path/to/python-sdk/examples/servers/simple-auth"`
- Source paragraph 1411, span 1: `curl.exe`
- Source paragraph 1411, span 2: `curl`
- Source paragraph 1411, span 3: `curl`
- Source paragraph 1411, span 4: `Invoke-WebRequest`
- Source paragraph 1412, span 1: `authorization_servers`
- Source paragraph 1412, span 2: `scopes_supported`
- Source paragraph 1412, span 3: `authorization_endpoint`
- Source paragraph 1412, span 4: `token_endpoint`
- Source paragraph 1412, span 5: `registration_endpoint`
- Source paragraph 1412, span 6: `code_challenge_methods_supported`
- Source paragraph 1412, span 7: `["S256"]`
- Source paragraph 1412, span 8: `client_id_metadata_document_supported`
- Source paragraph 1412, span 9: `oauth_dance.py`
- Source paragraph 1412, span 10: `OAuthClientProvider`
- Source paragraph 1412, span 11: `fake_browser`
- Source paragraph 1414, span 1: `uv run python oauth_dance.py`
- Source paragraph 1416, span 1: `POST /mcp`
- Source paragraph 1416, span 2: `401`
- Source paragraph 1416, span 3: `GET`
- Source paragraph 1416, span 4: `POST /register`
- Source paragraph 1416, span 5: `code_challenge_method`
- Source paragraph 1416, span 6: `S256`
- Source paragraph 1416, span 7: `resource`
- Source paragraph 1416, span 8: `scope`
- Source paragraph 1416, span 9: `code`
- Source paragraph 1416, span 10: `state`
- Source paragraph 1416, span 11: `iss`
- Source paragraph 1416, span 12: `POST /token`
- Source paragraph 1422, span 1: `client_metadata_url`
- Source paragraph 1425, span 1: `401`
- Source paragraph 1430, span 1: `state`
- Source paragraph 1430, span 2: `iss`
- Source paragraph 1431, span 1: `421`
- Source paragraph 1434, span 1: `resource_metadata`
- Source paragraph 1434, span 2: `WWW-Authenticate`
- Source paragraph 1435, span 1: `Authorization`
- Source paragraph 1439, span 1: `state`
- Source paragraph 1439, span 2: `iss`
- Source paragraph 1439, span 3: `OAuthFlowError`
- Source paragraph 1440, span 1: `421 Invalid Host header`
- Source paragraph 1440, span 2: `transport_security=TransportSecuritySettings(allowed_hosts=[...], allowed_origins=[...])`
- Source paragraph 1440, span 3: `RequestStateSecurity`
