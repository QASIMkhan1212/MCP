# Module 02: Architecture and the protocol on the wire

*MCP course module 2 of 13*

[Read this module in the full course](../../docs/MCP_Course.md#module-2-architecture-and-the-protocol-on-the-wire)

## Overview

MCP connects a host application to servers through one client per server, and the two sides exchange JSON-RPC 2.0 messages. In the current specification, 2026-07-28, every request is self-contained: there is no handshake and no session.

## What you will learn

- name the host, client and server, and say which one creates which;
- separate the data layer from the transport layer;
- read the four JSON-RPC message shapes MCP uses, including the required `resultType`;
- explain how version and capabilities travel in `_meta` on every request, and what `server/discover` is for;
- recognize the legacy `initialize` handshake and know when you will still meet it.

## Hands-on activity

[Lab 2: Run a handshake by hand](../../docs/MCP_Course.md#lab-2-run-a-handshake-by-hand)

## Extracted Python files

The [`examples/`](examples/) folder contains this module's Python source files and tests. Follow the full course for dependency setup and for scripts that need a local service or API credentials.

## Code inventory

[Browse this module's extracted examples](code-examples.md). The inventory contains **10 block excerpts** and **123 inline code spans**; snippets are retained as course examples and may not all run independently.

## Course navigation

- Previous: [Module 01: Why MCP exists](../01-why-mcp-exists/)
- Next: [Module 03: Server features: tools, resources and prompts](../03-server-features/)
- [Full course and original DOCX](../../docs/MCP_Course.md)
