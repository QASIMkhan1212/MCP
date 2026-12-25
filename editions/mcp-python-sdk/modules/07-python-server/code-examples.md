# Module 7: Build a real Python server

Code excerpts extracted from `MCP_Course.docx`. Source paragraph numbers refer to the document XML order.
Block excerpts preserve their line breaks; inline code is listed separately. Fragments and sample output are not guaranteed to run on their own.

## Block excerpts

### Excerpt 01 (source paragraph 1068)

```bash
uv init notebook
cd notebook
uv add "mcp==2.3.0"
uv add --dev pytest
```

### Excerpt 02 (source paragraph 1071)

```python
import logging
import os
import sqlite3
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Annotated

from pydantic import BaseModel, Field

from mcp.server import MCPServer
from mcp.server.mcpserver import Context
from mcp.server.mcpserver.exceptions import ResourceNotFoundError, ToolError
from mcp.types import ToolAnnotations

logger = logging.getLogger(__name__)


@dataclass
class AppContext:
    db: sqlite3.Connection


@asynccontextmanager
async def app_lifespan(server: MCPServer) -> AsyncIterator[AppContext]:
    """Open the database once when the server starts and close it when it stops."""
    path = os.environ.get("NOTEBOOK_DB", ":memory:")
    db = sqlite3.connect(path, check_same_thread=False)
    db.row_factory = sqlite3.Row
    db.execute("CREATE TABLE IF NOT EXISTS notes (id INTEGER PRIMARY KEY, text TEXT NOT NULL, tags TEXT NOT NULL DEFAULT '')")
    logger.info("database ready at %s", path)
    try:
        yield AppContext(db=db)
    finally:
        db.close()
        logger.info("database closed")


mcp = MCPServer("Notebook", version="0.1.0", lifespan=app_lifespan)

READ_ONLY = ToolAnnotations(read_only_hint=True, open_world_hint=False)
ADDITIVE = ToolAnnotations(destructive_hint=False, open_world_hint=False)
DESTRUCTIVE = ToolAnnotations(destructive_hint=True, idempotent_hint=True, open_world_hint=False)


class Note(BaseModel):
    id: int
    text: str
    tags: list[str]


def to_note(row: sqlite3.Row) -> Note:
    return Note(id=row["id"], text=row["text"], tags=[t for t in row["tags"].split(",") if t])


@mcp.tool(annotations=ADDITIVE)
def add_note(
    text: Annotated[str, Field(min_length=1, max_length=500, description="The note itself.")],
    ctx: Context[AppContext],
    tags: Annotated[list[str] | None, Field(description="Optional short labels, for example ['work'].")] = None,
) -> Note:
    """Save a new note and return it with its id."""
    db = ctx.request_context.lifespan_context.db
    cursor = db.execute("INSERT INTO notes (text, tags) VALUES (?, ?)", (text, ",".join(tags or [])))
    db.commit()
    logger.info("added note %s", cursor.lastrowid)
    row = db.execute("SELECT * FROM notes WHERE id = ?", (cursor.lastrowid,)).fetchone()
    return to_note(row)


@mcp.tool(annotations=READ_ONLY)
def search_notes(query: str, ctx: Context[AppContext], limit: Annotated[int, Field(ge=1, le=50)] = 10) -> list[Note]:
    """Find notes whose text or tags contain the query. Returns at most `limit` notes, newest first."""
    db = ctx.request_context.lifespan_context.db
    pattern = f"%{query}%"
    # Always pass values as parameters (the ? marks). Never build SQL by gluing strings together.
    rows = db.execute(
        "SELECT * FROM notes WHERE text LIKE ? OR tags LIKE ? ORDER BY id DESC LIMIT ?", (pattern, pattern, limit)
    ).fetchall()
    return [to_note(r) for r in rows]


@mcp.tool(annotations=DESTRUCTIVE)
def delete_note(note_id: int, ctx: Context[AppContext]) -> str:
    """Permanently delete one note by id."""
    db = ctx.request_context.lifespan_context.db
    cursor = db.execute("DELETE FROM notes WHERE id = ?", (note_id,))
    db.commit()
    if cursor.rowcount == 0:
        raise ToolError(f"No note with id {note_id}. Use search_notes to find the right id.")
    logger.info("deleted note %s", note_id)
    return f"Deleted note {note_id}."


@mcp.tool(annotations=READ_ONLY)
async def export_notes(ctx: Context[AppContext]) -> str:
    """Export every note as a Markdown list, reporting progress as it goes."""
    db = ctx.request_context.lifespan_context.db
    rows = db.execute("SELECT * FROM notes ORDER BY id").fetchall()
    lines = []
    for done, row in enumerate(rows, start=1):
        note = to_note(row)
        lines.append(f"- #{note.id} {note.text}" + (f" ({', '.join(note.tags)})" if note.tags else ""))
        await ctx.report_progress(done, total=len(rows), message=f"Exported note {note.id}")
    return "\n".join(lines) or "(no notes yet)"


@mcp.resource("notes://{note_id}", mime_type="application/json")
def read_note(note_id: int, ctx: Context[AppContext]) -> Note:
    """One note, by id."""
    db = ctx.request_context.lifespan_context.db
    row = db.execute("SELECT * FROM notes WHERE id = ?", (note_id,)).fetchone()
    if row is None:
        raise ResourceNotFoundError(f"No note with id {note_id}.")
    return to_note(row)


@mcp.prompt(title="Weekly review")
def weekly_review(tag: Annotated[str, Field(description="Only review notes with this tag.")]) -> str:
    """Ask for a short review of the notes with one tag."""
    return f"Use the Notebook tools to find my notes tagged '{tag}', then summarize them in five bullet points."


if __name__ == "__main__":
    mcp.run()
```

### Excerpt 03 (source paragraph 1074)

```python
import pytest

from mcp import Client

from server import mcp


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
async def client():
    async with Client(mcp, raise_exceptions=True) as c:
        yield c


@pytest.mark.anyio
async def test_a_saved_note_can_be_found(client: Client):
    added = await client.call_tool("add_note", {"text": "buy milk", "tags": ["home"]})
    assert added.structured_content["id"] == 1

    found = await client.call_tool("search_notes", {"query": "milk"})
    notes = found.structured_content["result"]
    assert [n["text"] for n in notes] == ["buy milk"]


@pytest.mark.anyio
async def test_search_treats_the_query_as_data_not_sql(client: Client):
    await client.call_tool("add_note", {"text": "one"})
    await client.call_tool("add_note", {"text": "two"})

    found = await client.call_tool("search_notes", {"query": "' OR 1=1 --"})

    assert found.structured_content["result"] == []


@pytest.mark.anyio
async def test_deleting_a_missing_note_is_a_readable_tool_error(client: Client):
    result = await client.call_tool("delete_note", {"note_id": 99})

    assert result.is_error
    assert "No note with id 99" in result.content[0].text


@pytest.mark.anyio
async def test_export_reports_progress_in_order(client: Client):
    for text in ("a", "b", "c"):
        await client.call_tool("add_note", {"text": text})
    seen: list[float] = []

    async def record(progress: float, total: float | None, message: str | None) -> None:
        seen.append(progress)

    await client.call_tool("export_notes", {}, progress_callback=record)

    assert seen == [1, 2, 3]


@pytest.mark.anyio
async def test_the_model_never_sees_the_context_parameter(client: Client):
    tools = {t.name: t for t in (await client.list_tools()).tools}

    assert set(tools["add_note"].input_schema["properties"]) == {"text", "tags"}
    assert tools["search_notes"].annotations.read_only_hint is True
    assert tools["delete_note"].annotations.destructive_hint is True


@pytest.mark.anyio
async def test_each_connection_starts_with_an_empty_database(client: Client):
    found = await client.call_tool("search_notes", {"query": ""})

    assert found.structured_content["result"] == []
```

### Excerpt 04 (source paragraph 1076)

```text
......                                                                   [100%]
6 passed in 1.08s
```

### Excerpt 05 (source paragraph 1079)

```python
import os
import tempfile

import anyio

os.environ["NOTEBOOK_DB"] = os.path.join(tempfile.mkdtemp(), "notes.db")

from mcp import Client  # noqa: E402

from server import mcp  # noqa: E402


async def main() -> None:
    async with Client(mcp) as client:
        added = await client.call_tool("add_note", {"text": "remember me"})
        print("first run: added note", added.structured_content["id"])
    async with Client(mcp) as client:
        found = await client.call_tool("search_notes", {"query": "remember"})
        print("second run: found", [n["text"] for n in found.structured_content["result"]])


anyio.run(main)
```

### Excerpt 06 (source paragraph 1081)

```text
database ready at /tmp/tmpgm6tjl75/notes.db
added note 1
first run: added note 1
database closed
database ready at /tmp/tmpgm6tjl75/notes.db
second run: found ['remember me']
database closed
```

### Excerpt 07 (source paragraph 1084)

```bash
claude mcp add --scope user --env NOTEBOOK_DB=/home/you/notebook.db --transport stdio notebook -- uv --directory /home/you/notebook run server.py
claude mcp list
```

### Excerpt 08 (source paragraph 1086)

```text
Checking MCP server health…
notebook: uv --directory /home/you/notebook run server.py - √ Connected
```

### Excerpt 09 (source paragraph 1088)

```text
Invalid environment variable format: notebook, environment variables should be added as: -e KEY1=value1 -e KEY2=value2
```

### Excerpt 10 (source paragraph 1092)

```text
    rows = db.execute(f"SELECT * FROM notes WHERE text LIKE '{pattern}' OR tags LIKE '{pattern}' ORDER BY id DESC LIMIT {limit}").fetchall()
```

### Excerpt 11 (source paragraph 1094)

```text
E       AssertionError: assert [{'id': 1, 't..., 'tags': []}] == []
FAILED test_server.py::test_search_treats_the_query_as_data_not_sql
1 failed, 5 passed
```

### Excerpt 12 (source paragraph 1097)

```text
sqlite3.ProgrammingError: SQLite objects created in a thread can only be used in that same thread.
```

## Inline code

- Source paragraph 1030, span 1: `Context`
- Source paragraph 1033, span 1: `Client`
- Source paragraph 1040, span 1: `lifespan=`
- Source paragraph 1041, span 1: `yield`
- Source paragraph 1041, span 2: `finally`
- Source paragraph 1043, span 1: `Context`
- Source paragraph 1046, span 1: `ToolError("message")`
- Source paragraph 1052, span 1: `Field(min_length=..., ge=..., le=...)`
- Source paragraph 1055, span 1: `logging`
- Source paragraph 1058, span 1: `pytest`
- Source paragraph 1058, span 2: `Client(mcp)`
- Source paragraph 1061, span 1: `Context`
- Source paragraph 1061, span 2: `ctx.request_context.lifespan_context`
- Source paragraph 1061, span 3: `Context[AppContext]`
- Source paragraph 1061, span 4: `Context`
- Source paragraph 1062, span 1: `logging`
- Source paragraph 1063, span 1: `def`
- Source paragraph 1063, span 2: `async def`
- Source paragraph 1069, span 1: `pyproject.toml`
- Source paragraph 1069, span 2: `main.py`
- Source paragraph 1070, span 1: `server.py`
- Source paragraph 1072, span 1: `finally`
- Source paragraph 1072, span 2: `NOTEBOOK_DB`
- Source paragraph 1072, span 3: `:memory:`
- Source paragraph 1072, span 4: `AppContext`
- Source paragraph 1072, span 5: `ctx: Context[AppContext]`
- Source paragraph 1072, span 6: `Field(...)`
- Source paragraph 1072, span 7: `text`
- Source paragraph 1072, span 8: `limit`
- Source paragraph 1072, span 9: `delete_note`
- Source paragraph 1072, span 10: `ToolError`
- Source paragraph 1072, span 11: `export_notes`
- Source paragraph 1072, span 12: `async`
- Source paragraph 1072, span 13: `add_note`
- Source paragraph 1072, span 14: `delete_note`
- Source paragraph 1072, span 15: `print`
- Source paragraph 1073, span 1: `test_server.py`
- Source paragraph 1075, span 1: `uv run pytest -q`
- Source paragraph 1077, span 1: `raise_exceptions=True`
- Source paragraph 1077, span 2: `delete_note`
- Source paragraph 1077, span 3: `is_error`
- Source paragraph 1078, span 1: `persist_check.py`
- Source paragraph 1078, span 2: `uv run python persist_check.py`
- Source paragraph 1082, span 1: `database ready`
- Source paragraph 1082, span 2: `added note`
- Source paragraph 1082, span 3: `database closed`
- Source paragraph 1082, span 4: `logger.info`
- Source paragraph 1083, span 1: `uv --directory`
- Source paragraph 1083, span 2: `--env`
- Source paragraph 1087, span 1: `--env`
- Source paragraph 1087, span 2: `--transport stdio`
- Source paragraph 1089, span 1: `mcp__notebook__add_note`
- Source paragraph 1089, span 2: `search_notes`
- Source paragraph 1090, span 1: `server.py`
- Source paragraph 1091, span 1: `search_notes`
- Source paragraph 1091, span 2: `rows = db.execute(...)`
- Source paragraph 1093, span 1: `uv run pytest -q`
- Source paragraph 1095, span 1: `' OR 1=1 --`
- Source paragraph 1095, span 2: `?`
- Source paragraph 1096, span 1: `sqlite3.connect(path, check_same_thread=False)`
- Source paragraph 1096, span 2: `sqlite3.connect(path)`
- Source paragraph 1098, span 1: `def`
- Source paragraph 1099, span 1: `max_length=500`
- Source paragraph 1099, span 2: `add_note`
- Source paragraph 1099, span 3: `add_note`
- Source paragraph 1099, span 4: `"x" * 600`
- Source paragraph 1101, span 1: `yield`
- Source paragraph 1102, span 1: `ctx`
- Source paragraph 1103, span 1: `ToolError`
- Source paragraph 1104, span 1: `?`
- Source paragraph 1105, span 1: `logger.info`
- Source paragraph 1106, span 1: `check_same_thread=False`
- Source paragraph 1107, span 1: `raise_exceptions=True`
- Source paragraph 1108, span 1: `claude mcp add --env NOTEBOOK_DB=... notebook -- ...`
- Source paragraph 1110, span 1: `yield`
- Source paragraph 1110, span 2: `finally`
- Source paragraph 1111, span 1: `ctx.request_context.lifespan_context`
- Source paragraph 1111, span 2: `ctx.request_context.lifespan_context.db`
- Source paragraph 1112, span 1: `ToolError`
- Source paragraph 1113, span 1: `' OR 1=1 --`
- Source paragraph 1115, span 1: `def`
- Source paragraph 1115, span 2: `check_same_thread=False`
- Source paragraph 1116, span 1: `is_error`
- Source paragraph 1117, span 1: `--env`
- Source paragraph 1117, span 2: `KEY=value`
- Source paragraph 1117, span 3: `--transport stdio`
- Source paragraph 1117, span 4: `--env`
