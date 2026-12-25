# Module 13: Capstone, build and ship Deadline Desk

*FastMCP 4.x edition · Module 13 of 13*

[Read this module in the FastMCP course](../../course.md#module-13-capstone-build-and-ship-deadline-desk)

## Edition note

Protocol concepts and learning goals match the MCP Python SDK edition; code examples and implementation guidance here use FastMCP APIs.

## Overview

Twelve modules gave you the parts: the protocol, tools, resources and prompts, transports, FastMCP, clients, authorization, security, tool design and shipping. This module puts them in one project. You get a brief and an acceptance test suite first. You build the server until every test passes, break it on purpose to prove the tests mean something, and then run the finished package the way a host would.

**What you will build.** Deadline Desk keeps a student's course deadlines in a local SQLite file. A model connected to it can answer "what is due this week?", add a task, mark one done, and delete one after asking you. It has five tools, one resource and one prompt. It is small enough for an evening, and it still needs every habit from the course: shaping tools for a model, treating all text as untrusted, testing through a real client, and shipping something a host can start.

## What you will learn

- turn a short brief into an interface contract (tools, inputs, outputs, annotations) before you write any code
- write acceptance tests that check design, security and packaging rules, not only the happy path
- build a server until all of those tests pass
- prove that a test earns its place by breaking the server on purpose and watching the test fail
- check the release files, build a wheel and run it through a client with uvx
- say plainly what this server does not protect against

## Hands-on activity

[Lab 13: Build, break and ship Deadline Desk](../../course.md#lab-13-build-break-and-ship-deadline-desk)

## Extracted Python files

The [`examples/`](examples/) folder contains the Python server, acceptance tests, and a pinned tool snapshot. From that folder, run `uv run pytest -q`.

## Code inventory

[Browse the FastMCP-adapted examples](code-examples.md). The inventory contains **60 block excerpts** and **527 inline code spans**; snippets may need the setup and context described in the course.

## Course navigation

- Previous: [Module 12 — The MCP ecosystem and where it is going](../12-ecosystem-and-publishing/)
- [FastMCP edition index](../../README.md)
