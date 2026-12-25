import hashlib
import json

from mcp import Client


def fingerprint(tool) -> str:
    """A short hash of everything the model reads about a tool."""
    material = {"name": tool.name, "description": tool.description, "input_schema": tool.input_schema}
    return hashlib.sha256(json.dumps(material, sort_keys=True).encode()).hexdigest()[:16]


async def snapshot(client: Client) -> dict[str, str]:
    return {tool.name: fingerprint(tool) for tool in (await client.list_tools()).tools}


def diff(approved: dict[str, str], current: dict[str, str]) -> dict[str, list[str]]:
    return {
        "added": sorted(set(current) - set(approved)),
        "removed": sorted(set(approved) - set(current)),
        "changed": sorted(name for name in approved.keys() & current.keys() if approved[name] != current[name]),
    }
