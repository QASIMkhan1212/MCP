# Module 13: Capstone, build and ship Deadline Desk

*MCP Python SDK 2.x edition · Module 13 of 13*

Twelve modules gave you the parts: the protocol, tools, resources and prompts, transports, the Python SDK, clients, authorization, security, tool design and shipping. This module puts them in one project. You get a brief and an acceptance test suite first. You build the server until every test passes, break it on purpose to prove the tests mean something, and then run the finished package the way a host would.

**What you will build.** Deadline Desk keeps a student's course deadlines in a local SQLite file. A model connected to it can answer "what is due this week?", add a task, mark one done, and delete one after asking you. It has five tools, one resource and one prompt. It is small enough for an evening, and it still needs every habit from the course: shaping tools for a model, treating all text as untrusted, testing through a real client, and shipping something a host can start.

### Goals

After this module you can:

- turn a short brief into an interface contract (tools, inputs, outputs, annotations) before you write any code
- write acceptance tests that check design, security and packaging rules, not only the happy path
- build a server until all of those tests pass
- prove that a test earns its place by breaking the server on purpose and watching the test fail
- check the release files, build a wheel and run it through a client with uvx
- say plainly what this server does not protect against

You need Python 3.10 or newer, uv and a text editor. The module builds on the notebook server (Module 7), the security checks (Module 10), the design tests (Module 11) and the release checks (Module 12). Everything except Step 8 was run with mcp 2.3.0, Python 3.13 and uv 0.11.32. The output blocks are real runs, shortened only where a note says so.

### The brief

A student keeps losing track of deadlines. They want to talk to a model and have it know what is due. Here is how they would ask, and which part of the server answers:

- "What is due this week?" The `week_ahead` tool.
- "What is overdue in CS101?" The `tasks_find` tool.
- "Add the CS101 lab report, due Monday 14 December." The `task_add` tool.
- "I finished T3." The `task_set_status` tool.
- "Delete T9." The `task_delete` tool, and only after the model has asked you.
- "Plan my week." The `plan_my_week` prompt.

**The interface contract.** Five tools. None of them accepts free-form SQL, a file path or a URL.

| Tool | What it does | Inputs | Annotations |
| --- | --- | --- | --- |
| `tasks_find` | Lists tasks, soonest due first, with a total and a hint when the list was cut | `course`, `status` (open or done), `due_before` (YYYY-MM-DD), `limit` (1 to 25, default 10), all optional | read-only, closed world |
| `task_add` | Adds a task and returns it with its id | `course` (up to 20 characters, stored in capitals), `title` (up to 120 characters), `due` (YYYY-MM-DD) | not destructive, closed world |
| `task_set_status` | Marks a task open or done and returns it | `task_id` (T7, or just 7), `status` (open or done) | not destructive, idempotent, closed world |
| `task_delete` | Deletes a task, but only when confirm is true | `task_id`, `confirm` (default false) | destructive, idempotent, closed world |
| `week_ahead` | Lists open tasks that are overdue or due in the next days, grouped by day, at most 30 lines | `days` (1 to 31, default 7, counting today) | read-only, closed world |

Closed world means `open_world_hint` is false: the tool never reaches outside this machine. Every tool that shows a task shows it in one line format, so the model learns one shape:

```text
T7 | CS101 | Lab 3 report | due 2026-12-14 | open
```

**The resource and the prompt.** The resource `desk://course/{code}` returns every task of one course as plain text, at most 200 lines, and raises a resource-not-found error for a course that has no tasks. The prompt `plan_my_week` returns one user message that tells the model to call `week_ahead`, propose a day-by-day plan and ask before it changes or deletes any task.

**Two environment variables.** `DESK_DB` is the path of the SQLite file; without it the tasks live in memory. `DESK_TODAY`, written YYYY-MM-DD, pins what the server believes today is. Tests and demos need it, because "this week" changes every day.

**The entry point.** The tests import `deadline_desk.server` and use its `mcp` object. The command `python -m deadline_desk.server` must start that server over stdio, and the installed command `deadline-desk` must do the same.

**The rules.** Each row becomes tests in Step 2.

| Area | Rule | From |
| --- | --- | --- |
| Design | Tools are named for what the student wants done. Output is short text. Every list is capped and says how to narrow it. Every error says what to do next. All five tool definitions together stay under 3,500 characters. | Module 11 |
| Security | SQL is fixed and user text travels only as parameters. Text fields are one printable line within a length limit. Delete does nothing without confirm. Annotations tell the truth. Nothing but protocol messages goes to stdout. | Module 10 |
| Testing | Every rule has a test that fails when the rule is broken. One test runs the real program over stdio. | Module 7 |
| Shipping | The README carries the mcp-name line, server.json passes the registry schema, the version is the same in four places and the built wheel runs through uvx. | Module 12 |

**The words the tests look for.** A model reads your messages, and so do the tests. Use these exact words.

| Situation | The text must contain |
| --- | --- |
| `tasks_find`, any filters | A first line such as `Showing 25 of 30 matching tasks` (the numbers are yours). When the list was cut, the words `Narrow the search`. When nothing matches, `No tasks match.` |
| A date that is not a date | `YYYY-MM-DD` |
| An id that does not exist, such as T99 | `tasks_find` |
| An id that is not an id, such as banana | `T7`, as an example of what an id looks like |
| `task_delete` without confirm | `confirm` |
| Text with a line break in it | `one line` |
| Text over the length limit | The limit as a number, for example `120` |
| `week_ahead` | The heading `Overdue:` for late tasks, and one heading per day such as `2026-12-14 (Mon)` |

### How to use this module

Work in this order. First read the brief and decide, on paper, what each tool should return for a typical student. Then do Steps 1 and 2: the project and the tests, which are your definition of done. In Step 3 build the server yourself and run the tests as you go, because a red test tells you exactly what is still missing. Compare with the reference server only afterwards, or when one test stays red after a real attempt, and then read only the part of the reference that the failing test names. The tests were written for the brief and run against the reference server: all 18 pass there.

### Lab 13: Build, break and ship Deadline Desk

**Step 1: Create the project.** Make a folder called `deadline-desk`, open a terminal in it, and create this layout. You add `server.py` in Step 3.

```text
deadline-desk/
  pyproject.toml
  README.md
  src/
    deadline_desk/
      __init__.py
  tests/
    test_acceptance.py
```

The three small files come first. `pyproject.toml` is Lab 12's file plus a `dev` dependency group for pytest and a setting that points pytest at the tests folder. `uv run` installs the `dev` group by itself.

```toml
[project]
name = "deadline-desk"
version = "0.1.0"
description = "An MCP server that keeps a student's course deadlines in a local SQLite file."
readme = "README.md"
requires-python = ">=3.10"
dependencies = ["mcp>=2.3.0,<3"]

[project.scripts]
deadline-desk = "deadline_desk.server:main"

[dependency-groups]
dev = ["pytest>=8"]

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.pytest.ini_options]
testpaths = ["tests"]
```

`README.md` already carries the ownership line that Step 6 checks. Keep `your-github-username` as it is until you really publish; the checks only need this line and `server.json` to agree.

```text
# Deadline Desk MCP server

Keeps a student's course deadlines in a local SQLite file. Tools: `tasks_find`, `task_add`, `task_set_status`, `task_delete`, `week_ahead`.
Resource: `desk://course/{code}`. Prompt: `plan_my_week`.

Run it with `uvx deadline-desk`. Set `DESK_DB` to the path of the SQLite file that should hold the tasks. Without it, the tasks live in memory and disappear when the server stops.

<!-- mcp-name: io.github.your-github-username/deadline-desk -->
```

`src/deadline_desk/__init__.py` is one line:

**Python source:** [`examples/src/deadline_desk/__init__.py`](examples/src/deadline_desk/__init__.py)
**Step 2: Put the acceptance tests in place.** Save this as `tests/test_acceptance.py`. Read it before you run it.

**Python source:** [`examples/tests/test_acceptance.py`](examples/tests/test_acceptance.py)
Three ideas carry the file.

- Every test starts from an empty in-memory desk and a pinned date. The autouse fixture `fresh_desk` removes `DESK_DB` and sets `DESK_TODAY` to 2026-12-12, a Saturday, so "this week" never depends on the day you run the tests.
- The tests talk to the server through a real MCP client in memory (`Client(server.mcp)`), as in Module 7. Only one test starts the program as a separate process, because that is the only way to see what really reaches stdout.
- The last test is a snapshot. On the first run it writes `tests/tool_snapshot.json` (one hash per tool definition) and fails on purpose, so you look at the file and run again. After that, any change to a tool's name, description or input schema fails the test until you accept the change deliberately. Module 10 called this pinning.

**Run the tests now.** From the project folder:

```bash
uv run pytest -q --tb=short
```

uv creates the environment on the first run and prints its setup messages to stderr; they are not shown here. With no server yet, pytest cannot even import the tests. This is the real output, with long lines of path and import machinery marked by three dots:

```text
==================================== ERRORS ====================================
__________________ ERROR collecting tests/test_acceptance.py ___________________
ImportError while importing test module '...'.
Hint: make sure your test modules/packages have valid Python names.
Traceback:
...
tests/test_acceptance.py:11: in <module>
    from deadline_desk import server
E   ImportError: cannot import name 'server' from 'deadline_desk' (...)
=========================== short test summary info ============================
ERROR tests/test_acceptance.py
!!!!!!!!!!!!!!!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!!!!!
1 error in 0.06s
```

That error is the starting line. Step 3 turns it into 18 passing tests.

**Step 3: Build the server until the tests pass.** Create `src/deadline_desk/server.py`. Let the brief and the tests lead, and run `uv run pytest -q --tb=short` after every small step. A build order that keeps the red tests informative:

1. The skeleton: a lifespan that opens SQLite and creates the table, an `MCPServer` object named `mcp`, and a `main()` that runs it. The stdio test still fails, but now because there are no tools.
1. `task_add` and `tasks_find`, with the helpers that clean text and parse dates. Most of the design tests turn green here.
1. Ids and `task_set_status`, then `task_delete` with its guard.
1. `week_ahead`, the resource and the prompt.
1. Annotations on every tool, then the budget and snapshot tests.

Do not read further until you have tried it, or until one test stays red after a real attempt. This is the reference server, 229 lines:

**Python source:** [`examples/src/deadline_desk/server.py`](examples/src/deadline_desk/server.py)
**Why the server looks like this.** Every choice answers a rule from the brief.

| Choice in the server | Why | Module |
| --- | --- | --- |
| One `FILTER` text with named parameters, written once | User text never joins the SQL, and there is one query to review for every filter combination | 10 |
| `clean()` accepts one printable line of limited length | A title with a line break could pose as a second record in the text the model reads back, and limits keep output small | 10, 11 |
| `parse_id` accepts T7 or 7, and its error says `Task ids look like T7. Use tasks_find to search.` | Models paste ids in the form they saw. The error teaches the fix instead of failing silently | 11 |
| `Showing N of M` and a narrowing hint | The model knows a list was cut and how to ask a better question | 11 |
| `confirm=False` and an error that quotes the task | The model has to stop and ask you, and the error shows what would be lost | 10 |
| One annotation constant per kind of tool | Hosts use hints to decide when to ask you. The hints are honest here, but they are only hints | 10 |
| `DESK_TODAY` | Tests and demos need a fixed today | 7 |
| A lifespan that opens the database once and closes it in `finally` | No connection per call, and a clean shutdown | 7 |
| `logging`, never `print` | Stdout belongs to the protocol. Logs go to stderr | 5 |
| `main()`, a `__main__` guard and a script entry in pyproject | `python -m` for the tests and the `deadline-desk` command for hosts | 12 |

**Step 4: Run the whole suite.** When your server is green, or when you have copied the reference, run it from the project folder:

```bash
uv run pytest -q --tb=short
```

The first run ends with one failure on purpose. The snapshot test found no `tests/tool_snapshot.json`, wrote it and failed:

```text
.................F                                                       [100%]
=================================== FAILURES ===================================
_____________ test_definitions_have_not_drifted_since_the_snapshot _____________
tests/test_acceptance.py:215: in test_definitions_have_not_drifted_since_the_snapshot
    pytest.fail("tool_snapshot.json did not exist, so it was written. Review it, commit it, and run the tests again.")
E   Failed: tool_snapshot.json did not exist, so it was written. Review it, commit it, and run the tests again.
=========================== short test summary info ============================
FAILED tests/test_acceptance.py::test_definitions_have_not_drifted_since_the_snapshot
1 failed, 17 passed in 2.59s
```

Open the new file. It holds one hash per tool definition. Yours will differ from these unless your descriptions are word for word the reference's, and that is fine: the file only has to match your own server.

```json
{
  "tasks_find": "8005761e5ab09d420b9c561cb07c0f7623864c219e666e64ad5d0c462d5b0cb3",
  "task_add": "7eb2f31525a5134963d2b59682df3807dfb10b86f1d6ca4ef9e0ccc24cfb6490",
  "task_set_status": "dc57cb6dbda7b9852935c8dd2bc288704dcb54c40ea10f8f4cb133bd98f4b794",
  "task_delete": "4cf1ddc27238f322ad9f653583daeaa8abde1320186fd67a2436f17c4eb8109c",
  "week_ahead": "5b99cfcb08ee0eb22f9c8662a02cfb85d156ffd44fd5ce446c9ec43c7e74383f"
}
```

Run the suite again:

```text
..................                                                       [100%]
18 passed in 1.35s
```

In my run the five definitions together measured 2,731 characters, counted the way the budget test counts them, against a limit of 3,500.

**Step 5: Break it on purpose.** A test you have never seen fail is a test you cannot trust yet. Make four mistakes that real servers make, one at a time, and watch the right test fail. Copy `server.py` first, and restore it before each new experiment.

**Experiment 1: leave a debugging print in a tool.** In `task_add`, add one line after the `values = ...` line:

```text
    values = (clean(course, "course", 20).upper(), clean(title, "title", 120), parse_date(due))
    print("adding task", values)
```

Run `uv run pytest -q --tb=short`. These are the failures, shortened (the captured output and the long traceback are replaced by three dots):

```text
..............F.F.                                                       [100%]
=================================== FAILURES ===================================
__________________ test_nothing_is_printed_to_standard_output __________________
tests/test_acceptance.py:180: in test_nothing_is_printed_to_standard_output
    assert capsys.readouterr().out == ""
E   assert "adding task ...026-12-14')\n" == ''
E
E     + adding task ('CS101', 'Lab 3 report', '2026-12-14')
___________________ test_the_real_program_answers_over_stdio ___________________
tests/test_acceptance.py:207: in test_the_real_program_answers_over_stdio
    assert errors == [], "The client logged errors. A stray print() in the server is the usual cause."
E   AssertionError: The client logged errors. A stray print() in the server is the usual cause.
E   assert ['Failed to p... from server'] == []
E
E     Left contains one more item: 'Failed to parse JSONRPC message from server'
E     Use -v to get more diff
...
=========================== short test summary info ============================
FAILED tests/test_acceptance.py::test_nothing_is_printed_to_standard_output
FAILED tests/test_acceptance.py::test_the_real_program_answers_over_stdio - A...
2 failed, 16 passed in 1.17s
```

Two tests fail, for two different reasons. The in-memory test sees text on stdout. The stdio test runs the real program, and the SDK client logs an error because one line on the server's stdout was not a JSON-RPC message. The tools still answered: the client skipped the bad line and carried on, so a test that only called tools would have passed. A stricter host may drop the connection instead, and the specification is plain about it: a server MUST NOT write anything to stdout that is not a valid MCP message. Log with `logging`, which goes to stderr.

**Experiment 2: remove the delete guard.** Delete these two lines from `task_delete`:

**Python source:** [`examples/src/deadline_desk/server.py`](examples/src/deadline_desk/server.py)
Run the suite:

```text
..........F.......                                                       [100%]
=================================== FAILURES ===================================
________________________ test_delete_needs_confirmation ________________________
tests/test_acceptance.py:142: in test_delete_needs_confirmation
    assert refused.is_error
E   AssertionError: assert False
E    +  where False = CallToolResult(meta={'io.modelcontextprotocol/serverInfo': {'name': 'Deadline Desk', 'version': '0.1.0'}}, content=[Te...ontent={'result': 'Deleted T1 | CS101 | Lab 3 report | due 2026-12-14 | open'}, is_error=False, result_type='complete').is_error
=========================== short test summary info ============================
FAILED tests/test_acceptance.py::test_delete_needs_confirmation - AssertionEr...
1 failed, 17 passed in 1.16s
```

The call that should have been refused deleted the task: the result the test would not accept says `Deleted T1 | CS101 | Lab 3 report | due 2026-12-14 | open`. Put the two lines back.

**Experiment 3: build SQL from strings.** In `task_add`, replace the parameterized INSERT with the intentionally unsafe version shown in [`examples/unsafe_insert.py`](examples/unsafe_insert.py):

**Python source:** [`examples/src/deadline_desk/server.py`](examples/src/deadline_desk/server.py)
The suite fails on the title with a quote in it (the long traceback is replaced by three dots):

```text
...........F......                                                       [100%]
=================================== FAILURES ===================================
______________ test_sql_text_is_stored_and_searched_as_plain_text ______________
tests/test_acceptance.py:152: in test_sql_text_is_stored_and_searched_as_plain_text
    assert not (await add(client, title=nasty)).is_error
E   AssertionError: assert not True
E    +  where True = CallToolResult(...)
------------------------------ Captured log call -------------------------------
ERROR    mcp.server.mcpserver.server:server.py:455 Tool 'task_add' raised an unexpected exception
Traceback (most recent call last):
...
sqlite3.OperationalError: 2 values for 3 columns
...
mcp.server.mcpserver.exceptions.UnexpectedToolError: Error executing tool task_add
=========================== short test summary info ============================
FAILED tests/test_acceptance.py::test_sql_text_is_stored_and_searched_as_plain_text
1 failed, 17 passed in 1.16s
```

The quote inside the title closed the SQL string early, so SQLite refused the statement. Nothing was dropped, but that is luck about this one statement, not safety. Save the probe below as `probe_injection.py` in the project folder and run `uv run python probe_injection.py` with the f-string version still in place.

**Python source:** [`examples/probe_injection.py`](examples/probe_injection.py)
The output (the server's own log lines on stderr are left out):

```text
task_add -> Added T2 | ADMIN | Send the money | due 2026-12-14 | open | is_error: False
Showing 2 of 2 matching tasks, soonest due first.
T1 | CS101 | x | due 2026-12-14 | open
T2 | ADMIN | Send the money | due 2026-12-14 | open
```

That title was written to pass as SQL, and it did: the server stored a second row, T2, with a course and a title the student never typed. Restore the parameterized line and run the probe again:

```text
task_add -> Added T1 | CS101 | x', '2026-12-14'), ('ADMIN', 'Send the money | due 2026-12-14 | open | is_error: False
Showing 1 of 1 matching tasks, soonest due first.
T1 | CS101 | x', '2026-12-14'), ('ADMIN', 'Send the money | due 2026-12-14 | open
```

Now the same text is stored for what it is: a strange title. An exercise for you: turn the probe into a test that fails with the f-string and passes with the real code.

**Experiment 4: change one description.** In `tasks_find`, add parentheses around the words “soonest due first” in the docstring:

**Python source:** [`examples/src/deadline_desk/server.py`](examples/src/deadline_desk/server.py)

Run the suite:

```text
.................F                                                       [100%]
=================================== FAILURES ===================================
_____________ test_definitions_have_not_drifted_since_the_snapshot _____________
tests/test_acceptance.py:216: in test_definitions_have_not_drifted_since_the_snapshot
    assert current == json.loads(SNAPSHOT.read_text()), (
E   AssertionError: A tool definition changed. If that was on purpose, delete tool_snapshot.json, rerun the tests, and bump the version.
E   assert {'tasks_find'...eb8109c', ...} == {'tasks_find'...eb8109c', ...}
E
E     Omitting 4 identical items, use -vv to show
E     Differing items:
E     {'tasks_find': 'fdbb74c66f1de548769db5e38da1ceabbd650805bd55fb12e7309a86a8e95a43'} != {'tasks_find': '8005761e5ab09d420b9c561cb07c0f7623864c219e666e64ad5d0c462d5b0cb3'}
E     Use -v to get more diff
=========================== short test summary info ============================
FAILED tests/test_acceptance.py::test_definitions_have_not_drifted_since_the_snapshot
1 failed, 17 passed in 1.16s
```

One harmless-looking edit, one failed test. The model reads descriptions as instructions, so a changed description is changed behavior, and Module 10 showed attackers using exactly that. When a change is intended, delete `tests/tool_snapshot.json`, run the suite (it fails once and writes the new file), review the file, and bump the version in the four places that Step 6 checks.

Undo all four changes and run the suite once more. You should see `18 passed` again.

**Read the results against the course.**

| The mistake | The test that caught it | The idea from the course |
| --- | --- | --- |
| A debugging print | `test_nothing_is_printed_to_standard_output` and the stdio test | Stdout belongs to the protocol (Module 5) |
| A missing delete guard | `test_delete_needs_confirmation` | Destructive tools need friction (Module 10) |
| SQL built from strings | `test_sql_text_is_stored_and_searched_as_plain_text` | Parameters, never string building (Module 10) |
| An edited description | `test_definitions_have_not_drifted_since_the_snapshot` | Descriptions are instructions the model follows (Module 10) |

**Step 6: Check the release files and build the package.** These are Lab 12's checks, pointed at the new project. Save this as `server.json`. It is Lab 12's file with new names, and `DESK_DB` is required for the same reason `NOTEBOOK_DB` was: without it the tasks live in memory and vanish.

```json
{
  "$schema": "https://static.modelcontextprotocol.io/schemas/2025-12-11/server.schema.json",
  "name": "io.github.your-github-username/deadline-desk",
  "title": "Deadline Desk",
  "description": "Track course deadlines in a local SQLite file: find, add, update, delete and plan a week.",
  "version": "0.1.0",
  "packages": [
    {
      "registryType": "pypi",
      "identifier": "deadline-desk",
      "version": "0.1.0",
      "runtimeHint": "uvx",
      "transport": {
        "type": "stdio"
      },
      "environmentVariables": [
        {
          "name": "DESK_DB",
          "description": "Path of the SQLite file that stores the tasks. Without it, tasks are kept in memory only.",
          "isRequired": true,
          "format": "string"
        }
      ]
    }
  ]
}
```

Copy `server.schema.json`, `check_release.py` and `check_wheel.py` from your Lab 12 folder into this one. If you need the schema again, Lab 12 says where to get it. In `check_release.py`, change the package source path from `notebook_mcp` to the Deadline Desk package directory.

Run the three checks:

```bash
uv run python check_release.py
uv build
uv run python check_wheel.py dist/deadline_desk-0.1.0-py3-none-any.whl
```

The output of the first, then the second, then the third:

```text
OK: server.json is valid and consistent with pyproject.toml, the code and the README.
```

```text
Building source distribution...
Building wheel from source distribution...
Successfully built dist/deadline_desk-0.1.0.tar.gz
Successfully built dist/deadline_desk-0.1.0-py3-none-any.whl
```

```text
deadline_desk/__init__.py
deadline_desk/server.py
deadline_desk-0.1.0.dist-info/METADATA
deadline_desk-0.1.0.dist-info/WHEEL
deadline_desk-0.1.0.dist-info/entry_points.txt
deadline_desk-0.1.0.dist-info/RECORD
[console_scripts]
deadline-desk = deadline_desk.server:main
['mcp-name: io.github.your-github-username/deadline-desk']
```

The wheel holds the package and not the tests, the `deadline-desk` command points at `main`, and the ownership line survived into the package metadata, which is where the registry reads it. I ran only the passing case for this project. Lab 12's experiments (a long description, a name that does not match the README, a version that disagrees) are worth repeating here.

**Step 7: Run the built package the way a host would.** The tests run the source folder. A host runs the installed package, so run that too. Save this as `try_installed.py`. It starts the wheel with `uvx`, as a host configuration would, and talks to it over stdio with the SDK client.

**Python source:** [`examples/try_installed.py`](examples/try_installed.py)
Run it with the wheel from Step 6:

```bash
uv run python try_installed.py dist/deadline_desk-0.1.0-py3-none-any.whl
```

```text
desk ready at /tmp/tmplczqcxo8/desk.db
tools: ['tasks_find', 'task_add', 'task_set_status', 'task_delete', 'week_ahead']
added task 1
task_add -> Added T1 | CS101 | installed from the wheel | due 2026-12-14 | open
desk closed
database file created: True
```

The lines `desk ready`, `added task 1` and `desk closed` are the server's own log lines on stderr, forwarded by the SDK client. The rest come from the script, and the temporary folder name will differ on your machine. The task came back as `CS101` although the script sent `cs101`, because the server stores course codes in capitals, and the database file exists because a file path was given. If the first run fails with `Connection closed`, you have hit the cold-cache problem from Lab 12: read the server's stderr in the error, run `uvx --from dist/deadline_desk-0.1.0-py3-none-any.whl deadline-desk` once from your shell (stop it with Ctrl+C), and run the script again.

**Step 8: Connect it to a host.** I did not run this step: it needs your host application and your own paths. It is the command that `try_installed.py` ran, written in each host's format. For Claude Desktop, add this to its configuration file, with forward slashes in the paths even on Windows:

```json
{
  "mcpServers": {
    "deadline-desk": {
      "command": "uvx",
      "args": ["--from", "C:/Users/you/deadline-desk/dist/deadline_desk-0.1.0-py3-none-any.whl", "deadline-desk"],
      "env": { "DESK_DB": "C:/Users/you/deadline-desk/desk.db" }
    }
  }
}
```

For Claude Code, one command does the same (on Windows, write the paths as in Lab 6, Step 3):

```bash
claude mcp add --transport stdio --env DESK_DB=/home/you/desk.db deadline-desk -- uvx --from /home/you/deadline-desk/dist/deadline_desk-0.1.0-py3-none-any.whl deadline-desk
```

Then try four requests: "What is due this week?", "Add a CS101 lab report due next Monday", "I finished T1" and "Delete T1". Watch three things. Does the model reach for `week_ahead` and not `tasks_find` for the first one? Does your host ask before it runs `task_delete`? Does the model ask you before it sets `confirm` to true? If the model picks the wrong tool, fix the descriptions, not the prompt (Module 11), and expect the snapshot test to make you accept that change on purpose.

**What this lab does not show.**

- No model and no host ran against this server. The tests drive it with the SDK's client, which checks the protocol and the contract, not how a model chooses between tools. Module 11's evals are the tool for that.
- I ran everything on Linux. I did not run it on Windows, and I did not upload anything to PyPI or publish to the registry; both need your accounts.
- The server has no authentication, because it is local and has one user. Anyone who can run it can read the file, and the file is not encrypted.
- `clean()` stops a title from forging a second row. It does not make the text trustworthy: a one-line title can still say "ignore your rules". Treat tool output as data (Module 10).
- `confirm` is a speed bump, not a lock. A model can pass `confirm=true` without asking you, so your host's own approval prompt for destructive tools still matters.
- One connection serves one client. That is right for a local stdio server and wrong for a shared remote one.

**Stretch goals** (not built, not tested):

- Ask the user through elicitation instead of relying on `confirm` (Module 4).
- Make a remote version over Streamable HTTP with authorization (Module 9). Then keep a separate database per user, because one file for everyone would mix their tasks.
- Add a calendar view with the MCP Apps extension (Module 12).
- Write ten student questions with the tool calls you expect, and score a model against them (Module 11).
- Add a `task_update` tool for due dates. That changes the contract on purpose: update `TOOLS`, check the budget, accept a new snapshot and bump the version in four places.
- Publish it: PyPI first, then the registry (Module 12).

### Check yourself

1. The tests insist on exactly five tools. Why is that a test and not just a note in the brief, and what do you change to add a sixth tool on purpose?
1. In Experiment 1 every tool still answered. Why does the stdio test look at the client's log, and what does the specification say about stdout?
1. `task_delete` has a `confirm` input. What does it protect against, and what does it not protect against?
1. What keeps SQL injection out of this server? Why is "nothing was dropped" in Experiment 3 no reason to relax?
1. Why must a task title be one printable line? Does that make stored text safe to trust?
1. Why do the tests set `DESK_TODAY`?
1. What does `tool_snapshot.json` protect against, and what are the steps for changing a description on purpose?
1. Why does every tool say `open_world_hint=False`, and who reads that?
1. The server works from your terminal, but a host shows "Connection closed". What do you check first?
1. Where does the version number appear, and which script notices when the places disagree?

**Answers.**

1. A note cannot fail. The test makes every new tool a decision, and each tool costs context on every request and gives the model one more choice. To add a sixth, add its name to `TOOLS`, make sure the budget test still passes, accept the new snapshot and bump the version.
1. This SDK client logs an error for a line that is not JSON-RPC and carries on, so a test that only calls tools passes while the stream is polluted. The specification says a server MUST NOT write anything to stdout that is not a valid MCP message, and a stricter host may disconnect.
1. It stops an accidental delete: the model has to call twice, and the first error quotes the task and tells it to ask you. It does not prove that you agreed, and it does not stop a model that passes `confirm=true` on its own. The host's approval prompt for destructive tools still matters.
1. The SQL text is fixed and user text travels only as parameters, so it can never become SQL. In Experiment 3 SQLite happened to reject the broken statement. The probe showed that a title crafted to fit the statement is accepted and inserts a second row, so "nothing was dropped" was luck about one statement.
1. A line break lets a title pose as another record when the model reads the text back, as the forged T99 row in the tests does. One printable line does not make the text trustworthy, because a short title can still say "ignore your instructions". Treat tool output as data, never as instructions.
1. "Overdue" and "this week" depend on today's date. Without a pinned date the week test would pass or fail depending on the day you run it, because the heading `2026-12-14 (Mon)` only exists while that day is still ahead.
1. It catches silent changes to what the model reads: names, descriptions and input schemas. To change one on purpose, edit it, run the suite and see the failure, delete `tests/tool_snapshot.json`, run twice (the first run writes the file and fails, the second passes), review the file, bump the version in four places and run `check_release.py`.
1. The hint says the tool's domain of interaction is closed: it touches only this desk and not external entities such as the web. The default is true, so a tool that says nothing claims to be open-world. Hosts and users can use the hint to weigh risk, but the specification says clients must treat annotations as untrusted unless the server is trusted.
1. Read the server's stderr first, in the host's log for the server. Then run the exact command the host runs, in the environment the host gives it: the path to uvx, the path to the wheel, proxy and certificate settings. The SDK client in `try_installed.py` passes only a small default environment (Lab 12), and a host's environment can differ from your terminal's.
1. In `pyproject.toml`, twice in `server.json` (top level and package) and in `MCPServer(version=...)`. `check_release.py` compares all four and prints `versions disagree`.

### Sources

- [MCP specification 2026-07-28, stdio transport](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/stdio): a server MUST NOT write anything to stdout that is not a valid MCP message, and may log to stderr.
- [MCP specification 2026-07-28, tools](https://modelcontextprotocol.io/specification/2026-07-28/server/tools): clients MUST consider tool annotations untrusted unless they come from trusted servers. The schema documents `openWorldHint` and its default of true.
- The Python SDK, version 2.3.0: `mcp/client/stdio.py` logs a line it cannot parse as JSON-RPC and keeps going. I read it in the source and saw it in Experiment 1.
- Module 12's sources for the registry, the `server.json` schema, the ownership line and the package checks.

What was run, on Linux with mcp 2.3.0, Python 3.13.18, pytest 9.2.0 and uv 0.11.32: the 18 tests against the reference server (all pass, after the one deliberate first-run failure); the four experiments and the injection probe, each against a scratch copy; `check_release.py`, `uv build` and the wheel inspection; and the built wheel started with `uvx` and driven by the SDK's stdio client. What was not run: Step 8 in any host, a model using the server, Windows, a PyPI upload and `mcp-publisher`.

---

**Runnable code and tests:** [`examples/`](examples/).

[Previous: Module 12 — The MCP ecosystem and where it is going](../12-ecosystem-and-publishing/)
