# Module 02: Architecture and the protocol on the wire

*FastMCP 4.x edition · Module 2 of 13*

[Read this module in the FastMCP course](../../course.md#module-2-architecture-and-the-protocol-on-the-wire)

## Edition note

Protocol concepts and learning goals match the MCP Python SDK edition; code examples and implementation guidance here use FastMCP APIs.

## Overview

MCP connects a host application to servers through one client per server, and the two sides exchange JSON-RPC 2.0 messages. In the current specification, 2026-07-28, every request is self-contained: there is no handshake and no session.

## What you will learn

- name the host, client and server, and say which one creates which;
- separate the data layer from the transport layer;
- read the four JSON-RPC message shapes MCP uses, including the required `resultType`;
- explain how version and capabilities travel in `_meta` on every request, and what `server/discover` is for;
- recognize the legacy `initialize` handshake and know when you will still meet it.

## Hands-on activity

[Lab 2: Run a handshake by hand](../../course.md#lab-2-run-a-handshake-by-hand)

## Extracted Python files

The [`examples/`](examples/) folder contains this module's Python source files and tests. Follow the full course for dependency setup and for scripts that need a local service or API credentials.

## Code inventory

[Browse the FastMCP-adapted examples](code-examples.md). The inventory contains **10 block excerpts** and **123 inline code spans**; snippets may need the setup and context described in the course.

## Course navigation

- Previous: [Module 01 — Why MCP exists](../01-why-mcp-exists/)
- Next: [Module 03 — Server features: tools, resources and prompts](../03-server-features/)
- [FastMCP edition index](../../README.md)
