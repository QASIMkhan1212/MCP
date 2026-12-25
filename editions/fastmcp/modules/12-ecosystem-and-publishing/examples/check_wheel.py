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
