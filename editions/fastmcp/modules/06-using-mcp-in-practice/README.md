# Module 6: Using MCP today: Claude Desktop, Claude Code and connectors

*FastMCP 4.x edition · Module 6 of 13*

So far the only client you have used is code you wrote. Most people meet MCP differently: they add a server to an application they already use. This module shows what that looks like in Claude Desktop, Claude Code and Claude's custom connectors, what each application does with the tools, prompts, resources and questions from Modules 3 and 4, and what to check before you trust a server. It ends with a lab that connects your Lab 3 bookshop to a real host.

Connecting is always the same act. You tell the host how to reach the server: a **command** to launch it (stdio) or a **URL** to call (Streamable HTTP). Everything else in this module is where each application wants that command or URL written down.

### Goals

By the end of this module you can:

- connect a local server to Claude Desktop and to Claude Code, and a remote one as a custom connector;
- explain what the three scopes in Claude Code mean and where each one is stored;
- say how a host shows tools, prompts, resources and elicitation to a user;
- explain why a server's annotations, descriptions and output size change how a host treats it;
- diagnose a server that does not show up, starting from the launch command;
- list the habits that keep a third-party server from becoming a problem.

### What a host does with each feature

The protocol says what a server may offer. What the person sees is up to the host. Claude Code documents its behaviour in detail, so it is a good example of how the four features from Module 3 and the question from Module 4 turn into a user experience:

| Server offers | What a Claude Code user sees |
| --- | --- |
| Tools | Claude can call them. A tool's full name is `mcp__<server>__<tool>`, and that name is what permission rules, hooks and allow-lists use. Each call goes through the normal permission prompt unless a rule allows it |
| Prompts | Commands. They are listed when you type `/` as `/servername:promptname (MCP)`, and typing `/mcp__servername__promptname` also runs one. Arguments follow, separated by spaces, and the result is injected into the conversation |
| Resources | `@` mentions. Typing `@` lists resources from every connected server next to files. You reference one as `@server:protocol://resource/path` and it is fetched and attached to your message |
| Questions (elicitation) | A dialog in the terminal. Form mode shows the fields, URL mode asks whether to open a link. Claude Code declares both modes on 2026-07-28 connections |
| `readOnlyHint` and `idempotentHint` annotations | A tool marked read-only can run in parallel with other read-only calls. A tool marked idempotent may be repeated once on a new connection if a call was pending when the connection closed |
| Very large results | A warning appears above 10,000 tokens. The default maximum is 25,000 tokens, adjustable with `MAX_MCP_OUTPUT_TOKENS`, and a longer successful text result is saved to a file instead of being placed in the conversation |

Two consequences for server authors follow directly. Annotations are not decoration: this is where the hints from Module 3 change behaviour, so mark read-only tools as read-only. And size matters: a tool that returns a whole database table will be cut off, so paginate and summarize. Claude Code also defers MCP tool definitions by default and loads them on demand with tool search, which means the name and the first words of a description are what decide whether Claude finds your tool. Claude Code also limits the length of descriptions and server instructions, so put the important words first.

Claude Desktop and claude.ai show the same ideas through menus. After a server is connected, the "Add files, connectors, and more" button in the message box lists its resources and prompts so you can attach them, and the connector's settings let you turn individual tools on or off.

### Three ways to connect

| Kind of server | Claude Desktop | Claude Code | claude.ai and the Claude apps |
| --- | --- | --- | --- |
| Local, started as a subprocess (stdio) | Edit `claude_desktop_config.json` | `claude mcp add <name> -- <command> [args]` | Not applicable |
| Remote, reached by URL (Streamable HTTP) | Settings, Connectors | `claude mcp add --transport http <name> <url>` | Settings, Connectors, Add custom connector |

Whether a particular plan includes a feature changes over time, so check the Connectors page in your own settings rather than relying on a table here.

**Claude Desktop, local servers.** Open Settings from the Claude menu, then Developer, then Edit Config. The file is `claude_desktop_config.json`, in `~/Library/Application Support/Claude/` on macOS, `%APPDATA%\Claude\` on Windows and `~/.config/Claude/` on Linux. Each entry names a server and gives the command and arguments to launch it:

```json
{
  "mcpServers": {
    "filesystem": {
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-filesystem@2.4.1", "/Users/username/Desktop"]
    }
  }
}
```

This is the example from the official guide: a ready-made server that lets Claude read and write files in the folders you list. Three details matter. Paths must be absolute. After saving, you must quit Claude Desktop completely and reopen it, because it reads the file only at startup. And the official guide tells you to pin an exact version, as above, and to grant only folders you are comfortable with Claude changing, since the server runs with your user permissions. When something fails, Claude Desktop writes `mcp.log` for connections and `mcp-server-NAME.log` with each server's stderr, under `~/Library/Logs/Claude` on macOS and `%APPDATA%\Claude\logs` on Windows.

**Claude Code.** There is no file to edit; you use the `claude mcp` commands. Everything after `--` is the launch command, and the options before it belong to Claude Code. Replace the uppercase placeholders with your values; do not type them literally.

```bash
claude mcp add OPTIONS NAME -- COMMAND ARGS
claude mcp add --env API_KEY=YOUR_KEY --transport stdio weather -- npx -y weather-mcp-server
claude mcp add --transport http notion https://mcp.notion.com/mcp
claude mcp list
claude mcp get NAME
claude mcp remove NAME
```

Inside a session, `/mcp` shows each server's status and handles OAuth sign-in for remote servers. A server can be stored at three scopes:

| Scope | Loads in | Shared with the team | Stored in |
| --- | --- | --- | --- |
| Local (the default) | The current project only | No | `~/.claude.json`, under the project's path |
| Project (`--scope project`) | The current project only | Yes, through version control | `.mcp.json` in the project root |
| User (`--scope user`) | All your projects | No | `~/.claude.json` |

If the same name exists in more than one place, the order is local, then project, then user, and the winning entry is used whole, without merging fields. Servers from a project's `.mcp.json` ask for your approval before they run, and a cloned repository cannot approve its own servers in a folder you have not trusted. That is deliberate: a shared config file is a way to make your machine start someone else's program.

**Custom connectors, remote servers.** In Claude on the desktop or the web, open Settings, choose Connectors, click Add, then Add custom connector. Enter the server's full `https://` URL, complete the sign-in the server asks for, and check the tool permissions on the connector's page. A remote server is reachable from any client, which is why it needs real authentication. Module 9 builds one.

### Habits that keep this safe

A connected server runs code and feeds text to your model, so treat a new one like a new program. Module 10 goes deep. The habits to start with are short:

- Connect only servers from sources you trust, and read what a project's `.mcp.json` would start before approving it. Claude Code's own docs warn that servers that fetch external content can expose you to prompt injection.
- Pin exact versions of the packages you launch, and update the pin when a security fix appears.
- Give a server the narrowest access that does the job: a few folders rather than your whole disk.
- Keep secrets in the `env` field or the host's secret store, not in the arguments of a command that appears in process lists and config files you may share.
- Prefer hosts and settings that make you approve tool calls that change things.

### Lab 6: Connect your bookshop to a real host

You will register the Lab 3 `bookshop_server.py` with Claude Code and check the connection from the command line, then see what changes when the path is wrong. The Claude Desktop entry is given for you to apply if you use that application. The command-line steps below were run on Claude Code 2.1.341 on Linux using a throwaway home folder, so nothing in a real configuration was touched. I could not drive an interactive Claude Code session in this environment, so the steps that happen inside one follow the Claude Code documentation and show no output.

**Step 1: find absolute paths.** A host starts your server from its own working directory, so relative paths fail. You need the full path to the Python that has `mcp` installed and the full path to the server file. In your Lab 3 project run:

```bash
uv run python -c "import sys; print(sys.executable)"
```

The printed path is your Python. The server is `bookshop_server.py` in your Lab 3 folder; use its full path too. The examples below use these paths, which you must replace:

```text
Python:  /home/you/lab3/.venv/bin/python
Server:  /home/you/lab3/bookshop_server.py
```

On Windows the Python is usually `C:\Users\you\lab3\.venv\Scripts\python.exe`.

**Step 2: run the launch command by hand.** Before touching any host, run what the host will run:

```text
/home/you/lab3/.venv/bin/python /home/you/lab3/bookshop_server.py
```

Nothing prints and it does not return. That silence is correct: a stdio server is waiting for a host to speak first. Press Ctrl+C to stop it. A traceback or an immediate exit is the real bug, and it is much easier to read here than through a host.

**Step 3: register it with Claude Code.** User scope makes the server available in every project:

```bash
claude mcp add --scope user bookshop -- /home/you/lab3/.venv/bin/python /home/you/lab3/bookshop_server.py
claude mcp list
```

Output from the throwaway run:

```text
Added stdio MCP server bookshop with command: /home/claude/labs/venv-py/bin/python /home/claude/labs/m3/bookshop_server.py to user config
Checking MCP server health…

bookshop: /home/claude/labs/venv-py/bin/python /home/claude/labs/m3/bookshop_server.py - √ Connected
```

`claude mcp list` actually starts the server and completes a connection, which is why it says Connected rather than just "configured". The mark may look different on your system.

**On Windows**, run the commands in PowerShell or Command Prompt and use your own Windows paths from Step 1. `claude mcp add` works the same in every shell, and a path that contains a space needs double quotes around it. In PowerShell, a line that starts with a quoted path needs `&` in front of it. The command of Step 3 becomes the first line below, and the commands of Lab 7 and Lab 13 become the other two:

```bash
claude mcp add --scope user bookshop -- C:\Users\you\lab3\.venv\Scripts\python.exe C:\Users\you\lab3\bookshop_server.py
claude mcp add --scope user --env NOTEBOOK_DB=C:\Users\you\notebook.db --transport stdio notebook -- uv --directory C:\Users\you\notebook run server.py
claude mcp add --transport stdio --env DESK_DB=C:\Users\you\desk.db deadline-desk -- uvx --from C:\Users\you\deadline-desk\dist\deadline_desk-0.1.0-py3-none-any.whl deadline-desk
```

The launch command of Step 2 is the Python path followed by the server path, written the same way. On Windows, `~/.claude.json` means `%USERPROFILE%\.claude.json`, as the Claude Code documentation says. I did not run these Windows forms. They follow that documentation and the paths that Python reports on Windows.

**Step 4: try project scope.** Run this inside any folder. It writes a file you could commit:

```bash
claude mcp add --scope project bookshop -- /home/you/lab3/.venv/bin/python /home/you/lab3/bookshop_server.py
```

The file it creates, `.mcp.json`:

```json
{
  "mcpServers": {
    "bookshop": {
      "type": "stdio",
      "command": "/home/you/lab3/.venv/bin/python",
      "args": [
        "/home/you/lab3/bookshop_server.py"
      ],
      "env": {}
    }
  }
}
```

Now run `claude mcp get bookshop`. Before you have approved the project's servers in an interactive session, the status line reads `Pending approval (run claude to approve)`, so a repository cannot make your machine run its servers silently. (A file with absolute paths on your own computer is not something to commit; the example is only to show the mechanism.)

**Step 5: use it inside Claude Code.** Start `claude`, then:

- Run `/mcp` to see `bookshop` and its tools.
- Type `/` to find the prompts. By the documented naming, the Lab 3 prompts are `/mcp__bookshop__recommend` and `/mcp__bookshop__book_club`, with arguments after the name, for example `/mcp__bookshop__recommend sci-fi 12`.
- Type `@` to find resources, and reference one as `@bookshop:catalog://stats`.
- Ask a question that needs a tool, such as "which sci-fi books cost under 12 dollars?", and watch the permission prompt for `mcp__bookshop__search_books`. The read-only annotation from Lab 3 is what lets Claude Code run it in parallel with other read-only calls.

**Step 6: Claude Desktop.** If you use it, add this entry to `claude_desktop_config.json`, merged into any `mcpServers` you already have, then quit and reopen the application:

```json
{
  "mcpServers": {
    "bookshop": {
      "command": "/home/you/lab3/.venv/bin/python",
      "args": ["/home/you/lab3/bookshop_server.py"]
    }
  }
}
```

On Windows, JSON needs doubled backslashes in paths:

```json
{
  "mcpServers": {
    "bookshop": {
      "command": "C:\\Users\\you\\lab3\\.venv\\Scripts\\python.exe",
      "args": ["C:\\Users\\you\\lab3\\bookshop_server.py"]
    }
  }
}
```

**Step 7: break it on purpose.** Register a second server whose file does not exist, then list again:

```bash
claude mcp add --scope user broken -- /home/you/lab3/.venv/bin/python nonexistent_server.py
claude mcp list
```

```text
bookshop: /home/claude/labs/venv-py/bin/python /home/claude/labs/m3/bookshop_server.py - √ Connected
broken: /home/claude/labs/venv-py/bin/python nonexistent_server.py - × Failed to connect — CONNECTION_CLOSED: Connection closed
```

The process started, found nothing to run and exited, so the client saw the connection close. That message is what a wrong path, a missing package or an import-time crash usually looks like from outside, and the cure is Step 2: run the command yourself and read the error. Clean up with `claude mcp remove broken` and, if you do not want it, `claude mcp remove bookshop`.

### Check yourself

1. What are the only two things a host needs in order to connect to a server?
1. In Claude Code, what is the difference between local, project and user scope, and which one lives in a file you can commit?
1. Why does Claude Code ask you to approve servers from a project's `.mcp.json`?
1. How does a user run an MCP prompt in Claude Code, and how do they attach a resource?
1. Which annotation lets Claude Code run a tool in parallel with others, and which one lets it repeat a call safely?
1. A server works when you run its file in a terminal but never appears in Claude Desktop. Name three likely causes.
1. A tool returns a 200,000-token result. What does Claude Code do, and how should the server author fix it?
1. Why is it a good habit to pin the version of a package that a config launches?

Answers (cover them while you work):

1. A command to launch it (stdio) or a URL to call (Streamable HTTP).
1. Local is the default: this project only, not shared, stored in your personal `~/.claude.json`. Project is stored in `.mcp.json` in the project root and shared through version control. User applies to all your projects and is stored in `~/.claude.json`. Only the project scope is a file you commit.
1. A shared config file makes your computer start programs someone else chose. The approval step keeps a repository from running its servers silently.
1. Type `/` and pick the prompt, listed as `/servername:promptname (MCP)`, or type `/mcp__servername__promptname` followed by space-separated arguments. For a resource, type `@` and choose it, or write `@server:protocol://path`.
1. `readOnlyHint` allows parallel runs with other read-only calls. `idempotentHint` lets a call that was pending when a connection closed be repeated once on a new connection.
1. A relative path (the host starts from a different folder), the host still running its old config because it was not fully quit, or output reaching stdout before serving began so the stream was corrupted. A missing `uv` or Python on the host's PATH is another.
1. It warns above 10,000 tokens and, past its limit, saves the result to a file and puts a pointer in the conversation. The author should paginate or summarize instead of returning everything.
1. An unpinned launch fetches whatever is newest each time, including a compromised release. A pin means you choose when to update, and you can update promptly when a security fix is published.

Sources: [Connect to local MCP servers, modelcontextprotocol.io](https://modelcontextprotocol.io/docs/2026-07-28/develop/connect-local-servers.md), [Connect to remote MCP servers](https://modelcontextprotocol.io/docs/2026-07-28/develop/connect-remote-servers.md), [Claude Code: Connect to tools via MCP](https://code.claude.com/docs/en/mcp), [MCP SDK protocol reference: Connect to a real host](https://github.com/modelcontextprotocol/python-sdk/blob/main/docs/get-started/real-host.md). Commands in Steps 3, 4 and 7 were run on Claude Code 2.1.341.

---

**Runnable code:** This module has no standalone Python project; its examples are included in this lesson.

[Previous: Module 05 — Transports: stdio and Streamable HTTP](../05-transports/) · [Next: Module 07 — Build a real Python server](../07-python-server/)
