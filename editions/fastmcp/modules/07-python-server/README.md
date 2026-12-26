# Module 7: Build a real Python server

*FastMCP 4.x edition · Module 7 of 13*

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

- `Context` is how you reach the lifespan's object: `ctx.lifespan_context`. FastMCP 4's `Context` is not generic, so the small `database()` helper casts the yielded object to the application's `AppContext` type.
- MCP's own logging feature, where a server sends log messages to the client, is deprecated in 2026-07-28 and not replaced. Use the standard `logging` module, and remember that the model never sees log lines. If the model should read something, return it.
- Tools that are plain `def` functions run in worker threads, and `async def` tools run on the event loop. Anything shared between requests has to survive that. The lab shows a real example.
- Values from the model are untrusted input, exactly like values from a web form. The lab's search tool passes them to SQL as parameters and never glues them into a query string.

### Lab 7: A notebook server with tests

You will build a server called Notebook that saves short notes in a SQLite database. It has four tools, a resource, a prompt and six tests. Everything below was run on FastMCP 4.2.11 (MCP SDK 2.3.0) with Python 3.13 and uv.

**Step 1: create the project.** Run these in a terminal, in a folder where you keep projects:

```bash
uv init notebook
cd notebook
uv add "fastmcp==4.2.11"
uv add --dev pytest
```

uv writes `pyproject.toml`, creates a virtual environment and installs the packages. Delete the `main.py` it generated. The exact version pin matters for a course like this one: the SDK's documentation on GitHub describes a newer unreleased state than the version on PyPI, as Module 3 showed.

**Step 2: write the server.** Save this as `server.py`:

**Python source:** [`examples/server.py`](examples/server.py)
Read it in this order. The lifespan opens one connection before the first request and closes it in a `finally`, so a crash or a Ctrl+C still closes it. The path comes from the `NOTEBOOK_DB` environment variable and defaults to `:memory:`, a throwaway database, which is what makes tests start clean. `AppContext` is the one object the lifespan hands to everything else. Each tool takes FastMCP's injected `Context`; `database()` casts its lifespan value once to the application's context type before returning the connection. The `Field(...)` constraints become part of each tool's schema, so the model is told that `text` is 1 to 500 characters and `limit` is 1 to 50. `delete_note` raises `ToolError` with a message that tells the model what to do next, which is the difference between a dead end and a retry. `export_notes` is `async` because it reports progress, and `add_note` marks itself additive while `delete_note` marks itself destructive, so a host can ask for confirmation in the right place. Notice what is missing: no `print`, no secrets, and no SQL built from strings.

**Step 3: write the tests.** Save this as `test_server.py`:

**Python source:** [`examples/test_server.py`](examples/test_server.py)
Run them with `uv run pytest -q`. Expected output:

```text
......                                                                   [100%]
6 passed in 1.08s
```

The time will differ. Each test gets a fresh in-memory connection, so the lifespan runs again and each starts with an empty database. `Client` has no `raise_exceptions` option. By default `call_tool` raises on a tool error; this test passes `raise_on_error=False` so it can assert on the returned `CallToolResult`. Errors outside the tool result still propagate as exceptions.

**Step 4: check that notes outlive the server.** Save this as `persist_check.py` and run `uv run python persist_check.py`. It points the server at a real file, saves a note, closes the connection, opens a new one and searches.

**Python source:** [`examples/persist_check.py`](examples/persist_check.py)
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

**Experiment 1: build the SQL from a string.** In `search_notes`, replace the parameterized query with the intentionally unsafe query in [`examples/unsafe_search.py`](examples/unsafe_search.py). Run `uv run pytest -q` to see the injection test fail.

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
1. What does `raise_on_error=False` change for one tool call, and what errors still propagate?
1. Why does `claude mcp add --env NOTEBOOK_DB=... notebook -- ...` fail, and how do you fix it?

Answers (cover them while you work):

1. Once, around the whole life of the server. Code before the `yield` is startup, such as opening a connection, and a `finally` after it is shutdown. It does not run per request.
1. FastMCP injects it because of its type, so it is a contract between you and FastMCP and not an argument the model supplies. The lifespan's object is `ctx.lifespan_context`; the `database()` helper casts it to `AppContext` and returns its connection.
1. A `ToolError` message is returned to the model, so it can understand the problem and retry. Any other exception is reported to the model only generically, and the details stay in your logs.
1. The model's text can contain SQL. With parameters the value is always treated as data, so `' OR 1=1 --` is just an unusual search string. Built into the query it becomes part of the SQL and returns every note.
1. To stderr. The person or system operating the server sees them, for example in the terminal or in the host's log files. The model never sees them, and they cannot corrupt the protocol stream on stdout.
1. Plain `def` tools run in worker threads, and a SQLite connection refuses to be used from a thread other than the one that created it unless `check_same_thread=False` is set.
1. It returns a tool failure as a `CallToolResult` with `is_error=True` instead of raising `ToolError`. Errors outside the tool result still propagate as exceptions.
1. `--env` takes several values, so it reads the server name as another `KEY=value`. Put another option such as `--transport stdio` between the `--env` values and the name.

Sources: [MCP SDK protocol reference: Testing](https://github.com/modelcontextprotocol/python-sdk/blob/main/docs/get-started/testing.md), [The Context](https://github.com/modelcontextprotocol/python-sdk/blob/main/docs/handlers/context.md), [Lifespan](https://github.com/modelcontextprotocol/python-sdk/blob/main/docs/handlers/lifespan.md), [Logging](https://github.com/modelcontextprotocol/python-sdk/blob/main/docs/handlers/logging.md), [Claude Code: Connect to tools via MCP](https://code.claude.com/docs/en/mcp), [MCP specification: deprecated features](https://modelcontextprotocol.io/specification/2026-07-28/deprecated). All code in this module was run on FastMCP 4.2.11 (MCP SDK 2.3.0).

---

**Runnable code and tests:** [`examples/`](examples/).

[Previous: Module 06 — Using MCP today: Claude Desktop, Claude Code and connectors](../06-using-mcp-in-practice/) · [Next: Module 08 — Build a client and an agent loop](../08-mcp-client-and-agent-loop/)
