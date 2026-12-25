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
