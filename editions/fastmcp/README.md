# FastMCP Edition

This is a FastMCP-specific edition of the MCP course. It keeps the protocol and architecture lessons from the original course and replaces SDK implementation details with FastMCP 3.x APIs.

## Read the edition

- [Full FastMCP course](course.md)
- [Runnable Hello example](examples/hello/README.md)
- [Original MCP SDK edition](../mcp-python-sdk/README.md)
- [Original DOCX source](../mcp-python-sdk/docs/source/MCP_Course.docx)
- [Conversion and adaptation notes](CONVERSION_NOTES.md)

## Module navigation

| Module | FastMCP guide |
| --- | --- |
| 01 — Why MCP exists | [Module guide](modules/01-why-mcp-exists/) |
| 02 — Protocol architecture | [Module guide](modules/02-protocol-architecture/) |
| 03 — Server features | [Module guide](modules/03-server-features/) |
| 04 — Client features | [Module guide](modules/04-client-features/) |
| 05 — Transports | [Module guide](modules/05-transports/) |
| 06 — Using MCP in practice | [Module guide](modules/06-using-mcp-in-practice/) |
| 07 — Python server | [Module guide](modules/07-python-server/) |
| 08 — MCP client and agent loop | [Module guide](modules/08-mcp-client-and-agent-loop/) |
| 09 — Remote authorization | [Module guide](modules/09-remote-authorization/) |
| 10 — Security | [Module guide](modules/10-security/) |
| 11 — Agent-centered server design | [Module guide](modules/11-agent-centered-server-design/) |
| 12 — Ecosystem and publishing | [Module guide](modules/12-ecosystem-and-publishing/) |
| 13 — Deadline Desk capstone | [Module guide](modules/13-deadline-desk-capstone/) |

## Framework differences

- Decorators use `@mcp.tool`, `@mcp.resource(...)`, and `@mcp.prompt` rather than MCP SDK builder methods.
- Server setup starts with `FastMCP(...)`.
- The FastMCP client and `StdioTransport` are used for local and in-memory testing.
- HTTP uses `mcp.run(transport="http", ...)` in this edition.
- Shared startup state uses a FastMCP lifespan and `Context`; avoid global mutable state.
