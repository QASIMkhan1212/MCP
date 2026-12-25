# Module 08: Build a client and an agent loop

*MCP course module 8 of 13*

[Read this module in the full course](../../docs/MCP_Course.md#module-8-build-a-client-and-an-agent-loop)

## Overview

Until now Claude Code and Claude Desktop have been the host, and you only built servers. In this module you build the other half: a small host of your own. It connects to a server, shows the model the server's tools, runs the tools the model asks for, and feeds the results back until the model is done. That loop is what every MCP-capable assistant does, and writing it once removes most of the mystery from the whole protocol.

There is also a shortcut where Anthropic's API connects to a server for you. You will learn when that fits and when it does not.

## What you will learn

- explain the agent loop and which part of it MCP provides and which part the model API provides;
- translate MCP tool definitions into the Messages API format and tool results back;
- write a host that asks for approval before a destructive tool runs, caps its turns and caps tool output;
- test the whole loop without a model, using a scripted stand-in, and check the real HTTP request without a network;
- choose between your own client and the API's MCP connector.

## Hands-on activity

[Lab 8: Your own agent host](../../docs/MCP_Course.md#lab-8-your-own-agent-host)

## Extracted Python files

The [`examples/`](examples/) folder contains this module's Python source files and tests. Follow the full course for dependency setup and for scripts that need a local service or API credentials.

## Code inventory

[Browse this module's extracted examples](code-examples.md). The inventory contains **10 block excerpts** and **97 inline code spans**; snippets are retained as course examples and may not all run independently.

## Course navigation

- Previous: [Module 07: Build a real Python server](../07-python-server/)
- Next: [Module 09: Remote servers and authorization](../09-remote-authorization/)
- [Full course and original DOCX](../../docs/MCP_Course.md)
