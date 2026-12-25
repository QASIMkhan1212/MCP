# Module 04: Client features: letting the server ask

*FastMCP 4.x edition · Module 4 of 13*

[Read this module in the FastMCP course](../../course.md#module-4-client-features-letting-the-server-ask)

## Edition note

Protocol concepts and learning goals match the MCP Python SDK edition; code examples and implementation guidance here use FastMCP APIs.

## Overview

Module 3 was about what a server offers. This module is about a different moment: a server is halfway through a job and needs something only the user, or the client, can supply. A checkout tool wants a yes before it spends real money. A deploy tool needs to know which of three environments you mean. A payment tool needs you to log in to your bank, which no AI application should ever see.

MCP calls these client features, because the client provides them. There are three: elicitation (ask the user), sampling (ask the client's model to write something) and roots (ask which folders matter). Elicitation is the current one. Sampling and roots are deprecated in the 2026-07-28 specification, so you will learn what they were and what replaced them, and build nothing new on them.

The idea to hold onto is how a server asks. Before 2026-07-28 it sent a request of its own to the client while your request was still open. From 2026-07-28 it returns the question as the answer to your request, and the client calls again with the reply. That one change shapes everything below, so it comes first.

## What you will learn

- explain why a server now returns a question instead of calling the client back;
- read an `input_required` result and write the retry request by hand;
- say what `requestState` is and why the server must protect it;
- choose between form mode and URL mode, and name what must never be asked in a form;
- handle all three answers a user can give: accept, decline and cancel;
- say what sampling and roots were, and what to use instead;
- report progress from a long tool, and explain how cancellation works on each transport;
- write one tool that asks a question and works for both old and new clients.

## Hands-on activity

[Lab 4: A checkout that asks before spending](../../course.md#lab-4-a-checkout-that-asks-before-spending)

## Extracted Python files

The [`examples/`](examples/) folder contains this module's Python source files and tests. Follow the full course for dependency setup and for scripts that need a local service or API credentials.

## Code inventory

[Browse the FastMCP 4.2 examples](code-examples.md). The inventory contains the validated elicitation server and FastMCP client used in the course lab.

## Course navigation

- Previous: [Module 03 — Server features: tools, resources and prompts](../03-server-features/)
- Next: [Module 05 — Transports: stdio and Streamable HTTP](../05-transports/)
- [FastMCP edition index](../../README.md)
