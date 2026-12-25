# Module 08: Build a client and an agent loop

*FastMCP 4.x edition · Module 8 of 13*

[Read this module in the FastMCP course](../../course.md#module-8-build-a-client-and-an-agent-loop)

## Edition note

Protocol concepts and learning goals match the MCP Python SDK edition; code examples and implementation guidance here use FastMCP APIs.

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

[Lab 8: Your own agent host](../../course.md#lab-8-your-own-agent-host)

## Extracted Python files

The [`examples/`](examples/) folder contains this module's Python source files and tests. Follow the full course for dependency setup and for scripts that need a local service or API credentials.

## Code inventory

[Browse the FastMCP-adapted examples](code-examples.md). The inventory contains **10 block excerpts** and **97 inline code spans**; snippets may need the setup and context described in the course.

## Course navigation

- Previous: [Module 07 — Build a real Python server](../07-python-server/)
- Next: [Module 09 — Remote servers and authorization](../09-remote-authorization/)
- [FastMCP edition index](../../README.md)
