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
    declared = re.search(r'MCPServer\([^)]*version="([^"]+)"', code)
    versions = {
        "pyproject.toml": project["version"],
        "server.json": server.get("version"),
        "server.json package": package.get("version"),
        "MCPServer(version=...)": declared.group(1) if declared else None,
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
