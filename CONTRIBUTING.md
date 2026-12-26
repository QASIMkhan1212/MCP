# Contributing

Thank you for helping improve this repository.

## Repository layout

The repository has two edition folders. Each module README is the complete lesson; module-specific runnable code and tests live beside it in `examples/`:

- `editions/mcp-python-sdk/` for the official MCP Python SDK course
- `editions/fastmcp/` for the FastMCP 4.x course

Keep module numbering and protocol concepts aligned across editions.

## Before editing

- Keep changes focused on one module or one repository-level issue.
- Preserve source attribution and avoid replacing course examples with unrelated implementations.
- Keep links relative and verify them on GitHub.
- Do not commit API keys, tokens, passwords, `.env` files, or personal information.

## Editing the course

The full-course Markdown files provide a continuous reading version, and each module README provides the same lesson in the module-first layout. Keep both copies aligned when changing course material:

1. Make the change in the full-course Markdown and the matching module README in each affected edition.
2. Preserve code block boundaries and language labels.
3. Keep diagrams in `editions/mcp-python-sdk/docs/assets/` and update relative image paths.
4. Use descriptive headings and complete sentences.

## Editing runnable examples

Keep runnable Python examples in the matching module's `examples/` folder. Before adding or updating an example:

- test it with the dependencies and setup described in the lesson;
- document external services, credentials, and environment variables it requires;
- keep illustrative snippets and command output in the lesson rather than presenting them as standalone programs.

Do not present an untested course fragment as a complete runnable project.

## Validation

Before submitting a change:

- run a link check or verify changed links manually;
- run `git diff --check`;
- confirm every Markdown file renders without broken code fences or tables;
- review the final diff for accidental secrets or unrelated files.
