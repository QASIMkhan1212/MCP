# FastMCP Edition Conversion Notes

This edition adapts the MCP course for FastMCP 4.x while preserving the MCP protocol concepts from the original course.

## API conventions

| Area | FastMCP convention |
| --- | --- |
| Server | `FastMCP(...)` |
| Tool | `@mcp.tool` |
| Resource | `@mcp.resource("scheme://{argument}")` |
| Prompt | `@mcp.prompt` |
| HTTP | `mcp.run(transport="http", host=..., port=...)` |
| In-memory testing | `Client(mcp)` |
| Stdio testing | `StdioTransport(...)` with `Client(...)` |
| Shared startup state | FastMCP lifespan plus `Context` |

## What was preserved

- MCP roles, message shapes, transports, authorization concepts, and security boundaries
- The course's 13-module learning sequence
- Module quizzes and source references where they remain protocol-specific
- Original course diagrams, with FastMCP-specific implementation guidance added separately

## What changed

- Python setup uses `fastmcp>=4.2.11,<5`
- Server imports and decorators use FastMCP
- FastMCP `Client` and `StdioTransport` replace MCP SDK client setup in implementation examples
- HTTP examples use FastMCP's HTTP transport
- Tool/resource/prompt declarations use FastMCP decorators
- Module inventories are kept in one folder per module

Protocol wire formats and MCP SDK-specific low-level protocol experiments remain conceptually valid. Where an example names the MCP SDK directly, it is a protocol-level reference rather than the preferred FastMCP implementation.
