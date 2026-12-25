# Module 12: The MCP ecosystem and where it is going

Code excerpts FastMCP adaptation of `MCP_Course.docx`. Source paragraph numbers refer to the document XML order.
Block excerpts preserve their line breaks; inline code is listed separately. Fragments and sample output are not guaranteed to run on their own.

## Block excerpts

### Excerpt 01 (source paragraph 2090)

```text
notebook-mcp/
  pyproject.toml
  README.md
  server.json
  server.schema.json
  check_release.py
  check_wheel.py
  try_installed.py
  src/
    notebook_mcp/
      __init__.py
      server.py
```

### Excerpt 02 (source paragraph 2092)

```python
def main() -> None:
    """The command that clients run: it speaks MCP over stdin and stdout."""
    mcp.run()


if __name__ == "__main__":
    main()
```

### Excerpt 03 (source paragraph 2094)

```text
"""A small MCP server that keeps notes in a SQLite file."""
```

### Excerpt 04 (source paragraph 2096)

```toml
[project]
name = "notebook-mcp"
version = "0.1.0"
description = "An MCP server that keeps short notes in a local SQLite file."
readme = "README.md"
requires-python = ">=3.10"
dependencies = ["fastmcp>=4.2.11,<5"]

[project.scripts]
notebook-mcp = "notebook_fastmcp:main"

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"
```

### Excerpt 05 (source paragraph 2098)

```text
# Notebook MCP server

Keeps short notes in a local SQLite file. Tools: `add_note`, `search_notes`, `delete_note`, `export_notes`.
Resource: `notes://{note_id}`. Prompt: `weekly_review`.

Run it with `uvx notebook-mcp`. Set `NOTEBOOK_DB` to the path of the SQLite file that should hold the notes. Without it, the notes live in memory and disappear when the server stops.

<!-- mcp-name: io.github.your-github-username/notebook -->
```

### Excerpt 06 (source paragraph 2101)

```json
{
  "$schema": "https://static.modelcontextprotocol.io/schemas/2025-12-11/server.schema.json",
  "name": "io.github.your-github-username/notebook",
  "title": "Notebook",
  "description": "Keep short notes in a local SQLite file: add, search, export and delete.",
  "version": "0.1.0",
  "packages": [
    {
      "registryType": "pypi",
      "identifier": "notebook-mcp",
      "version": "0.1.0",
      "runtimeHint": "uvx",
      "transport": {
        "type": "stdio"
      },
      "environmentVariables": [
        {
          "name": "NOTEBOOK_DB",
          "description": "Path of the SQLite file that stores the notes. Without it, notes are kept in memory only.",
          "isRequired": true,
          "format": "string"
        }
      ]
    }
  ]
}
```

### Excerpt 07 (source paragraph 2104)

```text
"""Check that this server is ready for the MCP Registry. Run it from the project folder."""
import json
import re
import sys
import tomllib
from pathlib import Path

from jsonschema.validators import validator_for

ROOT = Path(__file__).parent


def problems() -> list[str]:
    found: list[str] = []
    project = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]
    server = json.loads((ROOT / "server.json").read_text())
    schema = json.loads((ROOT / "server.schema.json").read_text())
    readme = (ROOT / "README.md").read_text()
    code = (ROOT / "src" / "notebook_mcp" / "server.py").read_text()

    # 1. The file matches the official schema.
    validator = validator_for(schema)(schema)
    for error in sorted(validator.iter_errors(server), key=lambda e: list(e.path)):
        where = "/".join(str(part) for part in error.path) or "(top level)"
        found.append(f"server.json {where}: {error.message}")

    # 2. It points at the package you actually build.
    package = (server.get("packages") or [{}])[0]
    if package.get("identifier") != project["name"]:
        found.append(f"server.json package {package.get('identifier')!r} is not the PyPI name {project['name']!r}")

    # 3. Every place that states a version states the same one.
    declared = re.search(r'FastMCP\([^)]*version="([^"]+)"', code)
    versions = {
        "pyproject.toml": project["version"],
        "server.json": server.get("version"),
        "server.json package": package.get("version"),
        "FastMCP(version=...)": declared.group(1) if declared else None,
    }
    if len(set(versions.values())) != 1:
        found.append(f"versions disagree: {versions}")

    # 4. PyPI will show the README, and the registry reads the ownership line from it.
    if project.get("readme") != "README.md":
        found.append("pyproject.toml must set readme = 'README.md', because the registry reads the ownership line from it")
    marker = re.search(r"mcp-name:\s*(\S+?)(?:\s|-->|$)", readme)
    if marker is None:
        found.append("README.md has no 'mcp-name: <server name>' line, so the registry cannot verify ownership")
    elif marker.group(1) != server.get("name"):
        found.append(f"README mcp-name {marker.group(1)!r} does not match server.json name {server.get('name')!r}")
    return found


if __name__ == "__main__":
    issues = problems()
    for issue in issues:
        print("PROBLEM:", issue)
    if not issues:
        print("OK: server.json is valid and consistent with pyproject.toml, the code and the README.")
    sys.exit(1 if issues else 0)
```

### Excerpt 08 (source paragraph 2106)

```bash
uv run python check_release.py
```

### Excerpt 09 (source paragraph 2108)

```text
OK: server.json is valid and consistent with pyproject.toml, the code and the README.
```

### Excerpt 10 (source paragraph 2111)

```text
"""Look inside a built wheel: its files, its command, and the ownership line the registry will read."""
import re
import sys
import zipfile

with zipfile.ZipFile(sys.argv[1]) as wheel:
    names = wheel.namelist()
    print("\n".join(names))
    print(wheel.read(next(n for n in names if n.endswith("entry_points.txt"))).decode().strip())
    description = wheel.read(next(n for n in names if n.endswith("METADATA"))).decode()
    print(re.findall(r"mcp-name:\s*\S+", description))
```

### Excerpt 11 (source paragraph 2113)

```bash
uv build
uv run python check_wheel.py dist/notebook_mcp-0.1.0-py3-none-any.whl
```

### Excerpt 12 (source paragraph 2115)

```text
Building source distribution...
Building wheel from source distribution...
Successfully built dist/notebook_mcp-0.1.0.tar.gz
Successfully built dist/notebook_mcp-0.1.0-py3-none-any.whl
notebook_mcp/__init__.py
notebook_mcp/server.py
notebook_mcp-0.1.0.dist-info/METADATA
notebook_mcp-0.1.0.dist-info/WHEEL
notebook_mcp-0.1.0.dist-info/entry_points.txt
notebook_mcp-0.1.0.dist-info/RECORD
[console_scripts]
notebook-mcp = notebook_fastmcp:main
['mcp-name: io.github.your-github-username/notebook']
```

### Excerpt 13 (source paragraph 2117)

```text
uvx --from dist/notebook_mcp-0.1.0-py3-none-any.whl notebook-mcp
```

### Excerpt 14 (source paragraph 2119)

```text
database ready at :memory:
```

### Excerpt 15 (source paragraph 2121)

```text
"""Run the built wheel the way a client would, with uvx, and talk to it over stdio."""
import sys
import tempfile
from pathlib import Path

import anyio

from fastmcp import Client
from fastmcp.client.transports import StdioTransport


async def main(wheel: str) -> None:
    with tempfile.TemporaryDirectory() as folder:
        database = Path(folder) / "notes.db"
        server = StdioTransport(
            command="uvx",
            args=["--from", str(Path(wheel).resolve()), "notebook-mcp"],
            env={"NOTEBOOK_DB": str(database)},
        )
        async with Client(server) as client:
            tools = await client.list_tools()
            print("tools:", [tool.name for tool in tools])
            result = await client.call_tool("add_note", {"text": "installed from the wheel"})
            print("add_note ->", result.content[0].text)
        print("database file created:", database.exists())


anyio.run(main, sys.argv[1])
```

### Excerpt 16 (source paragraph 2123)

```bash
uv run python try_installed.py dist/notebook_mcp-0.1.0-py3-none-any.whl
```

### Excerpt 17 (source paragraph 2125)

```text
database ready at /tmp/tmpk4or0qfm/notes.db
tools: ['add_note', 'search_notes', 'delete_note', 'export_notes']
added note 1
add_note -> {
  "id": 1,
  "text": "installed from the wheel",
  "tags": []
}
database closed
database file created: True
```

### Excerpt 18 (source paragraph 2128)

```bash
uv build
uv publish
mcp-publisher login github
mcp-publisher validate
mcp-publisher publish
```

### Excerpt 19 (source paragraph 2131)

```text
PROBLEM: server.json description: 'Keep short notes in a local SQLite file on your own machine, with tools to add, search, export and delete them, and a prompt for a weekly review.' is too long
```

### Excerpt 20 (source paragraph 2133)

```text
PROBLEM: README mcp-name 'io.github.your-github-username/notes' does not match server.json name 'io.github.your-github-username/notebook'
```

### Excerpt 21 (source paragraph 2135)

```text
PROBLEM: versions disagree: {'pyproject.toml': '0.2.0', 'server.json': '0.1.0', 'server.json package': '0.1.0', 'FastMCP(version=...)': '0.1.0'}
```

### Excerpt 22 (source paragraph 2137)

```text
PROBLEM: server.json name: 'notebook' does not match '^[a-zA-Z0-9.-]+/[a-zA-Z0-9._-]+$'
PROBLEM: README mcp-name 'io.github.your-github-username/notebook' does not match server.json name 'notebook'
```

## Inline code

- Source paragraph 1820, span 1: `server.json`
- Source paragraph 1859, span 1: `2027-03-30`
- Source paragraph 1860, span 1: `includeContext`
- Source paragraph 1888, span 1: `npx`
- Source paragraph 1888, span 2: `uvx`
- Source paragraph 1903, span 1: `io.github.username/server`
- Source paragraph 1903, span 2: `com.example/server`
- Source paragraph 1908, span 1: `server.json`
- Source paragraph 1912, span 1: `name`
- Source paragraph 1913, span 1: `io.github.username/server-name`
- Source paragraph 1914, span 1: `^[a-zA-Z0-9.-]+/[a-zA-Z0-9._-]+$`
- Source paragraph 1915, span 1: `description`
- Source paragraph 1918, span 1: `title`
- Source paragraph 1921, span 1: `version`
- Source paragraph 1924, span 1: `packages`
- Source paragraph 1925, span 1: `registryType`
- Source paragraph 1925, span 2: `identifier`
- Source paragraph 1925, span 3: `version`
- Source paragraph 1925, span 4: `runtimeHint`
- Source paragraph 1925, span 5: `transport`
- Source paragraph 1925, span 6: `environmentVariables`
- Source paragraph 1926, span 1: `registryType`
- Source paragraph 1926, span 2: `identifier`
- Source paragraph 1926, span 3: `transport`
- Source paragraph 1927, span 1: `remotes`
- Source paragraph 1928, span 1: `url`
- Source paragraph 1930, span 1: `repository`
- Source paragraph 1930, span 2: `websiteUrl`
- Source paragraph 1932, span 1: `websiteUrl`
- Source paragraph 1933, span 1: `name`
- Source paragraph 1933, span 2: `description`
- Source paragraph 1933, span 3: `version`
- Source paragraph 1937, span 1: `mcp-name: `
- Source paragraph 1939, span 1: `mcpName`
- Source paragraph 1939, span 2: `package.json`
- Source paragraph 1941, span 1: `mcp-name:`
- Source paragraph 1943, span 1: `server.json`
- Source paragraph 1943, span 2: `fileSha256`
- Source paragraph 1944, span 1: `name`
- Source paragraph 1944, span 2: `server.json`
- Source paragraph 1945, span 1: `mcp-publisher`
- Source paragraph 1948, span 1: `init`
- Source paragraph 1949, span 1: `server.json`
- Source paragraph 1949, span 2: `TODO:`
- Source paragraph 1950, span 1: `login github`
- Source paragraph 1951, span 1: `io.github.`
- Source paragraph 1952, span 1: `login github-oidc`
- Source paragraph 1954, span 1: `login dns`
- Source paragraph 1954, span 2: `login http`
- Source paragraph 1955, span 1: `com.example/server`
- Source paragraph 1956, span 1: `validate`
- Source paragraph 1958, span 1: `publish`
- Source paragraph 1960, span 1: `status`
- Source paragraph 1962, span 1: `logout`
- Source paragraph 1964, span 1: `GET https://registry.modelcontextprotocol.io/v0.1/servers?search=`
- Source paragraph 1965, span 1: `server.json`
- Source paragraph 1967, span 1: `vendor-prefix/name`
- Source paragraph 1967, span 2: `io.modelcontextprotocol`
- Source paragraph 1967, span 3: `extensions`
- Source paragraph 1967, span 4: `server/discover`
- Source paragraph 1967, span 5: `initialize`
- Source paragraph 1978, span 1: `io.modelcontextprotocol/ui`
- Source paragraph 1981, span 1: `io.modelcontextprotocol/tasks`
- Source paragraph 1996, span 1: `_meta.ui.resourceUri`
- Source paragraph 1996, span 2: `ui://`
- Source paragraph 1996, span 3: `_meta.ui.csp`
- Source paragraph 2001, span 1: `ttlMs`
- Source paragraph 2001, span 2: `cacheScope`
- Source paragraph 2005, span 1: `initialize`
- Source paragraph 2005, span 2: `server/discover`
- Source paragraph 2062, span 1: `SKILL.md`
- Source paragraph 2088, span 1: `uv run server.py`
- Source paragraph 2088, span 2: `pyproject.toml`
- Source paragraph 2088, span 3: `tomllib`
- Source paragraph 2088, span 4: `server.py`
- Source paragraph 2091, span 1: `server.py`
- Source paragraph 2091, span 2: `src/notebook_mcp/server.py`
- Source paragraph 2091, span 3: `if __name__ == "__main__":`
- Source paragraph 2091, span 4: `main`
- Source paragraph 2093, span 1: `src/notebook_mcp/__init__.py`
- Source paragraph 2095, span 1: `pyproject.toml`
- Source paragraph 2095, span 2: `README.md`
- Source paragraph 2099, span 1: `pyproject.toml`
- Source paragraph 2099, span 2: `readme`
- Source paragraph 2099, span 3: `[project.scripts]`
- Source paragraph 2099, span 4: `notebook-mcp`
- Source paragraph 2099, span 5: `main`
- Source paragraph 2099, span 6: `uvx notebook-mcp`
- Source paragraph 2099, span 7: `fastmcp>=4.2.11,<5`
- Source paragraph 2099, span 8: `your-github-username`
- Source paragraph 2100, span 1: `server.json`
- Source paragraph 2102, span 1: `name`
- Source paragraph 2102, span 2: `packages`
- Source paragraph 2102, span 3: `uvx`
- Source paragraph 2102, span 4: `NOTEBOOK_DB`
- Source paragraph 2102, span 5: `$schema`
- Source paragraph 2102, span 6: `server.schema.json`
- Source paragraph 2102, span 7: `docs/reference/server-json/draft/server.schema.json`
- Source paragraph 2103, span 1: `jsonschema`
- Source paragraph 2103, span 2: `mcp`
- Source paragraph 2109, span 1: `pyproject.toml`
- Source paragraph 2109, span 2: `server.json`
- Source paragraph 2109, span 3: `FastMCP(... version=...)`
- Source paragraph 2116, span 1: `database closed`
- Source paragraph 2120, span 1: `try_installed.py`
- Source paragraph 2120, span 2: `NOTEBOOK_DB`
- Source paragraph 2126, span 1: `database ready`
- Source paragraph 2126, span 2: `added note 1`
- Source paragraph 2126, span 3: `database closed`
- Source paragraph 2127, span 1: `your-github-username`
- Source paragraph 2127, span 2: `server.json`
- Source paragraph 2129, span 1: `uv publish`
- Source paragraph 2129, span 2: `mcp-publisher login github`
- Source paragraph 2129, span 3: `mcp-publisher publish`
- Source paragraph 2129, span 4: `mcp-name`
- Source paragraph 2129, span 5: `mcp-publisher status --status deprecated --message "Please upgrade" io.github.your-github-username/notebook 0.1.0`
- Source paragraph 2129, span 6: `validate`
- Source paragraph 2130, span 1: `server.json`
- Source paragraph 2130, span 2: `Keep short notes in a local SQLite file on your own machine, with tools to add, search, export and delete them, and a prompt for a weekly review.`
- Source paragraph 2132, span 1: `README.md`
- Source paragraph 2132, span 2: `notebook`
- Source paragraph 2132, span 3: `notes`
- Source paragraph 2134, span 1: `pyproject.toml`
- Source paragraph 2134, span 2: `version`
- Source paragraph 2134, span 3: `0.2.0`
- Source paragraph 2136, span 1: `server.json`
- Source paragraph 2136, span 2: `name`
- Source paragraph 2136, span 3: `notebook`
- Source paragraph 2142, span 1: `check_wheel.py`
- Source paragraph 2143, span 1: `NOTEBOOK_DB`
- Source paragraph 2144, span 1: `try_installed.py`
- Source paragraph 2144, span 2: `MCPError: Connection closed`
- Source paragraph 2144, span 3: `error: Failed to fetch: https://pypi.org/simple/mcp/`
- Source paragraph 2144, span 4: `invalid peer certificate: UnknownIssuer`
- Source paragraph 2144, span 5: `env`
- Source paragraph 2146, span 1: `mcp-publisher`
- Source paragraph 2147, span 1: `$schema`
- Source paragraph 2148, span 1: `mcp-publisher validate`
- Source paragraph 2155, span 1: `server.json`
- Source paragraph 2155, span 2: `io.github.sam/notes`
- Source paragraph 2155, span 3: `<!-- mcp-name: io.github.sam/notes. -->`
- Source paragraph 2155, span 4: `check_release.py`
- Source paragraph 2164, span 1: `io.github.sam/notes.`
- Source paragraph 2164, span 2: `io.github.sam/notes`
- Source paragraph 2164, span 3: `server.json`
- Source paragraph 2165, span 1: `extensions`
- Source paragraph 2165, span 2: `server/discover`
- Source paragraph 2169, span 1: `uv build`
- Source paragraph 2169, span 2: `mcp-publisher`
