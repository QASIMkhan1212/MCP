# Module 03: Server features: tools, resources and prompts

*FastMCP 4.x edition · Module 3 of 13*

[Read this module in the FastMCP course](../../course.md#module-3-server-features-tools-resources-and-prompts)

## Edition note

Protocol concepts and learning goals match the MCP Python SDK edition; code examples and implementation guidance here use FastMCP APIs.

## Overview

A server offers three kinds of things to an AI application: tools, resources and prompts. On the wire they look alike, since each has a list call and a use call. What differs is who is in control of them: the model, the application or the user. Getting that choice right is most of the design work in an MCP server.

## What you will learn

- choose between a tool, a resource and a prompt by asking who controls the capability;
- read a tool definition and explain every field in it;
- tell a protocol error from a tool execution error, and know which one to produce;
- build resources and resource templates, and keep file-serving resources safe;
- write prompts with arguments and multi-message output;
- explain completion, pagination, caching hints and change notifications;
- build and probe a bookshop server that uses all of it (Lab 3).

## Hands-on activity

[Lab 3: Build and probe a bookshop server](../../course.md#lab-3-build-and-probe-a-bookshop-server)

## Extracted Python files

The [`examples/`](examples/) folder contains this module's Python source files and tests. Follow the full course for dependency setup and for scripts that need a local service or API credentials.

## Code inventory

[Browse the FastMCP-adapted examples](code-examples.md). The inventory contains **12 block excerpts** and **265 inline code spans**; snippets may need the setup and context described in the course.

## Course navigation

- Previous: [Module 02 — Architecture and the protocol on the wire](../02-protocol-architecture/)
- Next: [Module 04 — Client features: letting the server ask](../04-client-features/)
- [FastMCP edition index](../../README.md)
