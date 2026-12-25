# Module 10: Security

*FastMCP 4.x edition · Module 10 of 13*

[Read this module in the FastMCP course](../../course.md#module-10-security)

## Edition note

Protocol concepts and learning goals match the MCP Python SDK edition; code examples and implementation guidance here use FastMCP APIs.

## Overview

An MCP server gives a language model hands. It can read files, call web services, run commands and change data, and the model deciding to use those hands has just read text that anyone might have written. That combination is why security is a core part of MCP and not an appendix. Module 9 covered one half, proving who is calling. This module covers the rest: bugs you can write into a server, risks you accept when you install one, and the problem the protocol cannot solve for you, which is hostile text.

The lab builds a small server with four classic holes closed and a test proving each one. Then you reopen each hole on purpose and watch its test fail.

## What you will learn

- name the trust boundaries in an MCP setup and say what can cross each one;
- explain prompt injection, tool poisoning and rug pulls, and say which defences exist and which do not;
- write a server that is safe against path traversal, server-side request forgery and shell injection, and test it offline;
- pin and compare tool definitions so a changed description does not go unnoticed;
- vet and contain a third-party local server before you run it.

## Hands-on activity

[Lab 10: Four holes, four tests](../../course.md#lab-10-four-holes-four-tests)

## Extracted Python files

The [`examples/`](examples/) folder contains this module's Python source files and tests. Follow the full course for dependency setup and for scripts that need a local service or API credentials.

## Code inventory

[Browse the FastMCP-adapted examples](code-examples.md). The inventory contains **11 block excerpts** and **55 inline code spans**; snippets may need the setup and context described in the course.

## Course navigation

- Previous: [Module 09 — Remote servers and authorization](../09-remote-authorization/)
- Next: [Module 11 — Designing servers that agents use well](../11-agent-centered-server-design/)
- [FastMCP edition index](../../README.md)
