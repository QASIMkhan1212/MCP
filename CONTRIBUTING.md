# Contributing

Thank you for helping improve this repository.

## Repository layout

The repository has two edition folders:

- `editions/mcp-python-sdk/` for the official MCP Python SDK course
- `editions/fastmcp/` for the FastMCP 4.x course

Keep module numbering and protocol concepts aligned across editions.

## Before editing

- Keep changes focused on one module or one repository-level issue.
- Preserve source attribution and avoid replacing course examples with unrelated implementations.
- Keep links relative and verify them on GitHub.
- Do not commit API keys, tokens, passwords, `.env` files, or personal information.

## Editing the course

The authoritative source is the supplied DOCX. When correcting the Markdown edition:

1. Make the same change in the corresponding module guide or code inventory where applicable.
2. Preserve code block boundaries and language labels.
3. Keep diagrams in `editions/mcp-python-sdk/docs/assets/` and update relative image paths.
4. Use descriptive headings and complete sentences.

## Editing module code inventories

Code extracted from the DOCX should include:

- the source paragraph or section reference;
- complete code when a block is complete;
- a clear indication that fragments or sample output are illustrative.

Do not present a course fragment as a complete runnable project unless it has been tested and documented as such.

## Validation

Before submitting a change:

- run a link check or verify changed links manually;
- run `git diff --check`;
- confirm every Markdown file renders without broken code fences or tables;
- review the final diff for accidental secrets or unrelated files.
