import json

import anyio

from mcp import Client, MCPError
from mcp.types import PromptReference, ResourceTemplateReference

from bookshop_server import mcp


def dump(result) -> dict:
    return result.model_dump(by_alias=True, exclude_none=True, mode="json")


def line(label: str, value) -> None:
    print(f"{label:<36}{json.dumps(value)}")


async def main() -> None:
    async with Client(mcp) as client:
        print("== TOOLS")
        tools = dump(await client.list_tools())
        line("tools/list cache hints", [tools["ttlMs"], tools["cacheScope"]])
        for tool in tools["tools"]:
            line(f"  {tool['name']}", [tool.get("annotations"), "outputSchema" in tool])
        print(json.dumps(next(t for t in tools["tools"] if t["name"] == "get_book"), indent=2))

        async def call(label: str, name: str, args: dict) -> dict:
            r = dump(await client.call_tool(name, args))
            line(label, {"isError": r["isError"], "text": r["content"][0]["text"][:80], "structured": r.get("structuredContent")})
            return r

        await call("search_books", "search_books", {"query": "le guin"})
        await call("search_books limit=999", "search_books", {"query": "x", "limit": 999})
        await call("get_book BK-999", "get_book", {"sku": "BK-999"})
        basket = await call("create_basket", "create_basket", {})
        basket_id = basket["structuredContent"]["basket_id"]
        await call("add_to_basket", "add_to_basket", {"basket_id": basket_id, "sku": "BK-001"})

        print("\n== RESOURCES")
        listed = dump(await client.list_resources())
        line("resources/list", [(r["uri"], r["mimeType"]) for r in listed["resources"]])
        templates = dump(await client.list_resource_templates())
        line("resources/templates/list", [t["uriTemplate"] for t in templates["resourceTemplates"]])
        for uri in ["catalog://stats", "books://BK-002", "manuals://returns.md"]:
            r = dump(await client.read_resource(uri))
            line(f"read {uri}", [r["contents"][0]["mimeType"], r["contents"][0]["text"][:40], r["ttlMs"], r["cacheScope"]])
        for uri in ["books://BK-999", "manuals://../bookshop_server.py"]:
            try:
                await client.read_resource(uri)
            except MCPError as exc:
                line(f"read {uri}", [exc.code, exc.message, exc.data])

        print("\n== PROMPTS")
        prompts = dump(await client.list_prompts())
        for p in prompts["prompts"]:
            line(f"  {p['name']}", [(a["name"], a["required"]) for a in p["arguments"]])
        for name, args in [("recommend", {"genre": "sci-fi"}), ("book_club", {"sku": "BK-003"})]:
            r = dump(await client.get_prompt(name, args))
            line(f"prompts/get {name}", [(m["role"], m["content"]["text"][:50]) for m in r["messages"]])

        print("\n== COMPLETIONS")
        r = dump(await client.complete(PromptReference(name="recommend"), {"name": "genre", "value": "s"}))
        line("genre starting with 's'", r["completion"]["values"])
        r = dump(await client.complete(ResourceTemplateReference(uri="books://{sku}"), {"name": "sku", "value": "BK-00"}))
        line("sku starting with 'BK-00'", r["completion"]["values"])


anyio.run(main)
