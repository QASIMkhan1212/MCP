# MCP Course: From Protocol to Production

A complete, hands-on learning repository for the **Model Context Protocol (MCP)**. The course progresses from protocol fundamentals to secure Python servers, MCP clients, remote authorization, security, design, publishing, and a production-style capstone.

## Choose an edition

- **[FastMCP 3.x edition](fastmcp/)** — the same course with FastMCP decorators, clients, lifespan, transport, testing, and packaging APIs
- **MCP Python SDK edition** — the original implementation-based course below

## Start here

- **[Read the complete course](docs/MCP_Course.md)** — 13 modules, hands-on labs, quizzes, diagrams, and source references
- **[Download the original DOCX](docs/source/MCP_Course.docx)** — preserve the source document as provided
- **[Browse the module index](#module-index)** — jump to each module and its extracted examples

## Repository at a glance

| Resource | Purpose |
| --- | --- |
| [`docs/MCP_Course.md`](docs/MCP_Course.md) | GitHub-readable full course |
| [`docs/assets/`](docs/assets/) | Course diagrams used by the Markdown edition |
| [`docs/source/MCP_Course.docx`](docs/source/MCP_Course.docx) | Original Word source |
| [`module-01/`](module-01/) through [`module-13/`](module-13/) | Module guides and code inventories |
| [`CONTRIBUTING.md`](CONTRIBUTING.md) | Repository editing and contribution guidance |

## Module index

| Module | Topic | Hands-on focus |
| ---: | --- | --- |
| [01](module-01/) | Why MCP exists | Role mapping exercise |
| [02](module-02/) | Protocol architecture | Modern and legacy handshakes |
| [03](module-03/) | Server features | Tools, resources, and prompts |
| [04](module-04/) | Client features | Elicitation and server questions |
| [05](module-05/) | Transports | stdio and Streamable HTTP |
| [06](module-06/) | MCP in practice | Claude Desktop, Claude Code, and connectors |
| [07](module-07/) | Python server | Notebook server with tests |
| [08](module-08/) | MCP client | Agent loop and tool execution |
| [09](module-09/) | Remote authorization | OAuth and protected servers |
| [10](module-10/) | Security | Threats and defensive testing |
| [11](module-11/) | Server design | Agent-focused tool contracts |
| [12](module-12/) | MCP ecosystem | Registry, governance, and publishing |
| [13](module-13/) | Deadline Desk capstone | Build, break, test, package, and ship |

## Choose a study path

- **Complete course:** modules 1–13 in sequence
- **Builder path:** 1, 2, 6, 7, 8, 11, and 13
- **Security path:** 1, 2, 5, 9, and 10
- **Code-only review:** open each module's `code-examples.md`

## Recommended setup

The labs require **Python 3.10 or newer**. The course uses [`uv`](https://docs.astral.sh/uv/) and MCP Python SDK 2.x. Node.js is optional and is mainly needed for Inspector or `npx`-based examples.

```bash
# Verify uv
uv --version

# Create and enter a project for an individual lab
mkdir my-mcp-lab
cd my-mcp-lab
uv init
uv add "mcp>=2,<3"
```

See [Module 7](module-07/) for a complete server project workflow and [Module 13](module-13/) for the capstone structure.

## Code extraction format

Each module contains:

- a `README.md` with the module overview and learning goals;
- a `code-examples.md` preserving block code and inline code references;
- source paragraph numbers for traceability back to the original DOCX.

> Code in this repository is an organized extraction of course material. Illustrative snippets, commands, test output, and partial examples may require context or setup from the full course and are not all standalone applications.

## Contributing

Corrections to links, formatting, code extraction, and module summaries are welcome. Read [`CONTRIBUTING.md`](CONTRIBUTING.md) before making changes.

## Content and licensing

The repository preserves and organizes the supplied MCP course. The original DOCX remains in [`docs/source/`](docs/source/). If you redistribute or reuse the course content, retain source attribution and confirm rights appropriate to the destination.
