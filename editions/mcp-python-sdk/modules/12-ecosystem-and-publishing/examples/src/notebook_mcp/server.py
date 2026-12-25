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


def main() -> None:
    """The command that clients run: it speaks MCP over stdin and stdout."""
    mcp.run()


if __name__ == "__main__":
    main()
