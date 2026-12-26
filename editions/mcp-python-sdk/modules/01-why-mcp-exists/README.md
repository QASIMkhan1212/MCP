# Module 1: Why MCP exists

*MCP Python SDK 2.x edition · Module 1 of 13*

MCP is an open standard that lets any AI application connect to any tool or data source through one protocol, instead of a custom integration for every pairing.

### Goals

By the end of this module you can:

- explain the problem MCP was created to solve, using the N×M arithmetic below;
- describe in five steps how an AI app uses a tool, and which of those steps MCP standardizes;
- say what MCP is not, and who governs it today;
- place MCP's spec versions on a timeline and explain why this course teaches a modern and a legacy protocol.

### The problem: one integration per pair

Before MCP, an AI app that wanted to read your files, query your database or post to Slack needed code written for that exact combination. Anthropic's launch announcement described models as cut off from data trapped in silos and legacy systems, with every new data source needing its own custom integration ([Anthropic, 25 Nov 2024](https://www.anthropic.com/news/model-context-protocol)).

The arithmetic shows why that does not scale. With 5 AI apps and 8 tools, custom integrations mean 5 × 8 = 40 pieces of glue code. With a shared protocol, each app implements the client side once and each tool implements the server side once, so you need 5 + 8 = 13 implementations. The 5 and 8 are illustrative; the N×M versus N+M comparison holds for any numbers.

![integrations without and with MCP · 9 versus 6](../../docs/assets/image1.png)

This picture uses a smaller example so that you can count the lines: 3 apps and 3 tools need 9 custom connectors on the left and 6 implementations on the right. With the 5 apps and 8 tools above, the gap is 40 against 13.

The official docs compare MCP to a USB-C port: one standard connector in place of a different cable for every device ([What is MCP?](https://modelcontextprotocol.io/docs/2026-07-28/getting-started/intro)).

### The one idea you need first: tool calling

A language model only produces text. To act on the world it needs the application around it to help. The pattern, usually called tool calling or function calling, runs like this:

1. The app collects descriptions of the tools it can offer: a name, a plain-language description and the arguments each tool accepts.
1. The app sends the user's message and those tool descriptions to the model.
1. The model replies with a structured request, such as call `get_weather` with `city` set to `Paris`, instead of an ordinary answer.
1. The app runs the tool and captures its result.
1. The app sends the result back to the model, which writes the final answer.

MCP standardizes steps 1 and 4: how an app discovers tools and how it runs them on an external server. Steps 2, 3 and 5 stay between your app and the model provider. The docs say MCP "does not dictate how AI applications use LLMs or manage the provided context" ([Architecture overview](https://modelcontextprotocol.io/docs/2026-07-28/learn/architecture)).

![tool calling · 5 steps, 3 parties](../../docs/assets/image2.png)

Only the blue arrows are MCP: your app asks the server which tools it has (step 1) and later asks it to run one (step 4). Steps 2, 3 and 5 are ordinary calls to the model provider's API.

### What a server can offer

Servers expose three kinds of capability, called primitives. Module 3 covers each in depth.

| Primitive | What it is | Example |
| --- | --- | --- |
| Tools | Functions the model can ask the app to run | Search issues, run a query, send a message |
| Resources | Data the app can read as context | A file, a database schema, an API response |
| Prompts | Reusable templates that structure an interaction | A code-review template with worked examples |

### What MCP is not

- Not a model or an agent framework. It carries context between an app and servers; the app still decides how to use the model.
- Not a replacement for APIs. A server often sits in front of an existing API or database and presents it as tools, resources and prompts.
- Not secure by itself. The protocol gives hosts the means to enforce consent, but a server can still be malicious or badly written. Module 10 covers this.
- Not owned by one company. Anthropic donated it to the Linux Foundation's Agentic AI Foundation in December 2025.

### Timeline, newest first

| Date | Event | Why it matters |
| --- | --- | --- |
| 2026-11-24 | [Second anniversary](https://blog.modelcontextprotocol.io/posts/mcp-turns-two/): Skills over MCP (October) and Events (November) reach beta | The project reports SDKs past 5 billion total downloads |
| 2026-08-22 | [New roadmap](https://blog.modelcontextprotocol.io/posts/mcp-roadmap/) with five priority areas | Shows where the spec is heading next |
| 2026-07-28 | [Spec 2026-07-28](https://blog.modelcontextprotocol.io/posts/2026-07-28/) | Stateless core, no handshake; the current version |
| 2026-06 | Enterprise-Managed Authorization extension | Sign in once for approved servers; stable by November |
| 2026-01-26 | [MCP Apps](https://blog.modelcontextprotocol.io/posts/2026-01-26-mcp-apps/), the first official extension | Interactive interfaces inside chat clients |
| 2025-12-09 | [MCP joins the Agentic AI Foundation](https://blog.modelcontextprotocol.io/posts/2025-12-09-mcp-joins-agentic-ai-foundation/) | Vendor-neutral governance under the Linux Foundation |
| 2025-11-25 | [Spec 2025-11-25](https://blog.modelcontextprotocol.io/posts/2025-11-25-first-mcp-anniversary/) | Experimental tasks, URL-mode elicitation, sampling with tools, client ID metadata documents |
| 2025-09-08 | [MCP Registry preview](https://blog.modelcontextprotocol.io/posts/2025-09-08-mcp-registry-preview/) | A central index of servers |
| 2025-07-31 | [Formal governance](https://blog.modelcontextprotocol.io/posts/2025-07-31-governance-for-mcp/) | Working groups and a public proposal process |
| 2025-06-18 | [Spec 2025-06-18](https://modelcontextprotocol.io/specification/2025-06-18) | Elicitation and structured output |
| 2025-03-26 | [Spec 2025-03-26](https://modelcontextprotocol.io/specification/2025-03-26) | Remote servers and authorization |
| 2024-11-25 | [Anthropic open-sources MCP](https://www.anthropic.com/news/model-context-protocol) | First spec (2024-11-05), SDKs, local servers in Claude Desktop, reference servers |

The protocol began in the summer of 2024, when David Soria Parra pitched Justin Spahr-Summers on an open protocol for connecting AI applications to tools and data; the two spent the next months building it ([MCP blog](https://blog.modelcontextprotocol.io/posts/mcp-turns-two/)).

### Who runs MCP today

On 9 December 2025 Anthropic donated MCP to the Agentic AI Foundation (AAIF), a directed fund under the Linux Foundation. Anthropic, Block and OpenAI co-founded AAIF, and Google, Microsoft, AWS, Cloudflare and Bloomberg are listed as supporters. Block's goose and OpenAI's AGENTS.md joined as founding projects, and Anthropic states that MCP's governance model stays unchanged ([Anthropic, 9 Dec 2025](https://www.anthropic.com/news/donating-the-model-context-protocol-and-establishing-of-the-agentic-ai-foundation)).

Day to day, lead and core maintainers, working groups and a public Specification Enhancement Proposal (SEP) process steer the spec ([SEP guidelines](https://modelcontextprotocol.io/community/sep-guidelines), [working and interest groups](https://modelcontextprotocol.io/community/working-interest-groups)).

Three adoption figures, all reported by the project or its founding sponsor, so read them as indicative:

- More than 10,000 active public servers and 97 million monthly Python and TypeScript SDK downloads, as of December 2025 ([Anthropic](https://www.anthropic.com/news/donating-the-model-context-protocol-and-establishing-of-the-agentic-ai-foundation)).
- More than 700 million SDK downloads in the 30 days to 23 November 2026, and more than 5 billion in total ([MCP blog](https://blog.modelcontextprotocol.io/posts/mcp-turns-two/)).
- Close to two thousand Registry entries by November 2025 ([MCP blog](https://blog.modelcontextprotocol.io/posts/2025-11-25-first-mcp-anniversary/)).

### Modern and legacy: how this course handles versions

Spec versions are dates. The newest, 2026-07-28, removed the `initialize` handshake and protocol-level sessions. Existing deployments written for earlier versions do not disappear overnight, and the spec defines how both eras interoperate.

This course uses the spec's own terms: modern means 2026-07-28 and later, legacy means 2025-11-25 and earlier, and a dual-era implementation speaks both ([versioning and compatibility](https://modelcontextprotocol.io/specification/2026-07-28/basic/versioning)). Module 2 teaches the modern protocol first and the legacy handshake second, so you can read old code and logs too.

### Exercise: map a tool you use to MCP roles

Pick an AI app you use and one external system you wish it could reach. Write down four things: which app is the host, what the server would expose as a tool, a resource and a prompt, and whether the server should run locally or remotely.

Example: the host is Claude Desktop and the server is a filesystem server on your own machine. The tool searches files, the resource is a file's contents, and the prompt is a summarize-this-folder template. It runs locally because it needs your files.

### Check yourself

1. Without a shared protocol, how many custom integrations do 6 apps and 10 tools need? How many implementations are needed with one?
1. Which two of the five tool-calling steps does MCP standardize?
1. Name the three server primitives.
1. True or false: MCP decides which tool the model picks.
1. Which foundation has governed MCP since December 2025, and under which parent organization?
1. In this course, what do modern and legacy mean?

Answers (cover them while you work):

1. 6 × 10 = 60 integrations without a protocol, and 6 + 10 = 16 implementations with one.
1. Step 1 (discovering tools) and step 4 (running them on a server).
1. Tools, resources and prompts.
1. False. MCP does not dictate how applications use the model; the app and model choose.
1. The Agentic AI Foundation, a directed fund under the Linux Foundation.
1. Modern is spec 2026-07-28 and later, with per-request version and capabilities and no handshake. Legacy is 2025-11-25 and earlier, which opens with an `initialize` handshake.

Sources: [Anthropic announcement](https://www.anthropic.com/news/model-context-protocol), [Anthropic on AAIF](https://www.anthropic.com/news/donating-the-model-context-protocol-and-establishing-of-the-agentic-ai-foundation), [What is MCP?](https://modelcontextprotocol.io/docs/2026-07-28/getting-started/intro), [Architecture overview](https://modelcontextprotocol.io/docs/2026-07-28/learn/architecture), [Two Years of MCP Builders](https://blog.modelcontextprotocol.io/posts/mcp-turns-two/).

---

**Runnable code:** This module has no standalone Python project; its examples are included in this lesson.

[Next: Module 02 — Architecture and the protocol on the wire](../02-protocol-architecture/)
