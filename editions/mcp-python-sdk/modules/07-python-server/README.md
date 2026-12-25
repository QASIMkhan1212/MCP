# Module 07: Build a real Python server

*MCP course module 7 of 13*

[Read this module in the full course](../../docs/MCP_Course.md#module-7-build-a-real-python-server)

## Overview

The bookshop in Lab 3 kept its data in a Python dictionary, which is perfect for learning and wrong for anything real. A server that people rely on opens a database, logs what it does, refuses bad input, fails in ways the model can recover from, and has tests that run in a second. This module builds that kind of server from an empty folder, using only features you have already met plus a few that make them practical: the lifespan, the Context, logging and tests.

## What you will learn

- create a Python MCP project with uv and pin the SDK version;
- open and close shared resources with a lifespan, and reach them from a tool through the `Context`;
- tell the three ways a tool can fail apart, and choose which one you want;
- log from a stdio server without breaking the protocol stream;
- write fast automated tests for tools, annotations and progress using the in-memory `Client`;
- register the finished server with Claude Code, with its own environment variables.

## Hands-on activity

[Lab 7: A notebook server with tests](../../docs/MCP_Course.md#lab-7-a-notebook-server-with-tests)

## Extracted Python files

The [`examples/`](examples/) folder contains this module's Python source files and tests. Follow the full course for dependency setup and for scripts that need a local service or API credentials.

## Code inventory

[Browse this module's extracted examples](code-examples.md). The inventory contains **12 block excerpts** and **87 inline code spans**; snippets are retained as course examples and may not all run independently.

## Course navigation

- Previous: [Module 06: Using MCP today: Claude Desktop, Claude Code and connectors](../06-using-mcp-in-practice/)
- Next: [Module 08: Build a client and an agent loop](../08-mcp-client-and-agent-loop/)
- [Full course and original DOCX](../../docs/MCP_Course.md)
