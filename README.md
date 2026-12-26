# MCP Course

A practical, self-paced course for learning the Model Context Protocol (MCP), building Python MCP servers and clients, and understanding how to secure and ship them.

## Choose an edition

Both editions cover the same 13-module curriculum. Pick one implementation and follow its modules in order:

| Edition | Choose this if you want to build with... | Start here |
| --- | --- | --- |
| **MCP Python SDK** | The official MCP Python SDK 2.x APIs | [Course and module index](editions/mcp-python-sdk/README.md) |
| **FastMCP** | FastMCP 4.x decorators and client helpers | [Course and module index](editions/fastmcp/README.md) |

## How to use the repository

1. Open the README in your chosen edition.
2. Start at Module 01 and follow the module links in order.
3. Each module README contains the complete lesson. Open its `examples/` folder to inspect the corresponding Python files and tests.

The full course is also available as one continuous document in each edition. The module-by-module path is the recommended way to learn and find code.

## Repository layout

```text
editions/
├── mcp-python-sdk/
│   ├── README.md                 # Edition overview and module index
│   ├── modules/
│   │   ├── 01-why-mcp-exists/
│   │   │   ├── README.md         # Complete lesson
│   │   │   └── examples/         # Python examples and tests, when applicable
│   │   └── ...
│   └── docs/                     # Continuous course and source assets
└── fastmcp/
    ├── README.md                 # Edition overview and module index
    ├── modules/                  # Same lesson-first layout
    ├── course.md                 # Continuous course
    └── assets/
```

Modules 01 and 06 focus on concepts and host setup, so they do not have standalone Python example folders. The complete lesson still includes relevant snippets and commands.

## Other resources

- [FastMCP Hello starter project](editions/fastmcp/examples/hello/README.md)
- [Contribution guide](CONTRIBUTING.md)
