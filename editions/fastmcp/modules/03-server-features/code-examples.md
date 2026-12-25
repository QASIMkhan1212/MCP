# Module 3: Server features: tools, resources and prompts

Code excerpts FastMCP adaptation of `MCP_Course.docx`. Source paragraph numbers refer to the document XML order.
Block excerpts preserve their line breaks; inline code is listed separately. Fragments and sample output are not guaranteed to run on their own.

## Block excerpts

### Excerpt 01 (source paragraph 0415)

```json
{
  "name": "get_book",
  "title": "Get one book",
  "description": "Fetch one book by its SKU, for example BK-001.",
  "inputSchema": {
    "type": "object",
    "properties": {"sku": {"type": "string"}},
    "required": ["sku"]
  },
  "outputSchema": {
    "type": "object",
    "properties": {
      "sku": {"type": "string"},
      "title": {"type": "string"},
      "author": {"type": "string"},
      "genre": {"type": "string", "enum": ["sci-fi", "fantasy", "mystery"]},
      "price": {"type": "number", "description": "Price in US dollars."}
    },
    "required": ["sku", "title", "author", "genre", "price"]
  },
  "annotations": {"readOnlyHint": true, "openWorldHint": false}
}
```

### Excerpt 02 (source paragraph 0538)

```text
# Returns policy

Customers may return unread books within 30 days.
```

### Excerpt 03 (source paragraph 0540)

```python
from pathlib import Path
from typing import Annotated, Literal
from uuid import uuid4

from pydantic import BaseModel, Field

from fastmcp import FastMCP
from fastmcp.exceptions import NotFoundError, ToolError
from fastmcp.prompts import Message
from mcp.shared.path_security import safe_join
from mcp.types import (
    Completion,
    CompletionArgument,
    CompletionContext,
    PromptReference,
    ResourceTemplateReference,
    ToolAnnotations,
)

mcp = FastMCP(
    "Bookshop",
    version="0.1.0",
    cache_ttl=5,
    cache_scope="private",
)
READ_ONLY = ToolAnnotations(read_only_hint=True, open_world_hint=False)
MUTATING = ToolAnnotations(destructive_hint=False, open_world_hint=False)


class Book(BaseModel):
    sku: str
    title: str
    author: str
    genre: Literal["sci-fi", "fantasy", "mystery"]
    price: float = Field(description="Price in US dollars.")


class Basket(BaseModel):
    basket_id: str
    skus: list[str]
    total: float


BOOKS = {
    b.sku: b
    for b in [
        Book(sku="BK-001", title="Dune", author="Frank Herbert", genre="sci-fi", price=9.99),
        Book(sku="BK-002", title="Neuromancer", author="William Gibson", genre="sci-fi", price=8.99),
        Book(sku="BK-003", title="The Hobbit", author="J.R.R. Tolkien", genre="fantasy", price=10.99),
        Book(sku="BK-004", title="A Wizard of Earthsea", author="Ursula K. Le Guin", genre="fantasy", price=7.99),
        Book(sku="BK-005", title="Murder on the Orient Express", author="Agatha Christie", genre="mystery", price=7.49),
    ]
}
GENRES = ["fantasy", "mystery", "sci-fi"]
BASKETS: dict[str, list[str]] = {}
MANUALS = Path(__file__).parent / "manuals"



# ---- Tools: the model decides when to call them ----------------------------


@mcp.tool(annotations=READ_ONLY)
def search_books(
    query: Annotated[str, Field(description="Part of a title or an author name.")],
    limit: Annotated[int, Field(ge=1, le=20, description="Maximum number of results.")] = 5,
) -> list[Book]:
    """Search the catalog by title or author."""
    q = query.lower()
    hits = [b for b in BOOKS.values() if q in b.title.lower() or q in b.author.lower()]
    return hits[:limit]


@mcp.tool(annotations=READ_ONLY)
def get_book(sku: str) -> Book:
    """Fetch one book by its SKU, for example BK-001."""
    if sku not in BOOKS:
        raise ToolError(f"No book with SKU {sku!r}. Use search_books to find a valid SKU.")
    return BOOKS[sku]


def _basket(basket_id: str) -> Basket:
    skus = BASKETS[basket_id]
    return Basket(basket_id=basket_id, skus=skus, total=round(sum(BOOKS[s].price for s in skus), 2))


@mcp.tool(annotations=MUTATING)
def create_basket() -> Basket:
    """Start an empty basket. Baskets live in server memory and vanish when the server restarts."""
    basket_id = f"bsk_{uuid4().hex[:8]}"
    BASKETS[basket_id] = []
    return _basket(basket_id)


@mcp.tool(annotations=MUTATING)
def add_to_basket(basket_id: str, sku: str) -> Basket:
    """Add one book to a basket made by create_basket."""
    if basket_id not in BASKETS:
        raise ToolError(f"Unknown basket {basket_id!r}. Call create_basket to start a new one.")
    if sku not in BOOKS:
        raise ToolError(f"No book with SKU {sku!r}. Use search_books to find a valid SKU.")
    BASKETS[basket_id].append(sku)
    return _basket(basket_id)


# ---- Resources: the application decides when to read them ------------------


@mcp.resource("catalog://stats", mime_type="application/json")
def catalog_stats() -> dict[str, int]:
    """Counts for the whole catalog."""
    return {"books": len(BOOKS), "genres": len(GENRES)}


@mcp.resource("books://{sku}", mime_type="application/json")
def book_record(sku: str) -> str:
    """The full record for one book."""
    if sku not in BOOKS:
        raise NotFoundError(f"No book with SKU {sku!r}.")
    return BOOKS[sku].model_dump_json()


@mcp.resource("manuals://{path}", )
def read_manual(path: str) -> str:
    """A staff manual page, served from the manuals folder."""
    file = safe_join(MANUALS, path)
    if not file.is_file():
        raise NotFoundError(f"No manual at {path!r}.")
    return file.read_text(encoding="utf-8")


# ---- Prompts: the user picks them from a menu ------------------------------


@mcp.prompt
def recommend(
    genre: Annotated[str, Field(description="sci-fi, fantasy or mystery.")],
    max_price: Annotated[str, Field(description="Highest price in dollars, or 'any'.")] = "any",
) -> str:
    """Ask for one recommendation from the catalog."""
    return f"Use the Bookshop tools to recommend one {genre} book (budget: {max_price}). Explain why it fits."


@mcp.prompt
def book_club(sku: Annotated[str, Field(description="SKU of the book to discuss.")]) -> list[Message]:
    """Start a book-club planning chat about one book."""
    return [
        Message(f"Plan a book-club meeting about the book with SKU {sku}. Look it up first.", role="user"),
        Message("I'll look the book up, then suggest three discussion questions.", role="assistant"),
    ]


# ---- Completions: autocomplete for prompt arguments and template params ----


@mcp.completion()
async def complete(
    ref: PromptReference | ResourceTemplateReference,
    argument: CompletionArgument,
    context: CompletionContext | None,
) -> Completion | None:
    if isinstance(ref, PromptReference) and argument.name == "genre":
        return Completion(values=[g for g in GENRES if g.startswith(argument.value)])
    if isinstance(ref, ResourceTemplateReference) and argument.name == "sku":
        return Completion(values=[s for s in BOOKS if s.startswith(argument.value.upper())])
    return None


if __name__ == "__main__":
    mcp.run()
```

### Excerpt 04 (source paragraph 0542)

```python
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
```

### Excerpt 05 (source paragraph 0544)

```bash
uv run python tour.py
```

### Excerpt 06 (source paragraph 0546)

```text
 tools: [search_books, get_book, create_basket, add_to_basket]
 invalid search: {"is_error": true, ...}
 resources: [catalog://stats]
 resource templates: [books://{sku}, manuals://{path}]
 prompts: [recommend, book_club]
 genre suggestions: [sci-fi]
 SKU suggestions: [BK-001, BK-002, BK-003, BK-004, BK-005]
```

### Excerpt 07 (source paragraph 0549)

```python
import json
import subprocess
import sys

META = {
    "io.modelcontextprotocol/protocolVersion": "2026-07-28",
    "io.modelcontextprotocol/clientInfo": {"name": "wire", "version": "0.1"},
    "io.modelcontextprotocol/clientCapabilities": {},
}

server = subprocess.Popen(
    [sys.executable, "bookshop_server.py"],
    stdin=subprocess.PIPE,
    stdout=subprocess.PIPE,
    stderr=subprocess.DEVNULL,
    text=True,
    encoding="utf-8",
)
next_id = 0


def call(label: str, method: str, params: dict | None = None) -> dict:
    global next_id
    next_id += 1
    request = {"jsonrpc": "2.0", "id": next_id, "method": method, "params": {**(params or {}), "_meta": META}}
    server.stdin.write(json.dumps(request) + "\n")
    server.stdin.flush()
    reply = json.loads(server.stdout.readline())
    body = reply.get("error") or {k: v for k, v in reply["result"].items() if k != "_meta"}
    print(f"--- {label}\n{json.dumps(body)[:400]}")
    return reply


call("unknown tool", "tools/call", {"name": "no_such_tool", "arguments": {}})
call("bad argument", "tools/call", {"name": "search_books", "arguments": {"query": "x", "limit": 999}})
call("missing argument", "tools/call", {"name": "get_book", "arguments": {}})
call("tool error", "tools/call", {"name": "get_book", "arguments": {"sku": "BK-999"}})
call("resource not found", "resources/read", {"uri": "books://BK-999"})
call("no template matches", "resources/read", {"uri": "nothing://here"})
call("path traversal", "resources/read", {"uri": "manuals://../bookshop_server.py"})
call("prompt missing argument", "prompts/get", {"name": "recommend", "arguments": {}})
call("prompt unknown", "prompts/get", {"name": "nope", "arguments": {}})
call("method not found", "tools/delete", {})
server.stdin.close()
server.wait(timeout=10)
```

### Excerpt 08 (source paragraph 0551)

```bash
uv run python wire.py
```

### Excerpt 09 (source paragraph 0553)

```text
--- unknown tool
{"content": [{"text": "Unknown tool: no_such_tool", "type": "text"}], "isError": true, "resultType": "complete"}
--- bad argument
{"content": [{"text": "Error executing tool search_books: 1 validation error for search_booksArguments\nlimit\n  Input should be less than or equal to 20 [type=less_than_equal, input_value=999, input_type=int]\n    For further information visit https://errors.pydantic.dev/2.14/v/less_than_equal", "type": "text"}], "isError": true, "resultType": "complete"}
--- missing argument
{"content": [{"text": "Error executing tool get_book: 1 validation error for get_bookArguments\nsku\n  Field required [type=missing, input_value={}, input_type=dict]\n    For further information visit https://errors.pydantic.dev/2.14/v/missing", "type": "text"}], "isError": true, "resultType": "complete"}
--- tool error
{"content": [{"text": "Error executing tool get_book: No book with SKU 'BK-999'. Use search_books to find a valid SKU.", "type": "text"}], "isError": true, "resultType": "complete"}
--- resource not found
{"code": -32602, "message": "No book with SKU 'BK-999'.", "data": {"uri": "books://BK-999"}}
--- no template matches
{"code": -32602, "message": "Unknown resource: nothing://here", "data": {"uri": "nothing://here"}}
--- path traversal
{"code": -32602, "message": "Unknown resource: manuals://../bookshop_server.py", "data": {"uri": "manuals://../bookshop_server.py"}}
--- prompt missing argument
{"code": -32603, "message": "Internal server error"}
--- prompt unknown
{"code": -32603, "message": "Internal server error"}
--- method not found
{"code": -32601, "message": "Method not found", "data": "tools/delete"}
```

### Excerpt 10 (source paragraph 0559)

```python
import json
import sys

import anyio

from fastmcp import Client

from bookshop_server import mcp


def parse_arguments(items: list[str]) -> dict:
    """Read name=value pairs, or a single JSON object. The pairs work the same in every shell."""
    if len(items) == 1 and items[0].startswith("{"):
        return json.loads(items[0])
    pairs = [item.partition("=") for item in items]
    return {key: value for key, _, value in pairs}


async def main(name: str, arguments: dict) -> None:
    async with Client(mcp) as client:
        result = await client.call_tool(name, arguments)
        print(json.dumps(result.model_dump(by_alias=True, exclude_none=True, mode="json"), indent=2))


anyio.run(main, sys.argv[1], parse_arguments(sys.argv[2:]))
```

### Excerpt 11 (source paragraph 0561)

```python
@mcp.tool
def broken_lookup(sku: str) -> str:
    """Lab only: hits an unexpected KeyError."""
    return {"BK-001": "Dune"}[sku]


@mcp.tool
def polite_failure(sku: str) -> str:
    """Lab only: returns error text instead of raising."""
    return f"Error: no book {sku}"
```

### Excerpt 12 (source paragraph 0564)

```text
for uri in ["manuals://returns.md", "manuals://../bookshop_server.py", "manuals://..%2Fbookshop_server.py",
            "manuals://%2E%2E/bookshop_server.py", "manuals://sub/../../bookshop_server.py", "manuals:///etc/passwd"]:
    call(uri, "resources/read", {"uri": uri})
```

## Inline code
