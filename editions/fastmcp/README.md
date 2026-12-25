# FastMCP Edition

This is a FastMCP-specific edition of the MCP course. It keeps the protocol and architecture lessons from the original course and replaces SDK implementation details with FastMCP 3.x APIs.

## Read the edition

- [Full FastMCP course](course.md)
- [Runnable Hello example](examples/hello/README.md)
- [Original MCP SDK edition](../../README.md)
- [Original DOCX source](../mcp-python-sdk/docs/source/MCP_Course.docx)
- [Conversion and adaptation notes](CONVERSION_NOTES.md)

## Module navigation

| Module | FastMCP guide |
| --- | --- |
| 01 | [Module 01](modules/module-01/) |
| 02 | [Module 02](modules/module-02/) |
| 03 | [Module 03](modules/module-03/) |
| 04 | [Module 04](modules/module-04/) |
| 05 | [Module 05](modules/module-05/) |
| 06 | [Module 06](modules/module-06/) |
| 07 | [Module 07](modules/module-07/) |
| 08 | [Module 08](modules/module-08/) |
| 09 | [Module 09](modules/module-09/) |
| 10 | [Module 10](modules/module-10/) |
| 11 | [Module 11](modules/module-11/) |
| 12 | [Module 12](modules/module-12/) |
| 13 | [Module 13](modules/module-13/) |

## Framework differences

- Decorators use `@mcp.tool`, `@mcp.resource(...)`, and `@mcp.prompt` rather than MCP SDK builder methods.
- Server setup starts with `FastMCP(...)`.
- The FastMCP client and `StdioTransport` are used for local and in-memory testing.
- HTTP uses `mcp.run(transport="http", ...)` in this edition.
- Shared startup state uses a FastMCP lifespan and `Context`; avoid global mutable state.
