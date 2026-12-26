# Module 7: Build a real Python server

*MCP Python SDK 2.x edition · Module 7 of 13*

The bookshop in Lab 3 kept its data in a Python dictionary, which is perfect for learning and wrong for anything real. A server that people rely on opens a database, logs what it does, refuses bad input, fails in ways the model can recover from, and has tests that run in a second. This module builds that kind of server from an empty folder, using only features you have already met plus a few that make them practical: the lifespan, the Context, logging and tests.

### Goals

By the end of this module you can:

- create a Python MCP project with uv and pin the SDK version;
- open and close shared resources with a lifespan, and reach them from a tool through the `Context`;
- tell the three ways a tool can fail apart, and choose which one you want;
- log from a stdio server without breaking the protocol stream;
- write fast automated tests for tools, annotations and progress using the in-memory `Client`;
- register the finished server with Claude Code, with its own environment variables.

### What a real server needs

| Need | The tool for it | Why |
| --- | --- | --- |
| Something opened once and closed cleanly, such as a database | `lifespan=` | It runs once around the whole life of the server, not per request. Code before the `yield` is startup, a `finally` after it is shutdown |
| Reaching that shared thing, plus progress and questions | A `Context` parameter | The SDK injects it because of its type. It never appears in the tool's schema, so the model cannot see or fill it |
| A failure the model can read and act on | Raise `ToolError("message")` | The model receives your message and can retry with a better argument |
| A failure nobody should see details of | Any other exception | The model gets a generic error and the details stay in your logs. Module 3's lab showed this |
| Input that is the wrong shape | `Field(min_length=..., ge=..., le=...)` constraints | The schema tells the model the limits, and the SDK rejects values outside them before your code runs |
| Knowing what the server is doing | Python's `logging` | Logs go to stderr, which belongs to you. Stdout belongs to the protocol |
| Proof that it works | `pytest` with `Client(mcp)` | The client talks to your server object in memory: no process, no port |

A few details are worth stating plainly because they are easy to get wrong:

- The `Context` is how you reach the lifespan's object: `ctx.request_context.lifespan_context`. Writing `Context[AppContext]` as the type tells your editor what that object is. A bare `Context` still works, but the editor then sees a plain dictionary.
- MCP's own logging feature, where a server sends log messages to the client, is deprecated in 2026-07-28 and not replaced. Use the standard `logging` module, and remember that the model never sees log lines. If the model should read something, return it.
- Tools that are plain `def` functions run in worker threads, and `async def` tools run on the event loop. Anything shared between requests has to survive that. The lab shows a real example.
- Values from the model are untrusted input, exactly like values from a web form. The lab's search tool passes them to SQL as parameters and never glues them into a query string.

### Lab 7: A notebook server with tests

You will build a server called Notebook that saves short notes in a SQLite database. It has four tools, a resource, a prompt and six tests. Everything below was run on mcp 2.3.0 with Python 3.13 and uv.

**Step 1: create the project.** Run these in a terminal, in a folder where you keep projects:

```bash
uv init notebook
cd notebook
uv add "mcp==2.3.0"
uv add --dev pytest
```

uv writes `pyproject.toml`, creates a virtual environment and installs the packages. Delete the `main.py` it generated. The exact version pin matters for a course like this one: the SDK's documentation on GitHub describes a newer unreleased state than the version on PyPI, as Module 3 showed.

**Step 2: write the server.** Save this as `server.py`:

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

Read it in this order. The lifespan opens one connection before the first request and closes it in a `finally`, so a crash or a Ctrl+C still closes it. The path comes from the `NOTEBOOK_DB` environment variable and defaults to `:memory:`, a throwaway database, which is what makes tests start clean. `AppContext` is the one object the lifespan hands to everything else. Each tool takes `ctx: Context[AppContext]` and reads the connection from it. The `Field(...)` constraints become part of each tool's schema, so the model is told that `text` is 1 to 500 characters and `limit` is 1 to 50. `delete_note` raises `ToolError` with a message that tells the model what to do next, which is the difference between a dead end and a retry. `export_notes` is `async` because it reports progress, and `add_note` marks itself additive while `delete_note` marks itself destructive, so a host can ask for confirmation in the right place. Notice what is missing: no `print`, no secrets, and no SQL built from strings.

**Step 3: write the tests.** Save this as `test_server.py`:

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

Run them with `uv run pytest -q`. Expected output:

```text
......                                                                   [100%]
6 passed in 1.08s
```

The time will differ. Each test gets a fresh in-memory connection, so the lifespan runs again and each starts with an empty database. `raise_exceptions=True` makes an unexpected crash outside a tool show up in the test as the real error instead of a sanitized message. A tool that raises, such as `delete_note` on a missing id, still comes back as a normal result with `is_error` set, which is exactly what the third test checks.

**Step 4: check that notes outlive the server.** Save this as `persist_check.py` and run `uv run python persist_check.py`. It points the server at a real file, saves a note, closes the connection, opens a new one and searches.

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

```text
database ready at /tmp/tmpgm6tjl75/notes.db
added note 1
first run: added note 1
database closed
database ready at /tmp/tmpgm6tjl75/notes.db
second run: found ['remember me']
database closed
```

The temporary folder name will differ. The lines `database ready`, `added note` and `database closed` are your `logger.info` calls. They reach your terminal on stderr, they are not part of any tool result, and the model never sees them. They also show the lifespan opening and closing around each connection.

**Step 5: connect it to Claude Code.** Use the same pattern as Lab 6. Two details are new. `uv --directory` runs your project's environment from any working directory, which is what a host needs, and `--env` passes the database path to the server. Run this from any folder, with your own absolute paths (on Windows, written as in Lab 6, Step 3):

```bash
claude mcp add --scope user --env NOTEBOOK_DB=/home/you/notebook.db --transport stdio notebook -- uv --directory /home/you/notebook run server.py
claude mcp list
```

```text
Checking MCP server health…
notebook: uv --directory /home/you/notebook run server.py - √ Connected
```

That output was produced with different paths, which are replaced by placeholders here. The option order is a trap: `--env` accepts several values, so if the next word is the server name, Claude Code reads the name as one more variable. Leave out `--transport stdio` and you get this error instead of a server:

```text
Invalid environment variable format: notebook, environment variables should be added as: -e KEY1=value1 -e KEY2=value2
```

In a Claude Code session, ask it to save a note and then to find it. You should see a permission prompt for `mcp__notebook__add_note`, and because `search_notes` is marked read-only it can run alongside other read-only calls. The database file at the path you chose keeps your notes between sessions.

**Step 6: break it on purpose.** Each experiment below changes `server.py`, runs the tests and ends with you undoing the change.

**Experiment 1: build the SQL from a string.** In `search_notes`, replace the whole `rows = db.execute(...)` statement with this single line:

```text
    rows = db.execute(f"SELECT * FROM notes WHERE text LIKE '{pattern}' OR tags LIKE '{pattern}' ORDER BY id DESC LIMIT {limit}").fetchall()
```

Run `uv run pytest -q`. The injection test fails, and the failure shows what an attacker gets:

```text
E       AssertionError: assert [{'id': 1, 't..., 'tags': []}] == []
FAILED test_server.py::test_search_treats_the_query_as_data_not_sql
1 failed, 5 passed
```

The query text `' OR 1=1 --` closed the string, added a condition that is always true and commented out the rest, so every note came back. A model can be talked into sending exactly that, by text it read on a web page, in an email or in a note. That is why parameters (`?`) are not optional, and why this test exists. Put the original statement back.

**Experiment 2: share the connection without permission.** In the lifespan, change `sqlite3.connect(path, check_same_thread=False)` to `sqlite3.connect(path)`. Run the tests. Five of six fail, with this error repeated:

```text
sqlite3.ProgrammingError: SQLite objects created in a thread can only be used in that same thread.
```

Plain `def` tools run in worker threads, so the thread that opened the connection is not the thread that uses it. The one test that passes is the one that never touches the database. The fix is the argument you removed, and the lesson is general: anything your lifespan creates has to be safe to use from the threads and tasks that serve requests. Restore the argument.

**Experiment 3: a note that is too long.** Ask a client to add a 600-character note, or reason it through from the schema: `max_length=500` is in `add_note`'s input schema, so a well-behaved model is told the limit up front, and the SDK rejects a longer value before your function runs. Try it yourself by adding a test that calls `add_note` with `"x" * 600` and printing the result, then decide what you would assert.

### Check yourself

1. When does a lifespan run, and what goes before and after its `yield`?
1. Why is `ctx` missing from a tool's input schema, and how does a tool reach the database through it?
1. What is the difference between raising `ToolError` and raising an ordinary exception from a tool?
1. Why does the lab pass `?` parameters to SQLite instead of building the query with an f-string?
1. Where do your `logger.info` lines go on a stdio server, and who can see them?
1. Why did five tests fail when `check_same_thread=False` was removed?
1. What does `raise_exceptions=True` change in a test, and what does it not change?
1. Why does `claude mcp add --env NOTEBOOK_DB=... notebook -- ...` fail, and how do you fix it?

Answers (cover them while you work):

1. Once, around the whole life of the server. Code before the `yield` is startup, such as opening a connection, and a `finally` after it is shutdown. It does not run per request.
1. The SDK injects it because of its type, so it is a contract between you and the SDK and not an argument the model supplies. The lifespan's object is `ctx.request_context.lifespan_context`, so the connection is `ctx.request_context.lifespan_context.db`.
1. A `ToolError` message is returned to the model, so it can understand the problem and retry. Any other exception is reported to the model only generically, and the details stay in your logs.
1. The model's text can contain SQL. With parameters the value is always treated as data, so `' OR 1=1 --` is just an unusual search string. Built into the query it becomes part of the SQL and returns every note.
1. To stderr. The person or system operating the server sees them, for example in the terminal or in the host's log files. The model never sees them, and they cannot corrupt the protocol stream on stdout.
1. Plain `def` tools run in worker threads, and a SQLite connection refuses to be used from a thread other than the one that created it unless `check_same_thread=False` is set.
1. It makes a failure outside a tool body show up in the test as the real exception instead of a sanitized message. It does not change a tool's own errors, which are always returned as a result with `is_error` set.
1. `--env` takes several values, so it reads the server name as another `KEY=value`. Put another option such as `--transport stdio` between the `--env` values and the name.

Sources: [Python SDK: Testing](https://github.com/modelcontextprotocol/python-sdk/blob/main/docs/get-started/testing.md), [The Context](https://github.com/modelcontextprotocol/python-sdk/blob/main/docs/handlers/context.md), [Lifespan](https://github.com/modelcontextprotocol/python-sdk/blob/main/docs/handlers/lifespan.md), [Logging](https://github.com/modelcontextprotocol/python-sdk/blob/main/docs/handlers/logging.md), [Claude Code: Connect to tools via MCP](https://code.claude.com/docs/en/mcp), [MCP specification: deprecated features](https://modelcontextprotocol.io/specification/2026-07-28/deprecated). All code in this module was run on mcp 2.3.0.

---

**Runnable code and tests:** [`examples/`](examples/).

[Previous: Module 06 — Using MCP today: Claude Desktop, Claude Code and connectors](../06-using-mcp-in-practice/) · [Next: Module 08 — Build a client and an agent loop](../08-mcp-client-and-agent-loop/)
