import json
import sys
from pathlib import Path

import anyio

import pins
from fastmcp import Client
from workspace_server import mcp

PIN_FILE = Path("tool-pins.json")


async def main(approve: bool) -> None:
    async with Client(mcp) as client:
        current = await pins.snapshot(client)
    if approve or not PIN_FILE.exists():
        PIN_FILE.write_text(json.dumps(current, indent=2), encoding="utf-8")
        print("Approved and saved the definitions of:", ", ".join(current))
        return
    changes = pins.diff(json.loads(PIN_FILE.read_text(encoding="utf-8")), current)
    if not any(changes.values()):
        print("OK: every tool definition matches what you approved.")
        return
    for kind, names in changes.items():
        for name in names:
            print(f"{kind.upper()}: {name}")
    print("Read the new definitions, then run again with --approve if you accept them.")
    sys.exit(1)


anyio.run(main, "--approve" in sys.argv)
