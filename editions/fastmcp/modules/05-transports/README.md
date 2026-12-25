# Module 05: Transports: stdio and Streamable HTTP

*FastMCP 4.x edition · Module 5 of 13*

[Read this module in the FastMCP course](../../course.md#module-5-transports-stdio-and-streamable-http)

## Edition note

Protocol concepts and learning goals match the MCP Python SDK edition; code examples and implementation guidance here use FastMCP APIs.

## Overview

Until now the lessons ran over stdio or in memory and you never had to think about how the bytes travel. That is by design. A transport only carries messages. It does not change what they mean, so the tools, resources, prompts and questions from Modules 3 and 4 behave the same on every transport. This module covers the two standard ones, what each requires of you, and the mistakes that are easy to make.

## What you will learn

- choose between stdio and Streamable HTTP for a given server;
- explain why a server must never write anything but protocol messages to stdout;
- describe a Streamable HTTP exchange: the endpoint, the headers, and when the reply is JSON and when it is a stream;
- say what the `Mcp-Method` and `Mcp-Name` headers are for and what happens when they disagree with the body;
- explain why a server must check the `Origin` header and bind to localhost when it runs locally;
- recognize the older transport shapes (sessions, the GET stream, HTTP+SSE) and know which are gone.

## Hands-on activity

[Lab 5: See the bytes](../../course.md#lab-5-see-the-bytes)

## Extracted Python files

The [`examples/`](examples/) folder contains this module's Python source files and tests. Follow the full course for dependency setup and for scripts that need a local service or API credentials.

## Code inventory

[Browse the FastMCP-adapted examples](code-examples.md). The inventory contains **8 block excerpts** and **80 inline code spans**; snippets may need the setup and context described in the course.

## Course navigation

- Previous: [Module 04 — Client features: letting the server ask](../04-client-features/)
- Next: [Module 06 — Using MCP today: Claude Desktop, Claude Code and connectors](../06-using-mcp-in-practice/)
- [FastMCP edition index](../../README.md)
