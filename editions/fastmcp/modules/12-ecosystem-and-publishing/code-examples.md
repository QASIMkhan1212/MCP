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
