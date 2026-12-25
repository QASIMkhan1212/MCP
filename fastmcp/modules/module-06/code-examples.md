# Module 6: Using MCP today: Claude Desktop, Claude Code and connectors

Code excerpts FastMCP adaptation of `MCP_Course.docx`. Source paragraph numbers refer to the document XML order.
Block excerpts preserve their line breaks; inline code is listed separately. Fragments and sample output are not guaranteed to run on their own.

## Block excerpts

### Excerpt 01 (source paragraph 0939)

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

### Excerpt 02 (source paragraph 0942)

```bash
claude mcp add [options] <name> -- <command> [args...]
claude mcp add --env API_KEY=YOUR_KEY --transport stdio weather -- npx -y weather-mcp-server
claude mcp add --transport http notion https://mcp.notion.com/mcp
claude mcp list
claude mcp get <name>
claude mcp remove <name>
```

### Excerpt 03 (source paragraph 0972)

```bash
uv run python -c "import sys; print(sys.executable)"
```

### Excerpt 04 (source paragraph 0974)

```text
Python:  /home/you/lab3/.venv/bin/python
Server:  /home/you/lab3/bookshop_server.py
```

### Excerpt 05 (source paragraph 0977)

```text
/home/you/lab3/.venv/bin/python /home/you/lab3/bookshop_server.py
```

### Excerpt 06 (source paragraph 0980)

```bash
claude mcp add --scope user bookshop -- /home/you/lab3/.venv/bin/python /home/you/lab3/bookshop_server.py
claude mcp list
```

### Excerpt 07 (source paragraph 0982)

```text
Added stdio MCP server bookshop with command: /home/claude/labs/venv-py/bin/python /home/claude/labs/m3/bookshop_server.py to user config
Checking MCP server health…

bookshop: /home/claude/labs/venv-py/bin/python /home/claude/labs/m3/bookshop_server.py - √ Connected
```

### Excerpt 08 (source paragraph 0985)

```bash
claude mcp add --scope user bookshop -- C:\Users\you\lab3\.venv\Scripts\python.exe C:\Users\you\lab3\bookshop_server.py
claude mcp add --scope user --env NOTEBOOK_DB=C:\Users\you\notebook.db --transport stdio notebook -- uv --directory C:\Users\you\notebook run server.py
claude mcp add --transport stdio --env DESK_DB=C:\Users\you\desk.db deadline-desk -- uvx --from C:\Users\you\deadline-desk\dist\deadline_desk-0.1.0-py3-none-any.whl deadline-desk
```

### Excerpt 09 (source paragraph 0988)

```bash
claude mcp add --scope project bookshop -- /home/you/lab3/.venv/bin/python /home/you/lab3/bookshop_server.py
```

### Excerpt 10 (source paragraph 0990)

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

### Excerpt 11 (source paragraph 0998)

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

### Excerpt 12 (source paragraph 1000)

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

### Excerpt 13 (source paragraph 1002)

```bash
claude mcp add --scope user broken -- /home/you/lab3/.venv/bin/python nonexistent_server.py
claude mcp list
```

### Excerpt 14 (source paragraph 1004)

```text
bookshop: /home/claude/labs/venv-py/bin/python /home/claude/labs/m3/bookshop_server.py - √ Connected
broken: /home/claude/labs/venv-py/bin/python nonexistent_server.py - × Failed to connect — CONNECTION_CLOSED: Connection closed
```

## Inline code

- Source paragraph 0911, span 1: `mcp__<server>__<tool>`
- Source paragraph 0913, span 1: `/`
- Source paragraph 0913, span 2: `/servername:promptname (MCP)`
- Source paragraph 0913, span 3: `/mcp__servername__promptname`
- Source paragraph 0915, span 1: `@`
- Source paragraph 0915, span 2: `@`
- Source paragraph 0915, span 3: `@server:protocol://resource/path`
- Source paragraph 0918, span 1: `readOnlyHint`
- Source paragraph 0918, span 2: `idempotentHint`
- Source paragraph 0921, span 1: `MAX_MCP_OUTPUT_TOKENS`
- Source paragraph 0930, span 1: `claude_desktop_config.json`
- Source paragraph 0931, span 1: `claude mcp add <name> -- <command> [args]`
- Source paragraph 0935, span 1: `claude mcp add --transport http <name> <url>`
- Source paragraph 0938, span 1: `claude_desktop_config.json`
- Source paragraph 0938, span 2: `~/Library/Application Support/Claude/`
- Source paragraph 0938, span 3: `%APPDATA%\Claude\`
- Source paragraph 0938, span 4: `~/.config/Claude/`
- Source paragraph 0940, span 1: `mcp.log`
- Source paragraph 0940, span 2: `mcp-server-NAME.log`
- Source paragraph 0940, span 3: `~/Library/Logs/Claude`
- Source paragraph 0940, span 4: `%APPDATA%\Claude\logs`
- Source paragraph 0941, span 1: `claude mcp`
- Source paragraph 0941, span 2: `--`
- Source paragraph 0943, span 1: `/mcp`
- Source paragraph 0951, span 1: `~/.claude.json`
- Source paragraph 0952, span 1: `--scope project`
- Source paragraph 0955, span 1: `.mcp.json`
- Source paragraph 0956, span 1: `--scope user`
- Source paragraph 0959, span 1: `~/.claude.json`
- Source paragraph 0960, span 1: `.mcp.json`
- Source paragraph 0961, span 1: `https://`
- Source paragraph 0964, span 1: `.mcp.json`
- Source paragraph 0967, span 1: `env`
- Source paragraph 0970, span 1: `bookshop_server.py`
- Source paragraph 0971, span 1: `mcp`
- Source paragraph 0973, span 1: `bookshop_server.py`
- Source paragraph 0975, span 1: `C:\Users\you\lab3\.venv\Scripts\python.exe`
- Source paragraph 0983, span 1: `claude mcp list`
- Source paragraph 0984, span 1: `claude mcp add`
- Source paragraph 0984, span 2: `&`
- Source paragraph 0986, span 1: `~/.claude.json`
- Source paragraph 0986, span 2: `%USERPROFILE%\.claude.json`
- Source paragraph 0989, span 1: `.mcp.json`
- Source paragraph 0991, span 1: `claude mcp get bookshop`
- Source paragraph 0991, span 2: `Pending approval (run claude to approve)`
- Source paragraph 0992, span 1: `claude`
- Source paragraph 0993, span 1: `/mcp`
- Source paragraph 0993, span 2: `bookshop`
- Source paragraph 0994, span 1: `/`
- Source paragraph 0994, span 2: `/mcp__bookshop__recommend`
- Source paragraph 0994, span 3: `/mcp__bookshop__book_club`
- Source paragraph 0994, span 4: `/mcp__bookshop__recommend sci-fi 12`
- Source paragraph 0995, span 1: `@`
- Source paragraph 0995, span 2: `@bookshop:catalog://stats`
- Source paragraph 0996, span 1: `mcp__bookshop__search_books`
- Source paragraph 0997, span 1: `claude_desktop_config.json`
- Source paragraph 0997, span 2: `mcpServers`
- Source paragraph 1005, span 1: `claude mcp remove broken`
- Source paragraph 1005, span 2: `claude mcp remove bookshop`
- Source paragraph 1009, span 1: `.mcp.json`
- Source paragraph 1017, span 1: `~/.claude.json`
- Source paragraph 1017, span 2: `.mcp.json`
- Source paragraph 1017, span 3: `~/.claude.json`
- Source paragraph 1019, span 1: `/`
- Source paragraph 1019, span 2: `/servername:promptname (MCP)`
- Source paragraph 1019, span 3: `/mcp__servername__promptname`
- Source paragraph 1019, span 4: `@`
- Source paragraph 1019, span 5: `@server:protocol://path`
- Source paragraph 1020, span 1: `readOnlyHint`
- Source paragraph 1020, span 2: `idempotentHint`
- Source paragraph 1021, span 1: `uv`
