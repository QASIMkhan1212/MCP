# Module 09: Remote servers and authorization

*FastMCP 4.x edition · Module 9 of 13*

[Read this module in the FastMCP course](../../course.md#module-9-remote-servers-and-authorization)

## Edition note

Protocol concepts and learning goals match the MCP Python SDK edition; code examples and implementation guidance here use FastMCP APIs.

## Overview

Every server so far ran as a child process of one person's host, so whoever could start it already owned it. A remote server is different. It runs at a web address, many people and programs can reach it, and some of what it holds belongs to one user and not another. The moment a server leaves your laptop it needs to answer two questions on every request: who is asking, and are they allowed to ask this?

MCP answers with OAuth 2.1, the same family of standards that lets you sign in to a website with another account. This module explains who plays which role, walks the whole flow, builds a protected server, attacks it on purpose, watches a real sign-in happen, and ends with the checklist for putting a server on the internet.

## What you will learn

- name the three parties in MCP authorization and say what each one does and never does;
- trace a request from its first `401` to a working bearer token, step by step;
- explain why audience validation exists and demonstrate what happens without it;
- build a protected server with a token verifier and publish its discovery document;
- explain client registration, including why Client ID Metadata Documents replaced Dynamic Client Registration;
- list the settings that decide whether a deployed server works at all behind a real hostname.

## Hands-on activity

[Lab 9: Protect a server, attack it, then watch a real sign-in](../../course.md#lab-9-protect-a-server-attack-it-then-watch-a-real-sign-in)

## Extracted Python files

The [`examples/`](examples/) folder contains this module's Python source files and tests. Follow the full course for dependency setup and for scripts that need a local service or API credentials.

## Code inventory

[Browse the FastMCP-adapted examples](code-examples.md). The inventory contains **16 block excerpts** and **141 inline code spans**; snippets may need the setup and context described in the course.

## Course navigation

- Previous: [Module 08 — Build a client and an agent loop](../08-mcp-client-and-agent-loop/)
- Next: [Module 10 — Security](../10-security/)
- [FastMCP edition index](../../README.md)
