import json

import anyio

from fastmcp import Client
from fastmcp.exceptions import MCPError
from mcp.types import PromptReference, ResourceTemplateReference

from bookshop_server import mcp


def line(label: str, value) -> None:
    print(f"{label:<28}{json.dumps(value, default=str)}")


async def main() -> None:
    async with Client(mcp) as client:
        tools = await client.list_tools()
        line("tools", [tool.name for tool in tools])
        get_book = next(tool for tool in tools if tool.name == "get_book")
        line("get_book annotations", get_book.annotations.model_dump(by_alias=True, exclude_none=True))

        async def call(label: str, name: str, args: dict):
            result = await client.call_tool(name, args, raise_on_error=False)
            line(label, {
                "is_error": result.is_error,
                "text": result.content[0].text[:80],
                "structured": result.structured_content,
            })
            return result

        await call("search_books", "search_books", {"query": "le guin"})
        await call("invalid search", "search_books", {"query": "x", "limit": 999})
        basket = await call("create_basket", "create_basket", {})
        basket_id = basket.data.basket_id
        await call("add_to_basket", "add_to_basket", {"basket_id": basket_id, "sku": "BK-001"})

        resources = await client.list_resources()
        templates = await client.list_resource_templates()
        line("resources", [str(resource.uri) for resource in resources])
        line("resource templates", [template.uri_template for template in templates])
        for uri in ["catalog://stats", "books://BK-002", "manuals://returns.md"]:
            contents = await client.read_resource(uri)
            line(f"read {uri}", [contents[0].mime_type, contents[0].text[:40]])
        try:
            await client.read_resource("books://BK-999")
        except MCPError as exc:
            line("missing resource", [exc.code, exc.message])

        prompts = await client.list_prompts()
        line("prompts", [prompt.name for prompt in prompts])
        result = await client.get_prompt("book_club", {"sku": "BK-003"})
        line("book_club messages", [(message.role, message.content.text[:50]) for message in result.messages])

        completion = await client.complete(PromptReference(name="recommend"), {"name": "genre", "value": "s"})
        line("genre suggestions", completion.values)
        completion = await client.complete(ResourceTemplateReference(uri="books://{sku}"), {"name": "sku", "value": "BK-00"})
        line("SKU suggestions", completion.values)


anyio.run(main)
