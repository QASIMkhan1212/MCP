"""Run the full OAuth flow against the SDK's demo servers, with a script standing in for the browser."""
import sys
from urllib.parse import parse_qs, urlparse

import anyio
import httpx2
from pydantic import AnyUrl

from fastmcp import Client
from fastmcp.client.transports.http import StreamableHttpTransport
from mcp.client.auth import AuthorizationCodeResult, OAuthClientProvider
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

    def make_http_client(**kwargs):
        kwargs.setdefault("timeout", httpx2.Timeout(30.0, read=300.0))
        kwargs["event_hooks"] = hooks
        return httpx2.AsyncClient(**kwargs)

    transport = StreamableHttpTransport(
        SERVER,
        auth=oauth,
        httpx_client_factory=make_http_client,
    )
    async with Client(transport) as client:
        print("\nconnected, protocol", client.protocol_version)
        print("tools:", [t.name for t in await client.list_tools()])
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
    raise
