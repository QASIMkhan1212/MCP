# Module 3: Server features: tools, resources and prompts

Code excerpts extracted from `MCP_Course.docx`. Source paragraph numbers refer to the document XML order.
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

from mcp.server import CacheHint, MCPServer
from mcp.server.mcpserver.exceptions import ResourceNotFoundError, ToolError
from mcp.server.mcpserver.prompts.base import AssistantMessage, Message, UserMessage
from mcp.shared.path_security import safe_join
from mcp.types import (
    Completion,
    CompletionArgument,
    CompletionContext,
    PromptReference,
    ResourceTemplateReference,
    ToolAnnotations,
)

mcp = MCPServer(
    "Bookshop",
    version="0.1.0",
    cache_hints={
        "tools/list": CacheHint(ttl_ms=60_000, scope="public"),
        "resources/read": CacheHint(ttl_ms=5_000),
    },
)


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

READ_ONLY = ToolAnnotations(read_only_hint=True, open_world_hint=False)
ADDITIVE = ToolAnnotations(destructive_hint=False, open_world_hint=False)


# ---- Tools: the model decides when to call them ----------------------------


@mcp.tool(title="Search the catalog", annotations=READ_ONLY)
def search_books(
    query: Annotated[str, Field(description="Part of a title or an author name.")],
    limit: Annotated[int, Field(ge=1, le=20, description="Maximum number of results.")] = 5,
) -> list[Book]:
    """Search the catalog by title or author."""
    q = query.lower()
    hits = [b for b in BOOKS.values() if q in b.title.lower() or q in b.author.lower()]
    return hits[:limit]


@mcp.tool(title="Get one book", annotations=READ_ONLY)
def get_book(sku: str) -> Book:
    """Fetch one book by its SKU, for example BK-001."""
    if sku not in BOOKS:
        raise ToolError(f"No book with SKU {sku!r}. Use search_books to find a valid SKU.")
    return BOOKS[sku]


def _basket(basket_id: str) -> Basket:
    skus = BASKETS[basket_id]
    return Basket(basket_id=basket_id, skus=skus, total=round(sum(BOOKS[s].price for s in skus), 2))


@mcp.tool(annotations=ADDITIVE)
def create_basket() -> Basket:
    """Start an empty basket. Baskets live in server memory and vanish when the server restarts."""
    basket_id = f"bsk_{uuid4().hex[:8]}"
    BASKETS[basket_id] = []
    return _basket(basket_id)


@mcp.tool(annotations=ADDITIVE)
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
def book_record(sku: str) -> Book:
    """The full record for one book."""
    if sku not in BOOKS:
        raise ResourceNotFoundError(f"No book with SKU {sku!r}.")
    return BOOKS[sku]


@mcp.resource("manuals://{+path}", mime_type="text/markdown")
def read_manual(path: str) -> str:
    """A staff manual page, served from the manuals folder."""
    file = safe_join(MANUALS, path)
    if not file.is_file():
        raise ResourceNotFoundError(f"No manual at {path!r}.")
    return file.read_text(encoding="utf-8")


# ---- Prompts: the user picks them from a menu ------------------------------


@mcp.prompt(title="Recommend a book")
def recommend(
    genre: Annotated[str, Field(description="sci-fi, fantasy or mystery.")],
    max_price: Annotated[str, Field(description="Highest price in dollars, or 'any'.")] = "any",
) -> str:
    """Ask for one recommendation from the catalog."""
    return f"Use the Bookshop tools to recommend one {genre} book (budget: {max_price}). Explain why it fits."


@mcp.prompt(title="Plan a book club")
def book_club(sku: Annotated[str, Field(description="SKU of the book to discuss.")]) -> list[Message]:
    """Start a book-club planning chat about one book."""
    return [
        UserMessage(f"Plan a book-club meeting about the book with SKU {sku}. Look it up first."),
        AssistantMessage("I'll look the book up, then suggest three discussion questions."),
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
```

### Excerpt 05 (source paragraph 0544)

```bash
uv run python tour.py
```

### Excerpt 06 (source paragraph 0546)

```text
== TOOLS
tools/list cache hints              [60000, "public"]
  search_books                      [{"readOnlyHint": true, "openWorldHint": false}, true]
  get_book                          [{"readOnlyHint": true, "openWorldHint": false}, true]
  create_basket                     [{"destructiveHint": false, "openWorldHint": false}, true]
  add_to_basket                     [{"destructiveHint": false, "openWorldHint": false}, true]
(the get_book definition prints here)
search_books                        {"isError": false, "text": "{\n  \"sku\": \"BK-004\",\n  \"title\": \"A Wizard of Earthsea\",\n  \"author\": \"Ursula K. L", "structured": {"result": [{"sku": "BK-004", "title": "A Wizard of Earthsea", "author": "Ursula K. Le Guin", "genre": "fantasy", "price": 7.99}]}}
search_books limit=999              {"isError": true, "text": "Error executing tool search_books: 1 validation error for search_booksArguments\n", "structured": null}
get_book BK-999                     {"isError": true, "text": "Error executing tool get_book: No book with SKU 'BK-999'. Use search_books to fi", "structured": null}
create_basket                       {"isError": false, "text": "{\n  \"basket_id\": \"bsk_e9be0068\",\n  \"skus\": [],\n  \"total\": 0.0\n}", "structured": {"basket_id": "bsk_e9be0068", "skus": [], "total": 0.0}}
add_to_basket                       {"isError": false, "text": "{\n  \"basket_id\": \"bsk_e9be0068\",\n  \"skus\": [\n    \"BK-001\"\n  ],\n  \"total\": 9.99\n}", "structured": {"basket_id": "bsk_e9be0068", "skus": ["BK-001"], "total": 9.99}}

== RESOURCES
resources/list                      [["catalog://stats", "application/json"]]
resources/templates/list            ["books://{sku}", "manuals://{+path}"]
read catalog://stats                ["application/json", "{\n  \"books\": 5,\n  \"genres\": 3\n}", 5000, "private"]
read books://BK-002                 ["application/json", "{\n  \"sku\": \"BK-002\",\n  \"title\": \"Neuroma", 5000, "private"]
read manuals://returns.md           ["text/markdown", "# Returns policy\n\nCustomers may return u", 5000, "private"]
read books://BK-999                 [-32602, "No book with SKU 'BK-999'.", {"uri": "books://BK-999"}]
read manuals://../bookshop_server.py[-32602, "Unknown resource: manuals://../bookshop_server.py", {"uri": "manuals://../bookshop_server.py"}]

== PROMPTS
  recommend                         [["genre", true], ["max_price", false]]
  book_club                         [["sku", true]]
prompts/get recommend               [["user", "Use the Bookshop tools to recommend one sci-fi boo"]]
prompts/get book_club               [["user", "Plan a book-club meeting about the book with SKU B"], ["assistant", "I'll look the book up, then suggest three discussi"]]

== COMPLETIONS
genre starting with 's'             ["sci-fi"]
sku starting with 'BK-00'           ["BK-001", "BK-002", "BK-003", "BK-004", "BK-005"]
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

from mcp import Client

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
@mcp.tool()
def broken_lookup(sku: str) -> str:
    """Lab only: hits an unexpected KeyError."""
    return {"BK-001": "Dune"}[sku]


@mcp.tool()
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

- Source paragraph 0404, span 1: `tools/list`
- Source paragraph 0404, span 2: `tools/call`
- Source paragraph 0405, span 1: `resources/list`
- Source paragraph 0405, span 2: `resources/templates/list`
- Source paragraph 0405, span 3: `resources/read`
- Source paragraph 0406, span 1: `prompts/list`
- Source paragraph 0406, span 2: `prompts/get`
- Source paragraph 0408, span 1: `search_books`
- Source paragraph 0408, span 2: `create_basket`
- Source paragraph 0409, span 1: `books://BK-001`
- Source paragraph 0409, span 2: `catalog://stats`
- Source paragraph 0410, span 1: `recommend`
- Source paragraph 0410, span 2: `book_club`
- Source paragraph 0414, span 1: `get_book`
- Source paragraph 0414, span 2: `tools/list`
- Source paragraph 0414, span 3: `title`
- Source paragraph 0416, span 1: `inputSchema`
- Source paragraph 0416, span 2: `outputSchema`
- Source paragraph 0420, span 1: `name`
- Source paragraph 0422, span 1: `tools/call`
- Source paragraph 0423, span 1: `title`
- Source paragraph 0426, span 1: `description`
- Source paragraph 0429, span 1: `inputSchema`
- Source paragraph 0432, span 1: `outputSchema`
- Source paragraph 0434, span 1: `structuredContent`
- Source paragraph 0435, span 1: `annotations`
- Source paragraph 0438, span 1: `icons`
- Source paragraph 0441, span 1: `$schema`
- Source paragraph 0441, span 2: `{"type": "object", "additionalProperties": false}`
- Source paragraph 0441, span 3: `x-mcp-header`
- Source paragraph 0447, span 1: `readOnlyHint`
- Source paragraph 0449, span 1: `false`
- Source paragraph 0450, span 1: `destructiveHint`
- Source paragraph 0452, span 1: `true`
- Source paragraph 0453, span 1: `idempotentHint`
- Source paragraph 0455, span 1: `false`
- Source paragraph 0456, span 1: `openWorldHint`
- Source paragraph 0458, span 1: `true`
- Source paragraph 0460, span 1: `tools/call`
- Source paragraph 0460, span 2: `name`
- Source paragraph 0460, span 3: `arguments`
- Source paragraph 0464, span 1: `content`
- Source paragraph 0466, span 1: `text`
- Source paragraph 0466, span 2: `image`
- Source paragraph 0466, span 3: `audio`
- Source paragraph 0466, span 4: `resource_link`
- Source paragraph 0466, span 5: `resource`
- Source paragraph 0466, span 6: `audience`
- Source paragraph 0466, span 7: `priority`
- Source paragraph 0466, span 8: `lastModified`
- Source paragraph 0467, span 1: `structuredContent`
- Source paragraph 0469, span 1: `outputSchema`
- Source paragraph 0470, span 1: `isError`
- Source paragraph 0472, span 1: `true`
- Source paragraph 0473, span 1: `structuredContent`
- Source paragraph 0473, span 2: `structuredContent`
- Source paragraph 0473, span 3: `dict[str, ...]`
- Source paragraph 0473, span 4: `{"result": ...}`
- Source paragraph 0473, span 5: `search_books`
- Source paragraph 0474, span 1: `resultType: "input_required"`
- Source paragraph 0480, span 1: `error`
- Source paragraph 0481, span 1: `isError: true`
- Source paragraph 0481, span 2: `content`
- Source paragraph 0491, span 1: `No book with SKU 'BK-999'. Use search_books to find a valid SKU.`
- Source paragraph 0495, span 1: `ToolError("...")`
- Source paragraph 0496, span 1: `isError: true`
- Source paragraph 0496, span 2: `Error executing tool get_book: No book with SKU ...`
- Source paragraph 0497, span 1: `limit`
- Source paragraph 0498, span 1: `isError: true`
- Source paragraph 0500, span 1: `isError: true`
- Source paragraph 0500, span 2: `Field required`
- Source paragraph 0502, span 1: `isError: true`
- Source paragraph 0502, span 2: `Error executing tool broken_lookup`
- Source paragraph 0503, span 1: `Error: no book BK-999`
- Source paragraph 0504, span 1: `isError: false`
- Source paragraph 0506, span 1: `isError: true`
- Source paragraph 0506, span 2: `Unknown tool: no_such_tool`
- Source paragraph 0507, span 1: `-32602`
- Source paragraph 0508, span 1: `create_basket`
- Source paragraph 0508, span 2: `add_to_basket`
- Source paragraph 0514, span 1: `tools/list`
- Source paragraph 0518, span 1: `resources/list`
- Source paragraph 0518, span 2: `resources/templates/list`
- Source paragraph 0518, span 3: `catalog://stats`
- Source paragraph 0518, span 4: `books://{sku}`
- Source paragraph 0518, span 5: `books://BK-002`
- Source paragraph 0519, span 1: `resources/read`
- Source paragraph 0519, span 2: `uri`
- Source paragraph 0519, span 3: `contents`
- Source paragraph 0519, span 4: `uri`
- Source paragraph 0519, span 5: `mimeType`
- Source paragraph 0519, span 6: `text`
- Source paragraph 0519, span 7: `blob`
- Source paragraph 0520, span 1: `uri`
- Source paragraph 0520, span 2: `name`
- Source paragraph 0520, span 3: `title`
- Source paragraph 0520, span 4: `description`
- Source paragraph 0520, span 5: `mimeType`
- Source paragraph 0520, span 6: `size`
- Source paragraph 0520, span 7: `icons`
- Source paragraph 0520, span 8: `annotations`
- Source paragraph 0520, span 9: `audience`
- Source paragraph 0520, span 10: `user`
- Source paragraph 0520, span 11: `assistant`
- Source paragraph 0520, span 12: `priority`
- Source paragraph 0520, span 13: `lastModified`
- Source paragraph 0521, span 1: `https://`
- Source paragraph 0521, span 2: `file://`
- Source paragraph 0521, span 3: `git://`
- Source paragraph 0521, span 4: `catalog://`
- Source paragraph 0521, span 5: `books://`
- Source paragraph 0521, span 6: `manuals://`
- Source paragraph 0522, span 1: `-32602`
- Source paragraph 0522, span 2: `data`
- Source paragraph 0522, span 3: `contents`
- Source paragraph 0522, span 4: `-32002`
- Source paragraph 0523, span 1: `resources.listChanged`
- Source paragraph 0523, span 2: `resources.subscribe`
- Source paragraph 0523, span 3: `subscriptions/listen`
- Source paragraph 0524, span 1: `manuals://{+path}`
- Source paragraph 0524, span 2: `../../etc/passwd`
- Source paragraph 0524, span 3: `..`
- Source paragraph 0524, span 4: `safe_join`
- Source paragraph 0524, span 5: `safe_join`
- Source paragraph 0527, span 1: `prompts/list`
- Source paragraph 0527, span 2: `name`
- Source paragraph 0527, span 3: `title`
- Source paragraph 0527, span 4: `description`
- Source paragraph 0527, span 5: `arguments`
- Source paragraph 0527, span 6: `required`
- Source paragraph 0527, span 7: `prompts/get`
- Source paragraph 0527, span 8: `description`
- Source paragraph 0527, span 9: `messages`
- Source paragraph 0527, span 10: `role`
- Source paragraph 0527, span 11: `user`
- Source paragraph 0527, span 12: `assistant`
- Source paragraph 0527, span 13: `content`
- Source paragraph 0528, span 1: `assistant`
- Source paragraph 0528, span 2: `book_club`
- Source paragraph 0529, span 1: `-32602`
- Source paragraph 0529, span 2: `-32603`
- Source paragraph 0529, span 3: `wire.py`
- Source paragraph 0529, span 4: `-32602`
- Source paragraph 0531, span 1: `completion/complete`
- Source paragraph 0531, span 2: `ref/prompt`
- Source paragraph 0531, span 3: `ref/resource`
- Source paragraph 0531, span 4: `argument`
- Source paragraph 0531, span 5: `context.arguments`
- Source paragraph 0531, span 6: `values`
- Source paragraph 0531, span 7: `total`
- Source paragraph 0531, span 8: `hasMore`
- Source paragraph 0531, span 9: `completions`
- Source paragraph 0531, span 10: `@mcp.completion()`
- Source paragraph 0531, span 11: `-32601`
- Source paragraph 0532, span 1: `tools/list`
- Source paragraph 0532, span 2: `prompts/list`
- Source paragraph 0532, span 3: `resources/list`
- Source paragraph 0532, span 4: `resources/templates/list`
- Source paragraph 0532, span 5: `nextCursor`
- Source paragraph 0532, span 6: `cursor`
- Source paragraph 0532, span 7: `nextCursor`
- Source paragraph 0532, span 8: `-32602`
- Source paragraph 0533, span 1: `server/discover`
- Source paragraph 0533, span 2: `tools/list`
- Source paragraph 0533, span 3: `prompts/list`
- Source paragraph 0533, span 4: `resources/list`
- Source paragraph 0533, span 5: `resources/templates/list`
- Source paragraph 0533, span 6: `resources/read`
- Source paragraph 0533, span 7: `ttlMs`
- Source paragraph 0533, span 8: `cacheScope`
- Source paragraph 0533, span 9: `public`
- Source paragraph 0533, span 10: `private`
- Source paragraph 0533, span 11: `Cache-Control`
- Source paragraph 0533, span 12: `ttlMs: 0`
- Source paragraph 0533, span 13: `cacheScope: private`
- Source paragraph 0533, span 14: `cache_hints`
- Source paragraph 0533, span 15: `public`
- Source paragraph 0533, span 16: `private`
- Source paragraph 0533, span 17: `public`
- Source paragraph 0533, span 18: `cacheScope`
- Source paragraph 0534, span 1: `subscriptions/listen`
- Source paragraph 0534, span 2: `toolsListChanged`
- Source paragraph 0534, span 3: `promptsListChanged`
- Source paragraph 0534, span 4: `resourcesListChanged`
- Source paragraph 0534, span 5: `resourceSubscriptions`
- Source paragraph 0534, span 6: `notifications/subscriptions/acknowledged`
- Source paragraph 0534, span 7: `notifications/tools/list_changed`
- Source paragraph 0534, span 8: `notifications/resources/updated`
- Source paragraph 0534, span 9: `subscriptions/listen`
- Source paragraph 0534, span 10: `resources/subscribe`
- Source paragraph 0536, span 1: `Client`
- Source paragraph 0536, span 2: `mcp`
- Source paragraph 0536, span 3: `mcp-lab`
- Source paragraph 0537, span 1: `manuals`
- Source paragraph 0537, span 2: `manuals/returns.md`
- Source paragraph 0539, span 1: `bookshop_server.py`
- Source paragraph 0541, span 1: `tour.py`
- Source paragraph 0541, span 2: `Client`
- Source paragraph 0543, span 1: `Tool 'get_book' failed: ...`
- Source paragraph 0545, span 1: `get_book`
- Source paragraph 0547, span 1: `search_books`
- Source paragraph 0547, span 2: `structured`
- Source paragraph 0547, span 3: `{"result": [...]}`
- Source paragraph 0547, span 4: `isError: true`
- Source paragraph 0547, span 5: `tour.py`
- Source paragraph 0547, span 6: `MCPError`
- Source paragraph 0547, span 7: `-32602`
- Source paragraph 0547, span 8: `resources/list`
- Source paragraph 0548, span 1: `Client`
- Source paragraph 0548, span 2: `wire.py`
- Source paragraph 0554, span 1: `-32602`
- Source paragraph 0554, span 2: `data`
- Source paragraph 0554, span 3: `-32601`
- Source paragraph 0554, span 4: `-32603`
- Source paragraph 0554, span 5: `-32602`
- Source paragraph 0555, span 1: `title`
- Source paragraph 0555, span 2: `-32602`
- Source paragraph 0557, span 1: `book_record`
- Source paragraph 0557, span 2: `sku`
- Source paragraph 0557, span 3: `id`
- Source paragraph 0557, span 4: `{sku}`
- Source paragraph 0557, span 5: `ValueError: Mismatch between URI parameters {'sku'} and function parameters {'id'}`
- Source paragraph 0558, span 1: `try_tool.py`
- Source paragraph 0560, span 1: `if __name__`
- Source paragraph 0560, span 2: `uv run python try_tool.py polite_failure sku=BK-999`
- Source paragraph 0560, span 3: `broken_lookup`
- Source paragraph 0562, span 1: `polite_failure`
- Source paragraph 0562, span 2: `isError: false`
- Source paragraph 0562, span 3: `Error: no book BK-999`
- Source paragraph 0562, span 4: `broken_lookup`
- Source paragraph 0562, span 5: `isError: true`
- Source paragraph 0562, span 6: `Error executing tool broken_lookup`
- Source paragraph 0563, span 1: `wire.py`
- Source paragraph 0563, span 2: `server.stdin.close()`
- Source paragraph 0565, span 1: `-32602 Unknown resource`
- Source paragraph 0565, span 2: `read_manual`
- Source paragraph 0565, span 3: `open(MANUALS / path)`
- Source paragraph 0565, span 4: `safe_join`
- Source paragraph 0566, span 1: `uv run python try_tool.py create_basket`
- Source paragraph 0566, span 2: `basket_id`
- Source paragraph 0566, span 3: `uv run python try_tool.py add_to_basket basket_id=PASTE_ID sku=BK-001`
- Source paragraph 0566, span 4: `isError: true`
- Source paragraph 0566, span 5: `Unknown basket ... Call create_basket to start a new one.`
- Source paragraph 0569, span 1: `ToolError`
- Source paragraph 0570, span 1: `return "Error: not found"`
- Source paragraph 0571, span 1: `books://BK-002`
- Source paragraph 0571, span 2: `resources/list`
- Source paragraph 0573, span 1: `ttlMs: 0`
- Source paragraph 0573, span 2: `cacheScope: private`
- Source paragraph 0573, span 3: `public`
- Source paragraph 0575, span 1: `nextCursor: ""`
- Source paragraph 0577, span 1: `search_books`
- Source paragraph 0577, span 2: `books://BK-001`
- Source paragraph 0577, span 3: `recommend`
- Source paragraph 0578, span 1: `ToolError`
- Source paragraph 0578, span 2: `isError: true`
- Source paragraph 0578, span 3: `content`
- Source paragraph 0579, span 1: `isError: false`
- Source paragraph 0580, span 1: `books://{sku}`
- Source paragraph 0580, span 2: `resources/templates/list`
- Source paragraph 0581, span 1: `-32602`
- Source paragraph 0581, span 2: `data`
- Source paragraph 0581, span 3: `contents`
- Source paragraph 0582, span 1: `public`
- Source paragraph 0584, span 1: `nextCursor`
