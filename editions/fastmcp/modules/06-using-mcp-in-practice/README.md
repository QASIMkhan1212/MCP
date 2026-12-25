# Module 06: Using MCP today: Claude Desktop, Claude Code and connectors

*FastMCP 4.x edition · Module 6 of 13*

[Read this module in the FastMCP course](../../course.md#module-6-using-mcp-today-claude-desktop-claude-code-and-connectors)

## Edition note

Protocol concepts and learning goals match the MCP Python SDK edition; code examples and implementation guidance here use FastMCP APIs.

## Overview

So far the only client you have used is code you wrote. Most people meet MCP differently: they add a server to an application they already use. This module shows what that looks like in Claude Desktop, Claude Code and Claude's custom connectors, what each application does with the tools, prompts, resources and questions from Modules 3 and 4, and what to check before you trust a server. It ends with a lab that connects your Lab 3 bookshop to a real host.

Connecting is always the same act. You tell the host how to reach the server: a **command** to launch it (stdio) or a **URL** to call (Streamable HTTP). Everything else in this module is where each application wants that command or URL written down.

## What you will learn

- connect a local server to Claude Desktop and to Claude Code, and a remote one as a custom connector;
- explain what the three scopes in Claude Code mean and where each one is stored;
- say how a host shows tools, prompts, resources and elicitation to a user;
- explain why a server's annotations, descriptions and output size change how a host treats it;
- diagnose a server that does not show up, starting from the launch command;
- list the habits that keep a third-party server from becoming a problem.

## Hands-on activity

[Lab 6: Connect your bookshop to a real host](../../course.md#lab-6-connect-your-bookshop-to-a-real-host)

## Python source files

This module has no standalone Python source files; its examples are host configuration and protocol usage.

## Code inventory

[Browse the FastMCP-adapted examples](code-examples.md). The inventory contains **14 block excerpts** and **71 inline code spans**; snippets may need the setup and context described in the course.

## Course navigation

- Previous: [Module 05 — Transports: stdio and Streamable HTTP](../05-transports/)
- Next: [Module 07 — Build a real Python server](../07-python-server/)
- [FastMCP edition index](../../README.md)
