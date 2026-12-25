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
