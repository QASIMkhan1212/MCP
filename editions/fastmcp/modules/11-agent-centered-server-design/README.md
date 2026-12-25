# Module 11: Designing servers that agents use well

*FastMCP 4.x edition · Module 11 of 13*

[Read this module in the FastMCP course](../../course.md#module-11-designing-servers-that-agents-use-well)

## Edition note

Protocol concepts and learning goals match the MCP Python SDK edition; code examples and implementation guidance here use FastMCP APIs.

## Overview

Module 7 gave you a server that works, and Module 8 put a model in front of it. A server can pass every test and still be hard for a model to use. The model has to choose the right tool from a name and a sentence, fill in arguments from a short description, and then read the whole result inside a limited context window. Anthropic's engineers describe a tool as a contract between deterministic software and a non-deterministic agent. This module is about writing that contract for the reader who will actually use it.

The lab builds the same small shop server twice. One version wraps a web API the way most people first would. The other is shaped around what an agent is trying to do. You look at what each one returns, measure both on the same two questions, pin the better design with nine tests, and then break three design decisions on purpose to watch the tests catch them. No API key is needed.

## What you will learn

- explain why a tool for a model is not the same thing as an API endpoint;
- apply seven design rules: task-shaped tools, clear names, results written for reading, budgeted results, errors that teach, descriptions written for a new colleague, and honest annotations;
- estimate what a design costs in context, for tool definitions and for results, and say what a host such as Claude Code does about each;
- write tests that pin down a design decision, and a small harness that compares two designs on the same tasks;
- describe how to evaluate a server with real model runs, and say what a hand-written harness cannot tell you.

## Hands-on activity

[Lab 11: One shop, two designs](../../course.md#lab-11-one-shop-two-designs)

## Extracted Python files

The [`examples/`](examples/) folder contains this module's Python source files and tests. Follow the full course for dependency setup and for scripts that need a local service or API credentials.

## Code inventory

[Browse the FastMCP-adapted examples](code-examples.md). The inventory contains **15 block excerpts** and **101 inline code spans**; snippets may need the setup and context described in the course.

## Course navigation

- Previous: [Module 10 — Security](../10-security/)
- Next: [Module 12 — The MCP ecosystem and where it is going](../12-ecosystem-and-publishing/)
- [FastMCP edition index](../../README.md)
