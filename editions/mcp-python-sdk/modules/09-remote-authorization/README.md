# Module 9: Remote servers and authorization

*MCP Python SDK 2.x edition · Module 9 of 13*

Every server so far ran as a child process of one person's host, so whoever could start it already owned it. A remote server is different. It runs at a web address, many people and programs can reach it, and some of what it holds belongs to one user and not another. The moment a server leaves your laptop it needs to answer two questions on every request: who is asking, and are they allowed to ask this?

MCP answers with OAuth 2.1, the same family of standards that lets you sign in to a website with another account. This module explains who plays which role, walks the whole flow, builds a protected server, attacks it on purpose, watches a real sign-in happen, and ends with the checklist for putting a server on the internet.

### Goals

By the end of this module you can:

- name the three parties in MCP authorization and say what each one does and never does;
- trace a request from its first `401` to a working bearer token, step by step;
- explain why audience validation exists and demonstrate what happens without it;
- build a protected server with a token verifier and publish its discovery document;
- explain client registration, including why Client ID Metadata Documents replaced Dynamic Client Registration;
- list the settings that decide whether a deployed server works at all behind a real hostname.

### Why stdio does not use this

The specification says authorization is optional. A server on a local stdio pipe should not follow this flow at all and should read any credentials it needs from its environment, which is what Lab 7's `NOTEBOOK_DB` setting and the `env=` argument from Lab 8 did. A pipe has no `Authorization` header, so there is nothing to check, and the security boundary is the process that launched the server. Authorization matters for HTTP, and only for HTTP.

### The three parties

| Party | In OAuth terms | What it does | What it never does |
| --- | --- | --- | --- |
| The MCP client (a host) | OAuth client | Finds the authorization server, gets a token with the user's approval, sends it on every request | Sends a token to a server it was not issued for |
| Your MCP server | Resource server | Looks at the token on every request and decides whether to serve it | Sign anyone in, issue tokens, or accept a token meant for someone else |
| The authorization server | Authorization server | Signs the user in, asks for consent, issues tokens | Run inside your tool code. It is an identity provider such as Auth0, Keycloak or Entra, or one you operate separately |

The middle row is the one that surprises people. Your MCP server does not need a login page. It needs a way to verify tokens, and the SDK calls that one method a token verifier.

### The flow, step by step

The client starts knowing only the server's address. Everything else is discovered.

![OAuth sign-in flow · 9 steps, 3 parties](../../docs/assets/image7.png)

Steps 1 to 3 are discovery, steps 4 to 8 get a token, and step 9 uses it on every request. The user takes part only in the browser sign-in at steps 6 and 7. The table below explains each step.

| Step | What happens | Why |
| --- | --- | --- |
| 1. First request, no token | The server answers `401 Unauthorized` with a `WWW-Authenticate` header containing a `resource_metadata` address | The server says where to look next. It may also name the scope it needs |
| 2. Fetch the protected resource metadata | The client reads that document (RFC 9728). It lists `authorization_servers` | The client learns whom the server trusts to issue tokens |
| 3. Fetch the authorization server's metadata | The client reads RFC 8414 metadata (or OpenID Connect discovery) and checks that the `issuer` inside matches the address it asked | Finds the authorize and token endpoints. The `issuer` check stops one server posing as another |
| 4. Obtain a client ID | One of the registration options in the next section | The authorization server must know who is asking |
| 5. Prepare the request | The client makes a PKCE code challenge (method `S256`), a random `state`, and notes the expected issuer | PKCE stops a stolen authorization code being redeemed by someone else |
| 6. Send the user to sign in | A browser opens the authorization URL, which includes a `resource` parameter naming the MCP server | The user approves, and the token is tied to this one server |
| 7. Redirect back | The authorization server sends the browser to the client's redirect address with a one-time `code`, the `state`, and ideally an `iss` value | The client checks `state` and `iss` before using the code |
| 8. Exchange the code | The client posts the code and its PKCE verifier to the token endpoint, again with `resource` | The reply is the access token, and sometimes a refresh token |
| 9. Use the token | `Authorization: Bearer <token>` on every request. The server validates the token and that it was issued for this server | A token in a URL query string is forbidden, because URLs end up in logs |

The client does this once and then reuses the token until it expires. The SDK's client handles all nine steps for you, and you will watch it do so in Part B of the lab.

### Client registration

Step 4 hides a real problem. A client may meet thousands of servers it has never seen, and each authorization server needs to know who the client is. The spec lists three ways, and a client that supports all of them should try them in this order:

| Priority | Mechanism | How it works | Status |
| --- | --- | --- | --- |
| 1 | Pre-registration | A person registers the client with that authorization server in advance and the client stores the ID | Good when client and server have a relationship |
| 2 | Client ID Metadata Document (CIMD) | The client publishes a small JSON file at an HTTPS address, and that address is its client ID. The authorization server fetches the file to learn the client's name and allowed redirect addresses | Preferred for strangers. The authorization server advertises it with `client_id_metadata_document_supported` |
| 3 | Dynamic Client Registration (DCR) | The client posts its details to a `registration_endpoint` and receives a fresh ID | Deprecated in 2026-07-28. Earliest removal is a revision released at least twelve months later |
| 4 | Ask the person | The client prompts for an ID | Last resort |

CIMD solves the stranger problem without a registration database on every authorization server. The document must contain at least `client_id`, `client_name` and `redirect_uris`, and the `client_id` inside it must equal the file's own address exactly. The SDK's client supports it through a `client_metadata_url` setting and falls back to DCR when the authorization server does not advertise CIMD. The demo server in Part B does not, so the lab shows the DCR fallback.

### The rules that matter most

The specification has many requirements. These are the ones that prevent real attacks, and each is demonstrated in the lab:

| Rule | What it prevents | In the lab |
| --- | --- | --- |
| The server must check that a token was issued for itself (its audience), and clients send a `resource` parameter to make that possible | A token stolen from or issued for one service being replayed against another | Probe step 5, and Experiment 1 |
| A server must not forward the token it received to another API. If it calls an upstream service it acts as a client of that service and uses a separate token | The confused deputy problem: the upstream trusts the token as if the MCP server had vetted it, and audit trails stop making sense | Explained below |
| Tokens go in the `Authorization` header only, never in the URL | Tokens leaking through logs, history and referrer headers | Probe step 6 |
| Invalid and expired tokens get `401`, and the body does not say which problem it was | An attacker learning what is wrong with a guess | Probe steps 3 to 5 print identical answers |
| Insufficient permission gets `403` with `error="insufficient_scope"` and the scopes needed | Lets the client ask the user for more access instead of failing | Described below |
| PKCE with `S256`, a `state` value, and an `iss` check on the redirect | Code interception, forged redirects, and mix-up attacks where a hostile authorization server gets a code meant for an honest one | Part B experiments |
| Short-lived access tokens, kept confidential by whoever holds them | Limits damage from a leak | Not demonstrated |

The step-up flow works like this. When a token is valid but lacks a permission, the server replies `403` with a `WWW-Authenticate` header that carries `error="insufficient_scope"` and a `scope` value. The client then asks the user to approve the union of what it already had and what is now needed, and retries the original request a small number of times before giving up. The SDK's `required_scopes` setting applies to the whole server, and this lab's per-tool check inside a tool can only return a tool error, not an HTTP `403`. I did not run the HTTP step-up flow.

### Putting a server on the internet

Authorization is only one of the things that change when the address is no longer `127.0.0.1`. The SDK's deployment guide lists the ones that decide whether the server works at all:

| Item | What goes wrong | The fix |
| --- | --- | --- |
| Host allowlist | The default only accepts requests addressed to localhost, so a deployed server answers every request with `421 Invalid Host header`. The reason appears only in the server's own log | Pass `transport_security=TransportSecuritySettings(allowed_hosts=[...], allowed_origins=[...])` when you build the app |
| TLS ends at a proxy | The server thinks it is on plain HTTP and issues redirects to `http://`, which the Python client refuses to follow | Run uvicorn with `--proxy-headers` and `--forwarded-allow-ips` set to the proxy address |
| More than one worker | On 2026-07-28 nothing is held between requests, so any worker can serve any request. Legacy clients (2025-11-25 and earlier) use sessions held in one worker's memory and need sticky routing | Nothing for modern clients. Sticky sessions, or `stateless_http=True`, for legacy ones |
| Multi-round-trip tools across workers | The default `requestState` key is random per process, so a retry that reaches a different worker fails with `-32602` "Invalid or expired requestState" | Give every instance the same keys in `RequestStateSecurity(keys=[...])`, and the same server name or an explicit shared audience |
| Change notifications across replicas | A notification published on one replica does not reach a stream held by another | One shared `SubscriptionBus`. The SDK ships only an in-process one, so across processes you write one over Redis or similar |

The SDK deliberately has no `workers=` setting, no health route and no production settings object, because those belong to the ASGI server you deploy it with.

### Lab 9: Protect a server, attack it, then watch a real sign-in

Part A builds a resource server with a token verifier and attacks it with raw requests. Part B runs the SDK's own demo authorization server and shows the real flow with a script standing in for the browser. Everything was run on mcp 2.3.0 with Python 3.13.

**Step 1: write the protected server.** Save this as `secure_notes.py` in your `notebook` project folder from Lab 7. It reuses that project's environment, so there is nothing new to install. The tokens in the table stand in for what a real authorization server would have issued.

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

Three settings do the work. `token_verifier` is the whole integration: one async method that takes the raw token and returns an `AccessToken` or `None`. `AuthSettings` names the authorization server you trust (`issuer_url`), the exact public address of this endpoint (`resource_server_url`), and the permission every token must carry (`required_scopes`). `validate_token_resource=True` makes the server reject any token whose `resource` is not that address. Inside a tool, `get_access_token()` returns whatever your verifier built for the current request, which is how `whoami` knows the caller. The `NOTES` list is shared by every caller, which is fine for a lab and wrong for a real multi-user server, where you would key data by `token.subject`.

**Step 2: start it.** In one terminal, from the project folder: `uv run python secure_notes.py`. Leave it running. It serves `http://127.0.0.1:8000/mcp`.

**Step 3: attack it with raw requests.** Save this as `probe_auth.py` and run it in a second terminal with `uv run python probe_auth.py`. It uses only the standard library, so you see exactly what goes over the wire.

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

The output, shortened where steps repeat:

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

Read the output against the module:

- Step 1 is the discovery trigger. The `resource_metadata` address in the header is exactly where step 2 fetched its document, and that document names the authorization server a client should go to. You wrote none of it. The SDK built it from `AuthSettings`.
- Steps 3 to 5 return the same answer for three different problems: unknown token, expired token, and a valid token for the wrong server. A client learns only that its token was not accepted.
- Step 5 is the important one. That token is real and unexpired, and it carries the right permission. It was refused only because it was issued for another address. This is audience validation working.
- Step 6 shows the token placed in the URL being ignored, so the request counts as having no token at all.
- Step 8 shows that the Host check runs even for a valid token. Remember it for the deployment section.

**Step 4: use it with the real client.** Save this as `client_auth.py` and run it with the server still up. The client reaches the server through an `httpx2.AsyncClient` that carries the header, because the Streamable HTTP transport has no `headers=` setting of its own.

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

The note number depends on how many times you have run the script since the server started. Two different layers are visible. The read-only token passed the door (authentication) but was refused one tool (authorization), and the refusal came back as a readable tool error the model could act on. The last case shows how little a client reports when the door itself refuses it. Without an OAuth provider attached, a `401` reaches you as an `MCPError` with a generic message, and when you use `async with` it arrives wrapped in an exception group, which is why the script unwraps it. If a client fails like this, repeat the request with plain HTTP, as in `probe_auth.py`, to see the real status code.

**Step 5: Experiment 1, switch audience validation off.** Stop the server, change `validate_token_resource=True` to `False` in `secure_notes.py`, start it again and rerun `probe_auth.py`. Step 5 now prints this instead of a refusal:

```text
--- 5. a real token, issued for a different server
HTTP 200
tools: ['list_notes', 'add_note', 'whoami']
```

That is the vulnerability the spec calls out. The server accepted a token meant for `https://other.example.com/mcp`, so anyone who can obtain a token for any service that shares this authorization server could use it here. Change the setting back. The SDK's documentation notes that leaving this setting unset currently behaves like `False` with a deprecation warning, and that a future major version makes `True` the default for resource servers, so set it explicitly. Use it when your authorization server binds tokens to the `resource` the client requested. If it uses its own audience names, such as an Auth0 API identifier, check the `aud` claim inside your verifier and return `None` for tokens that are not for you.

**Step 6: Experiment 2, the Host allowlist.** Stop `secure_notes.py` first. Save this as `deployed_notes.py`. It is the SDK's deployment example, with no authorization so that you can see the Host check alone.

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

Save this as `host_probe.py`. Start the app with `uv run uvicorn deployed_notes:app --port 8002` and run the probe in a second terminal.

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

```text
Host: mcp.example.com                            -> HTTP 200 (tools listed)
Host: mcp.example.com:8443                       -> HTTP 200 (tools listed)
Host: 127.0.0.1:8002 (what a local test uses)    -> HTTP 421 Invalid Host header
Host: evil.example                               -> HTTP 421 Invalid Host header
```

The allowlist protects a local server from a web page that tricks a browser into talking to it under a different name (DNS rebinding). Once you set it, it also rejects your own local address, so list `127.0.0.1` too while you test, or you will spend an afternoon wondering why a working server answers `421`. That response is plain text and not a JSON-RPC error, so an MCP client shows only a generic transport failure, and the useful message is only in the server's log. Stop the server when you are done.

**Step 7: Part B, watch a real sign-in.** Part A faked the tokens. Now run a genuine authorization server and a client that completes the whole flow. The SDK repository includes demo servers for this. They are labelled by their authors as simplified and not production-ready, so use them to learn, never to protect anything real. Get the code and add the two packages the demo needs:

```text
git clone https://github.com/modelcontextprotocol/python-sdk
uv add pydantic-settings click
```

Start the authorization server in one terminal and the protected MCP server in another. Replace the path with the full path of your clone. On macOS or Linux, put `PYTHONPATH=` in front of each command. In PowerShell, run `$env:PYTHONPATH = "C:/full/path/to/python-sdk/examples/servers/simple-auth"` once in each terminal and then the command.

```dotenv
PYTHONPATH=/full/path/to/python-sdk/examples/servers/simple-auth uv run python -c "from mcp_simple_auth.auth_server import main; main()" --port=9000

PYTHONPATH=/full/path/to/python-sdk/examples/servers/simple-auth uv run python -c "from mcp_simple_auth.server import main; main()" --port=8001 --auth-server=http://localhost:9000 --transport=streamable-http
```

I ran the demo from the repository's main branch against mcp 2.3.0 and it worked, but the repository can move ahead of the released package, so if it fails for you, check that first. With both running, look at what they publish:

```bash
curl http://localhost:8001/.well-known/oauth-protected-resource/mcp
curl http://localhost:9000/.well-known/oauth-authorization-server
```

In PowerShell, type `curl.exe` instead of `curl`. Plain `curl` there is an alias for `Invoke-WebRequest`, which shows the reply differently and does not take curl's options. The Claude Code documentation gives the same advice.

The first returns the resource server's address, `authorization_servers` and `scopes_supported`. The second returns the authorization server's metadata, including its `authorization_endpoint`, `token_endpoint`, a `registration_endpoint`, and `code_challenge_methods_supported` of `["S256"]`. It has no `client_id_metadata_document_supported`, so a client must fall back to Dynamic Client Registration. Now save this as `oauth_dance.py`. It uses the SDK's real `OAuthClientProvider`. The only fake part is `fake_browser`, which does by script what a person would do: open the address, sign in with the demo credentials, and follow the redirect back.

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

Run `uv run python oauth_dance.py`. The client's own code never touches a token, and this is what happens underneath:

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

Read it against the flow table. The first `POST /mcp` is step 1 and the `401` triggers everything else. The two `GET` lines are steps 2 and 3, and the metadata was fetched from two different ports, one for the resource server and one for the authorization server. The `POST /register` is the Dynamic Client Registration fallback, because this demo authorization server does not advertise Client ID Metadata Documents. The authorization URL carries `code_challenge_method` `S256`, the `resource` address of the MCP server, and the requested `scope`. The redirect back carries only `code` and `state`. This demo authorization server does not send an `iss` value, and the spec's validation table says a client proceeds when the server neither advertises nor sends it. After `POST /token`, every request to the MCP server carries the bearer token, and the original request is replayed automatically. The stored registration shows what the demo issued. Notice that the demo gave no refresh token, so when this token expires the whole flow would run again.

**Step 8: Experiment 3, forge the redirect.** Run the script twice more, with the callback altered, and watch the client refuse to continue:

```bash
uv run python oauth_dance.py tamper-state
uv run python oauth_dance.py tamper-iss
```

```text
FAILED: mcp.client.auth.exceptions.OAuthFlowError -> State parameter mismatch: not-the-state-we-sent != <the random state the client generated>
FAILED: mcp.client.auth.exceptions.OAuthFlowError -> Authorization response iss mismatch: http://evil.example != http://localhost:9000/
```

The first simulates an attacker who injects a redirect the user never started. The second simulates a hostile authorization server trying to pass the client a code meant for an honest one, a mix-up attack. In both cases the client throws the code away before sending it anywhere. Stop both demo servers when you finish.

I did not run the other registration and grant types. The SDK's documentation covers Client ID Metadata Documents through `client_metadata_url`, a machine-to-machine client credentials provider, and an identity assertion grant for enterprise setups, and the course has not tested them.

### Check yourself

1. In OAuth terms, what is your MCP server, and what does it never do?
1. What does a `401` from an MCP server tell a client to do next?
1. Why should a stdio server not use this OAuth flow?
1. List the client registration mechanisms in priority order. Which one is deprecated, and what replaced it?
1. What did step 5 of the probe show, and what did Experiment 1 change?
1. Why is passing the client's token on to another API forbidden, and what should a server do instead?
1. What do the `state` and `iss` checks defend against, and what happened when the lab tampered with them?
1. Your server works locally but answers every request with `421` once deployed. Why, and how do you fix it? Also name the two things all instances must share for multi-round-trip tools to survive load balancing.

Answers (cover them while you work):

1. A resource server. It checks the token on every request, and it never signs users in or issues tokens. That job belongs to the authorization server.
1. To follow the `resource_metadata` address in the `WWW-Authenticate` header, read the protected resource metadata, find the authorization server, discover its endpoints, register or identify itself, run the authorization code flow with PKCE, and retry with the token.
1. A pipe has no `Authorization` header, and its security boundary is the process that launched the server. The spec says to take credentials from the environment instead.
1. Pre-registration first, then Client ID Metadata Documents, then Dynamic Client Registration, then asking the person. Dynamic Client Registration is deprecated in 2026-07-28, and Client ID Metadata Documents replaced it.
1. A valid, unexpired token with the right permission was still refused because it was issued for a different server. Experiment 1 turned off audience validation, and the same token was then accepted.
1. Accepting tokens meant for other services, or forwarding them, lets an attacker reuse a token across services, breaks the upstream's own controls and audit trail, and creates a confused deputy. A server that calls an upstream API should act as that API's client and use a separate token issued for it.
1. `state` ties the redirect to a request this client started, which stops forged redirects. `iss` identifies which authorization server answered, which stops mix-up attacks. The client raised `OAuthFlowError` for both and did not send the code anywhere.
1. The default allowlist accepts only localhost addresses, so a request for your real hostname is refused with `421 Invalid Host header`. Pass `transport_security=TransportSecuritySettings(allowed_hosts=[...], allowed_origins=[...])`. For multi-round-trip tools, every instance needs the same `RequestStateSecurity` keys and the same server name, or an explicit shared audience.

Sources: [MCP specification: Authorization](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization), [Authorization server discovery](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization/authorization-server-discovery), [Client registration](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization/client-registration), [Authorization security considerations](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization/security-considerations), [Security best practices](https://modelcontextprotocol.io/docs/2026-07-28/tutorials/security/security_best_practices), [Python SDK: Authorization](https://github.com/modelcontextprotocol/python-sdk/blob/main/docs/run/authorization.md), [OAuth clients](https://github.com/modelcontextprotocol/python-sdk/blob/main/docs/client/oauth-clients.md), [Deploy and scale](https://github.com/modelcontextprotocol/python-sdk/blob/main/docs/run/deploy.md). All code in this module was run on mcp 2.3.0 except the registration and grant types listed above.

---

**Runnable code and tests:** [`examples/`](examples/).

[Previous: Module 08 — Build a client and an agent loop](../08-mcp-client-and-agent-loop/) · [Next: Module 10 — Security](../10-security/)
