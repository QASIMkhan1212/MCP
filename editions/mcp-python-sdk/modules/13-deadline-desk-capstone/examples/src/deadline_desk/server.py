"""Deadline Desk: an MCP server that keeps a student's course deadlines in a SQLite file."""
import logging
import os
import re
import sqlite3
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import date, timedelta
from itertools import groupby
from typing import Annotated, Literal

from pydantic import Field

from mcp.server import MCPServer
from mcp.server.mcpserver import Context
from mcp.server.mcpserver.exceptions import ResourceNotFoundError, ToolError
from mcp.types import ToolAnnotations

logger = logging.getLogger(__name__)

Status = Literal["open", "done"]
READ_ONLY = ToolAnnotations(read_only_hint=True, open_world_hint=False)
ADDITIVE = ToolAnnotations(destructive_hint=False, open_world_hint=False)
UPDATE = ToolAnnotations(destructive_hint=False, idempotent_hint=True, open_world_hint=False)
DESTRUCTIVE = ToolAnnotations(destructive_hint=True, idempotent_hint=True, open_world_hint=False)

# One fixed query for every filter combination. User text only ever travels as a parameter.
FILTER = """
    (:course IS NULL OR course = :course COLLATE NOCASE)
    AND (:status IS NULL OR status = :status)
    AND (:before IS NULL OR due <= :before)
"""
COUNT_TASKS = "SELECT COUNT(*) FROM tasks WHERE" + FILTER
LIST_TASKS = "SELECT * FROM tasks WHERE" + FILTER + "ORDER BY due, id LIMIT :limit"
MAX_WEEK_LINES = 30


@dataclass
class AppContext:
    db: sqlite3.Connection


@asynccontextmanager
async def app_lifespan(server: MCPServer) -> AsyncIterator[AppContext]:
    """Open the database once when the server starts and close it when it stops."""
    path = os.environ.get("DESK_DB", ":memory:")
    db = sqlite3.connect(path, check_same_thread=False)
    db.row_factory = sqlite3.Row
    db.execute(
        "CREATE TABLE IF NOT EXISTS tasks ("
        "id INTEGER PRIMARY KEY, course TEXT NOT NULL, title TEXT NOT NULL, due TEXT NOT NULL, "
        "status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'done')))"
    )
    logger.info("desk ready at %s", path)
    try:
        yield AppContext(db=db)
    finally:
        db.close()
        logger.info("desk closed")


mcp = MCPServer("Deadline Desk", version="0.1.0", lifespan=app_lifespan)


def today() -> date:
    """Today's date. Set DESK_TODAY to pin it for tests and demos."""
    pinned = os.environ.get("DESK_TODAY")
    return date.fromisoformat(pinned) if pinned else date.today()


def clean(value: str, field: str, limit: int) -> str:
    """Accept one line of ordinary printable text, or explain what is wrong with it."""
    value = value.strip()
    if not value:
        raise ToolError(f"{field} cannot be empty.")
    if len(value) > limit:
        raise ToolError(f"{field} is {len(value)} characters long. The limit is {limit}. Shorten it.")
    if not value.isprintable():
        raise ToolError(f"{field} must be one line of ordinary text: no line breaks, tabs or hidden characters.")
    return value


def parse_date(text: str) -> str:
    try:
        return date.fromisoformat(text.strip()).isoformat()
    except ValueError:
        raise ToolError(f"'{text}' is not a date. Write it as YYYY-MM-DD, for example 2026-12-14.") from None


def parse_id(task_id: str) -> int:
    match = re.fullmatch(r"[Tt]?(\d{1,9})", task_id.strip())
    if match is None:
        raise ToolError(f"'{task_id}' is not a task id. Task ids look like T7. Use tasks_find to search.")
    return int(match.group(1))


def missing(number: int) -> ToolError:
    return ToolError(f"No task T{number}. Use tasks_find to search.")


def line(row: sqlite3.Row) -> str:
    return f"T{row['id']} | {row['course']} | {row['title']} | due {row['due']} | {row['status']}"


@mcp.tool(annotations=READ_ONLY)
def tasks_find(
    ctx: Context[AppContext],
    course: Annotated[str | None, Field(description="Course code such as CS101. Not case sensitive.")] = None,
    status: Annotated[Status | None, Field(description="Only tasks with this status.")] = None,
    due_before: Annotated[str | None, Field(description="Only tasks due on or before this date, written YYYY-MM-DD.")] = None,
    limit: Annotated[int, Field(ge=1, le=25, description="Most tasks to return. The soonest due come first.")] = 10,
) -> str:
    """Find tasks by course, status and due date, soonest due first. Use this for any question about what is due."""
    db = ctx.request_context.lifespan_context.db
    wanted = {
        "course": (course or "").strip() or None,
        "status": status,
        "before": parse_date(due_before) if due_before else None,
    }
    total = db.execute(COUNT_TASKS, wanted).fetchone()[0]
    rows = db.execute(LIST_TASKS, {**wanted, "limit": limit}).fetchall()
    summary = f"Showing {len(rows)} of {total} matching tasks, soonest due first."
    if total > len(rows):
        summary += " Narrow the search with course, status or due_before, or raise limit (maximum 25)."
    return f"{summary}\n" + ("\n".join(line(r) for r in rows) or "No tasks match.")


@mcp.tool(annotations=ADDITIVE)
def task_add(
    course: Annotated[str, Field(description="Course code, for example CS101. Up to 20 characters.")],
    title: Annotated[str, Field(description="What has to be done, on one line. Up to 120 characters.")],
    due: Annotated[str, Field(description="Due date, written YYYY-MM-DD.")],
    ctx: Context[AppContext],
) -> str:
    """Add a task to a course and return it with its id."""
    values = (clean(course, "course", 20).upper(), clean(title, "title", 120), parse_date(due))
    db = ctx.request_context.lifespan_context.db
    cursor = db.execute("INSERT INTO tasks (course, title, due) VALUES (?, ?, ?)", values)
    db.commit()
    row = db.execute("SELECT * FROM tasks WHERE id = ?", (cursor.lastrowid,)).fetchone()
    logger.info("added task %s", row["id"])
    return f"Added {line(row)}"


@mcp.tool(annotations=UPDATE)
def task_set_status(
    task_id: Annotated[str, Field(description="A task id such as T7. Use tasks_find if you do not know it.")],
    status: Annotated[Status, Field(description="The new status.")],
    ctx: Context[AppContext],
) -> str:
    """Mark a task open or done and return the updated task."""
    number = parse_id(task_id)
    db = ctx.request_context.lifespan_context.db
    if db.execute("UPDATE tasks SET status = ? WHERE id = ?", (status, number)).rowcount == 0:
        raise missing(number)
    db.commit()
    return f"Updated {line(db.execute('SELECT * FROM tasks WHERE id = ?', (number,)).fetchone())}"


@mcp.tool(annotations=DESTRUCTIVE)
def task_delete(
    task_id: Annotated[str, Field(description="A task id such as T7.")],
    ctx: Context[AppContext],
    confirm: Annotated[bool, Field(description="Must be true. Without it nothing is deleted.")] = False,
) -> str:
    """Delete a task for good. Ask the user before calling this with confirm=true."""
    number = parse_id(task_id)
    db = ctx.request_context.lifespan_context.db
    row = db.execute("SELECT * FROM tasks WHERE id = ?", (number,)).fetchone()
    if row is None:
        raise missing(number)
    if not confirm:
        raise ToolError(f"This would delete {line(row)}. Nothing was deleted. Ask the user, then call task_delete again with confirm=true.")
    db.execute("DELETE FROM tasks WHERE id = ?", (number,))
    db.commit()
    return f"Deleted {line(row)}"


@mcp.tool(annotations=READ_ONLY)
def week_ahead(
    ctx: Context[AppContext],
    days: Annotated[int, Field(ge=1, le=31, description="How many days to look ahead, counting today.")] = 7,
) -> str:
    """List open tasks that are overdue or due in the next few days, grouped by day. Use this for planning."""
    db = ctx.request_context.lifespan_context.db
    start = today()
    end = start + timedelta(days=days - 1)
    rows = db.execute("SELECT * FROM tasks WHERE status = 'open' AND due <= ? ORDER BY due, id", (end.isoformat(),)).fetchall()
    if not rows:
        return f"Nothing is overdue or due between {start} and {end}."
    shown = rows[:MAX_WEEK_LINES]
    overdue = [r for r in shown if r["due"] < start.isoformat()]
    coming = [r for r in shown if r["due"] >= start.isoformat()]
    out = [f"Open tasks overdue or due from {start} to {end}:"]
    if overdue:
        out.append("Overdue:")
        out.extend(f"  {line(r)}" for r in overdue)
    for day, group in groupby(coming, key=lambda r: r["due"]):
        out.append(f"{day} ({date.fromisoformat(day).strftime('%a')})")
        out.extend(f"  {line(r)}" for r in group)
    if len(rows) > len(shown):
        out.append(f"... and {len(rows) - len(shown)} more. Use tasks_find with due_before to page through them.")
    return "\n".join(out)


@mcp.resource("desk://course/{code}", mime_type="text/plain")
def course_tasks(code: str, ctx: Context[AppContext]) -> str:
    """Every task of one course, soonest due first."""
    db = ctx.request_context.lifespan_context.db
    rows = db.execute("SELECT * FROM tasks WHERE course = ? COLLATE NOCASE ORDER BY due, id LIMIT 200", (code.strip(),)).fetchall()
    if not rows:
        raise ResourceNotFoundError(f"No tasks for course '{code}'.")
    return "\n".join(line(r) for r in rows)


@mcp.prompt(title="Plan my week")
def plan_my_week() -> str:
    """Ask for a day-by-day plan based on what is overdue or due soon."""
    return "Use the Deadline Desk tools: call week_ahead, then propose a day-by-day plan for the next seven days. Ask me before you change or delete any task."


def main() -> None:
    """The command that clients run: it speaks MCP over stdin and stdout."""
    mcp.run()


if __name__ == "__main__":
    main()
