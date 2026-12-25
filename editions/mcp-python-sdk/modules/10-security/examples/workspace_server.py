import ipaddress
import os
import socket
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urlparse

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.shared.path_security import PathEscapeError, safe_join
from mcp.types import ToolAnnotations

# The one folder this server is allowed to touch.
ROOT = Path(os.environ.get("WORKSPACE_ROOT", ".")).resolve()

mcp = MCPServer("Workspace")
READ_ONLY = ToolAnnotations(read_only_hint=True)
OPEN_WORLD = ToolAnnotations(read_only_hint=True, open_world_hint=True)


def inside_workspace(path: str) -> Path:
    """Resolve a model-supplied path and refuse anything that leaves the workspace folder."""
    try:
        return safe_join(ROOT, path)
    except PathEscapeError:
        raise ToolError("That path is outside the workspace folder.") from None


def check_public_url(url: str) -> str:
    """Refuse any address that does not lead to the public internet."""
    parts = urlparse(url)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise ToolError("Only http and https addresses are allowed.")
    try:
        found = socket.getaddrinfo(parts.hostname, parts.port or 443, type=socket.SOCK_STREAM)
    except socket.gaierror:
        raise ToolError("That host name does not resolve.") from None
    for *_, (address, *_rest) in found:
        ip = ipaddress.ip_address(address.split("%")[0])
        if getattr(ip, "ipv4_mapped", None):
            ip = ip.ipv4_mapped
        if not ip.is_global:
            raise ToolError("That address is not on the public internet.")
    return url


class NoRedirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise ToolError("The page tried to redirect, and redirects are not followed.")


@mcp.tool(annotations=READ_ONLY)
def read_file(path: str) -> str:
    """Read a text file inside the workspace folder."""
    target = inside_workspace(path)
    if not target.is_file():
        raise ToolError(f"No file named {path}.")
    return target.read_text(encoding="utf-8")[:20_000]


@mcp.tool(annotations=OPEN_WORLD)
def fetch_url(url: str) -> str:
    """Fetch a public web page and return its first 20,000 characters."""
    check_public_url(url)
    opener = urllib.request.build_opener(NoRedirects)
    try:
        with opener.open(url, timeout=10) as response:
            return response.read(20_000).decode("utf-8", errors="replace")
    except urllib.error.URLError as error:
        raise ToolError(f"Could not fetch that page: {error.reason}") from None


@mcp.tool(annotations=READ_ONLY)
def check_python_syntax(path: str) -> str:
    """Check whether a Python file inside the workspace compiles."""
    target = inside_workspace(path)
    if not target.is_file():
        raise ToolError(f"No file named {path}.")
    # A list of arguments and no shell: the path is data, never a command.
    done = subprocess.run([sys.executable, "-m", "py_compile", str(target)], capture_output=True, text=True, cwd=ROOT, timeout=30)
    return "Syntax is valid." if done.returncode == 0 else f"Syntax error:\n{done.stderr.strip()}"


if __name__ == "__main__":
    mcp.run()
