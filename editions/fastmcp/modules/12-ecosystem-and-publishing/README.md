# Module 12: The MCP ecosystem and where it is going

*FastMCP 4.x edition · Module 12 of 13*

[Read this module in the FastMCP course](../../course.md#module-12-the-mcp-ecosystem-and-where-it-is-going)

## Edition note

Protocol concepts and learning goals match the MCP Python SDK edition; code examples and implementation guidance here use FastMCP APIs.

## Overview

You can now build, test, secure and design a server. This module steps back from the code to what surrounds it: who decides what MCP is, how a server gets from your laptop to other people, which parts of the protocol are still moving, what people outside the project found when they tested it, and which other tools solve nearby problems.

Two kinds of source appear here, and the text keeps them apart. Official sources (the specification repository, the registry's documentation, the foundation's own posts) tell you what the project says it is doing. Independent sources (security researchers, engineers who measured something) tell you what happened when people tried it. When a number comes from an organisation that gains from it, the text says so. The lab packages the Module 7 notebook server the way the registry expects and checks the package with a script you can reuse. Nothing is published and no account is needed.

## What you will learn

- explain who owns MCP, how a change becomes part of the specification, and how often releases come;
- say what an extension is, how it is negotiated, and what its stage tells you about the risk of depending on it;
- describe the ways to distribute a server, what the official registry stores and what it does not, and what each field of `server.json` is for;
- package a server so that its name, version and ownership proof agree everywhere, and check that with a script;
- summarise the independent evidence on security, context cost and adoption, and say how far each piece can be trusted;
- explain how MCP relates to function calling, command-line tools, Agent Skills and A2A, and say when MCP is the wrong choice;
- read a roadmap as a statement of intent and plan around it.

## Hands-on activity

[Lab 12: Make the notebook server ready to publish](../../course.md#lab-12-make-the-notebook-server-ready-to-publish)

## Extracted Python files

The [`examples/`](examples/) folder contains this module's Python source files and tests. Follow the full course for dependency setup and for scripts that need a local service or API credentials.

## Code inventory

[Browse the FastMCP-adapted examples](code-examples.md). The inventory contains **22 block excerpts** and **149 inline code spans**; snippets may need the setup and context described in the course.

## Course navigation

- Previous: [Module 11 — Designing servers that agents use well](../11-agent-centered-server-design/)
- Next: [Module 13 — Capstone, build and ship Deadline Desk](../13-deadline-desk-capstone/)
- [FastMCP edition index](../../README.md)
