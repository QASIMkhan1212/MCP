import json
import sys
from dataclasses import asdict, is_dataclass

from pydantic import BaseModel

import anyio

from fastmcp import Client

from bookshop_server import mcp
import failure_examples  # noqa: F401


def parse_arguments(items: list[str]) -> dict:
    """Read name=value pairs, or a single JSON object. The pairs work the same in every shell."""
    if len(items) == 1 and items[0].startswith("{"):
        return json.loads(items[0])
    pairs = [item.partition("=") for item in items]
    return {key: value for key, _, value in pairs}


def encode(value: object) -> object:
    if isinstance(value, BaseModel):
        return value.model_dump(mode="json", by_alias=True)
    if is_dataclass(value) and not isinstance(value, type):
        return asdict(value)
    raise TypeError(f"Cannot serialize {type(value).__name__}")


def result_data(value: object) -> dict:
    if isinstance(value, BaseModel):
        return value.model_dump(by_alias=True, exclude_none=True, mode="json")
    if is_dataclass(value) and not isinstance(value, type):
        return asdict(value)
    raise TypeError(f"Cannot serialize {type(value).__name__}")


async def main(name: str, arguments: dict) -> None:
    async with Client(mcp) as client:
        result = await client.call_tool(name, arguments, raise_on_error=False)
        print(json.dumps(result_data(result), indent=2, default=encode))


anyio.run(main, sys.argv[1], parse_arguments(sys.argv[2:]))
