# Module 12: The MCP ecosystem and where it is going

*FastMCP 4.x edition · Module 12 of 13*

You can now build, test, secure and design a server. This module steps back from the code to what surrounds it: who decides what MCP is, how a server gets from your laptop to other people, which parts of the protocol are still moving, what people outside the project found when they tested it, and which other tools solve nearby problems.

Two kinds of source appear here, and the text keeps them apart. Official sources (the specification repository, the registry's documentation, the foundation's own posts) tell you what the project says it is doing. Independent sources (security researchers, engineers who measured something) tell you what happened when people tried it. When a number comes from an organisation that gains from it, the text says so. The lab packages the Module 7 notebook server the way the registry expects and checks the package with a script you can reuse. Nothing is published and no account is needed.

### Goals

By the end of this module you can:

- explain who owns MCP, how a change becomes part of the specification, and how often releases come;
- say what an extension is, how it is negotiated, and what its stage tells you about the risk of depending on it;
- describe the ways to distribute a server, what the official registry stores and what it does not, and what each field of `server.json` is for;
- package a server so that its name, version and ownership proof agree everywhere, and check that with a script;
- summarise the independent evidence on security, context cost and adoption, and say how far each piece can be trusted;
- explain how MCP relates to function calling, command-line tools, Agent Skills and A2A, and say when MCP is the wrong choice;
- read a roadmap as a statement of intent and plan around it.

### Who decides what MCP is

Module 1 told you that Anthropic donated MCP to the Agentic AI Foundation (AAIF), a directed fund under the Linux Foundation, in December 2025. The foundation has grown since. Its one-year post (December 2026) reports 310 member organisations, up from 49 at launch, and ten hosted projects, up from three. Besides MCP, goose and AGENTS.md, the list now includes the Agent2Agent protocol (A2A) and Agent Skills, two neighbours of MCP that this module returns to. Those figures are the foundation's own.

Changes to the protocol itself go through a public process in the specification repository. A change starts as a **Specification Enhancement Proposal (SEP)**: a pull request that describes the change and needs a sponsor, which is either a working group or the Core Maintainers. Working groups own an area (transports, the registry, apps, SDKs and others). Interest groups (auth, security, enterprise and others) are where a problem is framed before anyone proposes a fix. SEPs come in four types: Standards Track (a new protocol feature or an interoperability standard), Informational (guidance with no new feature), Process (how the project works) and Extensions Track (a protocol extension). A SEP then moves through these statuses.

| Status | Meaning |
| --- | --- |
| draft | Has a sponsor and is under informal review in its pull request |
| in-review | In the review queue for the Core Maintainers' decision |
| accepted | Approved. The specification text, a reference implementation and the conformance tests are still to come |
| final | All of that exists and the pull request is merged |
| rejected, withdrawn, superseded | Declined by the Core Maintainers, pulled by its author, or replaced by a newer SEP |
| dormant | No sponsor after 180 days. The pull request is closed, and a sponsor can revive it |

You will see SEP numbers throughout the changelog (SEP-2575, for example, made the protocol stateless). A SEP's page explains why a decision was made, which the specification text alone does not.

### How releases, deprecations and SDK tiers work

Specification releases come every six months, generally on the last Tuesday of March and September. Each release has an eight-month cycle, and the cycles overlap by two months.

| Months before release | What happens |
| --- | --- |
| 8 | Planning begins. The Core Maintainers propose a roadmap and gather feedback |
| 6 | Core Maintainer review opens. Priorities are published and scheduled SEP reviews begin |
| 2.5 | Soft freeze. The scope is fixed, and included SEPs must be final and merged |
| 1.5 | Tier 1 SDKs publish betas that support the frozen specification |
| 1 | Hard freeze. Only critical fixes |
| 0 | Release, with release notes and migration guidance |

The release date does not move for unfinished proposals. A SEP that misses the soft freeze waits for a later release. The next release is targeted for 30 March 2027 (version `2027-03-30`). It replaces an earlier December 2026 target and is the first on this schedule. Specification versions stay date-based, and Appendix D keeps the full timeline.

Every feature is Active, Deprecated or Removed. A deprecated feature stays in the specification with a documented migration path. The minimum deprecation window is twelve months, and the earliest removal is the first specification revision released after that window. The window can be shortened only for an active security risk (a vulnerability with a published advisory or documented exploitation in the wild, and no mitigation that works in place), with Core Maintainer approval, and never to less than ninety days. The 2026-07-28 release was the first to follow this policy. It deprecated roots, sampling, logging, Dynamic Client Registration, two values of `includeContext` and the HTTP+SSE transport, so none of them can disappear before the first revision released on or after 28 July 2027. Read "deprecated" as a warning with a date: do not start anything new on the feature, and plan the move.

SDKs have tiers too, and the tier tells you what to expect from the SDK you depend on.

|  | Tier 1: fully supported | Tier 2: committed to full support | Tier 3: experimental |
| --- | --- | --- | --- |
| Conformance tests passed | 100% | 80% | No minimum |
| New protocol features | Before the new specification version is released | Within 6 months | No commitment |
| Issue triage | Within 2 business days | Within a month | None |
| Critical bug fixed | Within 7 days | Within two weeks | None |

Conformance is measured with a public test suite. Each official SDK runs it against its default branch and publishes the results. An SDK can be moved down a tier if its tests fail continuously for four weeks: from Tier 1 when any test fails, from Tier 2 when more than 20% fail. Before you build something on an SDK, look at its tier and its published conformance results. A Tier 3 SDK can be excellent and still carries no promise.

### Finding and shipping servers

You have run servers two ways: as a program that a client starts (stdio) and as a URL (Streamable HTTP). Shipping a server means choosing how other people get it.

| Route | What the user gets | Choose it when |
| --- | --- | --- |
| A package on npm or PyPI, started with `npx` or `uvx` | A command that their client runs on their own machine, over stdio | The server needs their files or credentials, and your users are comfortable with a developer toolchain |
| An MCPB bundle | One file that holds the server and the runtime it needs, installed by a host that supports bundles | Your users should not have to install Node or Python |
| A remote server | A URL plus sign-in, usually OAuth (Module 9) | The service is shared, you want to control updates and logs, or the data lives on your side |
| A container image | An image that the host runs | You already ship the server as a container |

Once a server can be fetched, the next problem is that nobody can find it. The **official MCP Registry** (registry.modelcontextprotocol.io) is the project's answer, and its documentation is direct about what it is and is not.

- It is in preview. The documentation warns that breaking changes or data resets may occur before general availability.
- It stores metadata only. An entry points at a package (npm, PyPI, NuGet, Cargo, a container image or an MCPB file) or at a remote URL. The code stays where it is hosted.
- Names are namespaced in reverse DNS form. `io.github.username/server` ties the name to a GitHub account, and `com.example/server` ties it to a domain you control. Only the owner of the account or domain can publish under it.
- It is for public servers. It does not support private servers, and the official codebase is not designed for self-hosting.
- Its main readers are downstream aggregators such as marketplaces, which add curation and ratings. Host applications are not meant to query it directly. They should use registries that implement its OpenAPI specification.
- It does not scan code. That is delegated to the package registries and the aggregators. The registry focuses on namespace authentication and metadata, and its maintainers can remove spam or malicious entries by hand.

Read the last point twice. A registry entry proves who published a name. It does not prove the code is safe, so the audit from Module 10 applies to every server you install, including one found through the registry.

An entry is a `server.json` file. The fields below are the ones you will write most often. The limits come from the registry's JSON schema, and the lab checks two of them.

| Field | What it holds | Limits |
| --- | --- | --- |
| `name` | The server's unique name, in reverse DNS form, such as `io.github.username/server-name` | 3 to 200 characters, and it must match `^[a-zA-Z0-9.-]+/[a-zA-Z0-9._-]+$` |
| `description` | What the server does, in one line | 1 to 100 characters |
| `title` | A display name | Up to 100 characters |
| `version` | The version of this entry | Up to 255 characters |
| `packages` | Where the code is: `registryType` (npm, pypi, nuget, cargo, oci or mcpb), `identifier`, `version`, `runtimeHint`, `transport` and `environmentVariables` | Each package needs `registryType`, `identifier` and `transport` |
| `remotes` | Hosted endpoints: a transport type such as streamable-http, a `url`, and optional headers and variables |  |
| `repository`, `websiteUrl` | The source repository and a home page | An entry needs at least one package, one remote or an HTTPS `websiteUrl` |

`name`, `description` and `version` are required. The registry also has to confirm that you own the package you point at, and each package type has its own proof.

| Package type | How the registry checks that you own it |
| --- | --- |
| PyPI | The line `mcp-name: ` followed by the server name must appear in the README that PyPI shows. It may sit inside an HTML comment |
| npm | A `mcpName` field in `package.json` |
| Cargo | The same `mcp-name:` line in the README that crates.io shows |
| MCPB | The file's URL must contain "mcp", and `server.json` must give the file's `fileSha256`. The registry does not check the hash. Clients do, before they install |

The name in that line must equal `name` in `server.json`. A period glued to the end of it makes it a different string.

You publish with the `mcp-publisher` command line tool. Its reference describes these commands.

| Command | What it does |
| --- | --- |
| `init` | Writes a `server.json` template. It detects your package manager and leaves `TODO:` placeholders for what it cannot detect |
| `login github` | Signs you in through the browser. It grants the `io.github.` namespaces of your account and your organisations. A token flag exists for automation |
| `login github-oidc` | Signs in from GitHub Actions without a browser |
| `login dns` and `login http` | Prove that you control a domain, using a private key, for names such as `com.example/server` |
| `validate` | Checks JSON syntax, the schema and some extra rules, and reports every problem at once |
| `publish` | Validates the file, then the registry checks the package ownership and the namespace, and publishes |
| `status` | Marks a version active, deprecated or deleted, with an optional message |
| `logout` | Removes the stored token. It does not revoke the token on the server |

The registry's public API can be searched with `GET https://registry.modelcontextprotocol.io/v0.1/servers?search=` followed by your text. The lab does not call it.

One more discovery effort is under way. A **Server Card** is a document that describes a server (what it is and how to connect) so that a client can learn about it before connecting. It is a Beta extension with its own working group, whose charter says the format should stay close to a subset of `server.json`.

### Extensions

The core specification has to stay small enough for every SDK to implement. **Extensions** let optional features move faster without that cost. An extension has an identifier of the form `vendor-prefix/name`. Official ones use the prefix `io.modelcontextprotocol`, and third parties use a reversed domain name of their own. An extension is opt-in at every stage. It is used only when both sides declare it in the `extensions` map of their capabilities, which you met in the architecture module: the client in its per-request capabilities, and the server in its `server/discover` answer (older versions used `initialize`). A side that does not support an extension must keep working without it.

An extension moves through three stages: Experimental, Beta and Stable. An accepted Extensions Track SEP moves it to Beta, and a second one moves it to Stable. It can also be promoted into the core specification by a Standards Track SEP. The stage is how you judge the risk of building on it.

| Extension (as of 8 December 2026) | Stage | What it is for |
| --- | --- | --- |
| OAuth Client Credentials | Stable | Sign-in for software that calls a server without a person present |
| Enterprise-Managed Authorization | Stable | A company's identity provider decides which users and clients may reach which servers |
| MCP Apps (`io.modelcontextprotocol/ui`) | Stable | Tools that return an interactive page shown inside the conversation |
| MCP Tasks (`io.modelcontextprotocol/tasks`) | Beta | Work that continues after the first response and is checked on later |
| Skills over MCP | Beta | Finding and delivering agent skills through MCP servers |
| Server Cards | Beta | A document that describes a server before you connect to it |
| Events | Beta | Servers that send events to clients instead of waiting to be asked |
| Interceptors, variants, tool annotations, file uploads, filesystems | Experimental | Ideas being tried in separate repositories |

MCP Apps is the one most people meet first. A tool declares a UI resource in its description (`_meta.ui.resourceUri`, pointing at a `ui://` resource that holds an HTML page). The host can fetch it before the tool is even called, and renders it in a sandboxed iframe that cannot reach the host page or its cookies. The page can call tools on the server, and the host can push fresh results to it. The page may load outside scripts only from the origins that the server lists in `_meta.ui.csp`. The documentation's own advice is to use a plain web app if your case does not need the conversation around it.

Support differs from host to host. The extension documentation links a community-maintained client matrix that shows which hosts (Claude, VS Code, ChatGPT, Cursor and others) support which extensions. Check it before you build on an extension, because an extension that your users' host ignores does nothing for them.

### Reading the roadmap

The roadmap page calls itself current thinking, not firm commitments, and was last updated on 16 November 2026. It names five priority areas.

- **Agentic messaging.** Tasks for long-running work, moving from an extension toward the core, plus server-initiated events and webhooks.
- **HTTP-native transport.** Unify and harden Streamable HTTP, and add caching hints (`ttlMs` and `cacheScope`, and ETags) so that clients need not fetch lists again.
- **Agent identity and enterprise security.** Stronger identity for agents and workloads: proof-of-possession tokens, workload identity federation, token exchange and enterprise-managed authorization.
- **Better primitives.** The shape of tool call results, progressive discovery of tools, and annotations on primitives.
- **SDK developer experience.** A defined contract for extensions, and an experiment with generated SDK artefacts.

The same page records what the 2026-07-28 release already delivered: the end of sessions and the `initialize` handshake, `server/discover`, cacheable lists, Tasks as an official extension, multi round-trip requests, Client ID Metadata Documents as the preferred way to register a client, and a stable Enterprise-Managed Authorization extension.

A sensible way to plan, which is advice and not part of any specification: build on what is active and stable, treat a Beta extension as something that will probably change, and treat a roadmap item as a maybe. Then put tests around your own behaviour, as in Module 7, so that a new SDK release tells you quickly what moved.

### Independent evidence: security

Security researchers have studied MCP since 2025. Three sources follow, with what each reports and what limits it.

| Source | What it reports | Limits |
| --- | --- | --- |
| Simon Willison, "The lethal trifecta for AI agents" (16 June 2025) | An agent that can read your private data, is exposed to untrusted content and can communicate externally can be tricked into sending the data out. MCP makes it easy to mix tools from different sources. He lists real incidents, among them Microsoft 365 Copilot, GitHub's official MCP server and GitLab Duo. He distrusts products that claim to catch most attacks ("95%" is a failing grade for web security) and advises avoiding the combination | An essay built on reported incidents, not a measurement |
| Elastic Security Labs, "MCP tools: attack vectors and defense recommendations" (19 September 2025) | A catalogue: classic code vulnerabilities, tool poisoning (hidden instructions in descriptions or parameters), rug pulls (a tool changes after approval), name collisions, poisoned data that makes an agent fetch private data, and one malicious tool steering others. It cites CVE-2025-6514 (mcp-remote), CVE-2025-49596 (MCP Inspector) and an Equixly study of March 2025 in which 43% of the server implementations tested had command injection and 30% allowed unrestricted URL fetching | The two percentages are quoted second hand from one study of the servers it tested. The authors call their detection demo not production-ready |
| Jamshidi and others, "Semantic Attacks on Tool-Augmented LLMs" (arXiv 2512.06556, December 2025, revised May 2026) | Formalises tool poisoning, shadowing and rug pulls. With baseline settings, manipulated tool descriptions led to unsafe tool calls in up to 36% of trials. A layered defence (integrity checks on descriptions, vetting by a second model, runtime guardrails) cut that to 15% and blocked 74% | One preprint, with particular models and prompts. The numbers will move as models change |

Reading across them:

- Most of the attack surface is text that reaches the model: tool descriptions, tool results and data that a tool fetches. A correct JSON-RPC message can still carry an instruction. That is why Module 10 treats descriptions and results as untrusted input.
- MCP does not create the lethal trifecta, but it makes the trifecta easy to assemble: one host, three servers and the model in the middle. Count the trifecta per session, not per server.
- Detection helps and does not finish the job. Willison's objection to "95%" and the preprint's 74% block rate point the same way: design so that a missed attack cannot do much. That means least privilege, human approval for consequential actions, and no "always allow".
- A rug pull is a supply-chain problem. Pin server versions, and review a server again when its descriptions change.
- Server bugs are ordinary bugs. Command injection and unrestricted fetches are what any code that shells out or fetches URLs can get wrong, so the tests from Module 7 and the audit from Module 10 apply.

### Independent evidence: cost and usefulness

The loudest criticism of MCP in 2026 was about cost and about whether a command line does the job better. Two sources are worth reading side by side.

Niels Rogge's community post on Hugging Face's blog (22 March 2026) summarises an online debate. According to the debate, command-line tools use fewer tokens, because they do not load full tool definitions, and they compose, because you can pipe one into another. MCP is better for permissions and sandboxing, for working across many hosts without custom glue, and for remote and enterprise use. The post repeats reports of 70,000 to 90,000 tokens per task, and of up to 72% of the context window used before the user's first message. Those are claims from the debate, not measurements by the author.

Stefan Judis at Checkly measured one case (30 July 2026). He gave the same browser task to two fresh Claude Code sessions, one using the Playwright MCP server and one using only the Playwright command line tool and its skill, and ran each three times. The MCP sessions ended at about 48,000 to 50,000 tokens of context and the command line sessions at about 45,000 to 48,000. His conclusion was that there is no big difference these days. He credits two changes: hosts now defer loading MCP tool definitions, and the Playwright server writes page snapshots to disk and returns links instead of inlining them. He also notes that the command line tool calls the MCP tools underneath, so the test compares two front doors to the same thing, and he warns that advice about token use goes stale within months.

Here is my reading, which is a judgement and not a finding. The cost problem was real for servers that put dozens of tool definitions in front of the model at the start, and hosts have since changed how they load them (Module 11 covers tool search). What your own server costs still depends on your design: the size of your results and the clarity of your descriptions. Measure it with a harness like Module 11's, and distrust both camps' round numbers.

### Independent evidence: adoption

The adoption numbers you will meet most often come from the foundation that hosts MCP, so they are official figures and not independent ones.

| Figure | Source and date | How far to trust it |
| --- | --- | --- |
| Over 5 billion MCP SDK downloads, 4.5 billion of them in the past year | AAIF one-year post, December 2026 | Self-reported. Downloads count installs, which include automated builds and reinstalls, not use |
| 89% of respondents to a member survey use or are evaluating MCP, and 51% run agentic AI in production at scale | The same post, from the 2026 AAIF Member Pulse Survey | A survey of the foundation's own members is not a random sample |
| ChatGPT's MCP tool calls were 98 times their January 2026 level by August. Resend passed one million tool calls in a month. Railway's daily MCP users grew more than 500% from July to August | AAIF post, 1 September 2026, citing posts by those companies | Usage counts are better evidence than downloads, but the examples were picked by the foundation |

Do not compare these with the 97 million monthly SDK downloads that the December 2025 announcement quoted. That figure was monthly, and these are cumulative. The honest summary is that every source agrees MCP is widely used and growing, and none of them can tell you how much of the use is serious.

### MCP and its neighbours

MCP did not appear in an empty field. These are the nearby tools, and how each relates to it.

| Neighbour | What it is | How it relates to MCP | Reach for it when |
| --- | --- | --- | --- |
| Function calling | A model API feature. You send tool definitions with the prompt, and the model replies with calls that your code runs | It sits beside MCP. A client turns server tools into function definitions and runs the calls, as the Module 8 loop does | One app, few tools, and you control both ends |
| Command line tools | Programs the agent runs in a shell, such as git or a test runner | A different front door to the same work. See the cost section above | Local development with tools the model already knows, where you can contain what it may run |
| Agent Skills | Folders of instructions (a `SKILL.md` and reference files) that teach an agent how to do a task. Also an AAIF project | Skills carry know-how and MCP carries connections. The MCP documentation ships skills for building servers, and the Skills over MCP extension distributes skills through servers | The gap is procedure, not access |
| A2A | A protocol for independent, often opaque agents to work together as peers. Agent Cards describe what an agent can do, and tasks can be long and stateful. Also an AAIF project | The A2A project's summary: "We recommend MCP for tools and A2A for agents." Each agent uses MCP inside to reach its own tools | Agents from different teams or vendors must hand work to each other |
| Code execution with MCP | The agent writes code that calls servers, instead of calling each tool in the conversation (Module 11) | A way of using MCP that keeps intermediate data out of the context | Many tools or large intermediate results, and you can sandbox the code |

One analogy, from a Cisco engineer (29 January 2026): MCP works at the level of individual tools, like a layer 2 network, and A2A works between agents, whose cards summarise what the agent can do without listing its tools, like a routing boundary. The author says the comparison may not be a perfect match, and that MCP's limits as the number of tools grows will remain. The boundary is also not fixed: the MCP Tasks extension covers long-running work, which A2A covers too, and both specifications are still moving.

MCP is probably the wrong choice when:

- the tool lives inside one program and only one host will ever call it, because a plain function call is simpler;
- the work is a deterministic pipeline in which no model chooses the steps;
- a command line tool that the model already uses well does the job and you can contain what it may run;
- you cannot make the access combination safe (the lethal trifecta), because an MCP server would only make the combination easier to build.

It earns its complexity when several hosts or users need the same capability, when a boundary for sign-in and auditing matters, when you offer a service to many applications, or when tools are shared across teams.

### Keeping up without chasing hype

A routine that fits a six-month cycle:

- After each release (March and September), read the changelog's key changes and its Deprecated and Removed headings, then read the migration guidance.
- Run your tests against the Tier 1 SDK betas that appear about six weeks before a release.
- Check the roadmap's last-updated date, the stage of any extension you use, and the client matrix.
- Re-measure your server's context cost. Advice about tokens goes stale within months.

A short test for any claim you read: What date is it, and which specification version does it describe (the 2026-07-28 change made many 2025 posts out of date)? Did the author measure something or repeat it? Who gains from the number? Is the limit stated?

### Lab 12: Make the notebook server ready to publish

In Lab 7 you ran the notebook server with `uv run server.py`. To give it to someone else, three things have to be true: it installs as a package with a command name, the registry can find and verify it, and every file that states its name or version agrees. You will package the server, write its registry entry, and write a script that checks the agreement. You need uv, Python 3.11 or newer (the check reads `pyproject.toml` with `tomllib`) and the `server.py` from Lab 7. Nothing here uploads anything.

**Step 1: Lay out the project.** Create this layout. The schema file arrives in Step 3.

```text
notebook-mcp/
  pyproject.toml
  README.md
  server.json
  server.schema.json
  check_release.py
  check_wheel.py
  try_installed.py
  src/
    notebook_mcp/
      __init__.py
      server.py
```

Copy your Lab 7 `server.py` to `src/notebook_mcp/server.py`. At the bottom, replace the `if __name__ == "__main__":` block with a `main` function that the package can name as its command:

```python
def main() -> None:
    """The command that clients run: it speaks MCP over stdin and stdout."""
    mcp.run()


if __name__ == "__main__":
    main()
```

Put one line in `src/notebook_mcp/__init__.py`:

```text
"""A small MCP server that keeps notes in a SQLite file."""
```

**Step 2: Describe the package.** Write `pyproject.toml` and `README.md`.

```toml
[project]
name = "notebook-mcp"
version = "0.1.0"
description = "An MCP server that keeps short notes in a local SQLite file."
readme = "README.md"
requires-python = ">=3.10"
dependencies = ["fastmcp>=4.2.11,<5"]

[project.scripts]
notebook-mcp = "notebook_fastmcp:main"

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"
```

```text
# Notebook MCP server

Keeps short notes in a local SQLite file. Tools: `add_note`, `search_notes`, `delete_note`, `export_notes`.
Resource: `notes://{note_id}`. Prompt: `weekly_review`.

Run it with `uvx notebook-mcp`. Set `NOTEBOOK_DB` to the path of the SQLite file that should hold the notes. Without it, the notes live in memory and disappear when the server stops.

<!-- mcp-name: io.github.your-github-username/notebook -->
```

Three lines of `pyproject.toml` carry the weight. `readme` makes the README the package's description on PyPI. `[project.scripts]` creates a command named `notebook-mcp` that calls `main`, so `uvx notebook-mcp` works. `fastmcp>=4.2.11,<5` accepts FastMCP 4.x and prevents an incompatible future major version. The last line of the README is the ownership proof. It is an HTML comment, so readers do not see it, but it travels with the package description. Replace `your-github-username` with your own GitHub login if you plan to publish for real.

**Step 3: Write the registry entry and fetch the schema.** Write `server.json`.

```json
{
  "$schema": "https://static.modelcontextprotocol.io/schemas/2025-12-11/server.schema.json",
  "name": "io.github.your-github-username/notebook",
  "title": "Notebook",
  "description": "Keep short notes in a local SQLite file: add, search, export and delete.",
  "version": "0.1.0",
  "packages": [
    {
      "registryType": "pypi",
      "identifier": "notebook-mcp",
      "version": "0.1.0",
      "runtimeHint": "uvx",
      "transport": {
        "type": "stdio"
      },
      "environmentVariables": [
        {
          "name": "NOTEBOOK_DB",
          "description": "Path of the SQLite file that stores the notes. Without it, notes are kept in memory only.",
          "isRequired": true,
          "format": "string"
        }
      ]
    }
  ]
}
```

`name` is the namespace and the server name. `packages` says where the code is (PyPI), how to run it (`uvx`) and how it talks (stdio). `NOTEBOOK_DB` is marked required because the Module 7 server falls back to an in-memory database without it, and a registry entry should not hide that. Now save the schema that `$schema` names as `server.schema.json` next to it. If the download fails, take `docs/reference/server-json/draft/server.schema.json` from the registry's repository on GitHub (modelcontextprotocol/registry). That draft file is the one I used.

**Step 4: Write the check and run it.** The script reads the four files and reports every problem it finds. It uses `jsonschema`, which the `mcp` package already installs.

```text
"""Check that this server is ready for the MCP Registry. Run it from the project folder."""
import json
import re
import sys
import tomllib
from pathlib import Path

from jsonschema.validators import validator_for

ROOT = Path(__file__).parent


def problems() -> list[str]:
    found: list[str] = []
    project = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]
    server = json.loads((ROOT / "server.json").read_text())
    schema = json.loads((ROOT / "server.schema.json").read_text())
    readme = (ROOT / "README.md").read_text()
    code = (ROOT / "src" / "notebook_mcp" / "server.py").read_text()

    # 1. The file matches the official schema.
    validator = validator_for(schema)(schema)
    for error in sorted(validator.iter_errors(server), key=lambda e: list(e.path)):
        where = "/".join(str(part) for part in error.path) or "(top level)"
        found.append(f"server.json {where}: {error.message}")

    # 2. It points at the package you actually build.
    package = (server.get("packages") or [{}])[0]
    if package.get("identifier") != project["name"]:
        found.append(f"server.json package {package.get('identifier')!r} is not the PyPI name {project['name']!r}")

    # 3. Every place that states a version states the same one.
    declared = re.search(r'FastMCP\([^)]*version="([^"]+)"', code)
    versions = {
        "pyproject.toml": project["version"],
        "server.json": server.get("version"),
        "server.json package": package.get("version"),
        "FastMCP(version=...)": declared.group(1) if declared else None,
    }
    if len(set(versions.values())) != 1:
        found.append(f"versions disagree: {versions}")

    # 4. PyPI will show the README, and the registry reads the ownership line from it.
    if project.get("readme") != "README.md":
        found.append("pyproject.toml must set readme = 'README.md', because the registry reads the ownership line from it")
    marker = re.search(r"mcp-name:\s*(\S+?)(?:\s|-->|$)", readme)
    if marker is None:
        found.append("README.md has no 'mcp-name: <server name>' line, so the registry cannot verify ownership")
    elif marker.group(1) != server.get("name"):
        found.append(f"README mcp-name {marker.group(1)!r} does not match server.json name {server.get('name')!r}")
    return found


if __name__ == "__main__":
    issues = problems()
    for issue in issues:
        print("PROBLEM:", issue)
    if not issues:
        print("OK: server.json is valid and consistent with pyproject.toml, the code and the README.")
    sys.exit(1 if issues else 0)
```

```bash
uv run python check_release.py
```

```text
OK: server.json is valid and consistent with pyproject.toml, the code and the README.
```

The first run also prints uv's setup lines. The script makes four checks: the file matches the schema, the package it names is the one you build, the version is the same in `pyproject.toml`, `server.json`, its package entry and `FastMCP(... version=...)`, and the README carries an ownership line that matches the name. The exit status is 0 when all pass and 1 otherwise, so you can run it in CI before every release.

**Step 5: Build the package and look inside it.**

```text
"""Look inside a built wheel: its files, its command, and the ownership line the registry will read."""
import re
import sys
import zipfile

with zipfile.ZipFile(sys.argv[1]) as wheel:
    names = wheel.namelist()
    print("\n".join(names))
    print(wheel.read(next(n for n in names if n.endswith("entry_points.txt"))).decode().strip())
    description = wheel.read(next(n for n in names if n.endswith("METADATA"))).decode()
    print(re.findall(r"mcp-name:\s*\S+", description))
```

```bash
uv build
uv run python check_wheel.py dist/notebook_mcp-0.1.0-py3-none-any.whl
```

```text
Building source distribution...
Building wheel from source distribution...
Successfully built dist/notebook_mcp-0.1.0.tar.gz
Successfully built dist/notebook_mcp-0.1.0-py3-none-any.whl
notebook_mcp/__init__.py
notebook_mcp/server.py
notebook_mcp-0.1.0.dist-info/METADATA
notebook_mcp-0.1.0.dist-info/WHEEL
notebook_mcp-0.1.0.dist-info/entry_points.txt
notebook_mcp-0.1.0.dist-info/RECORD
[console_scripts]
notebook-mcp = notebook_fastmcp:main
['mcp-name: io.github.your-github-username/notebook']
```

**Step 6: Run what you built, the way a client would.** First start the built package once from a terminal, so that uvx downloads its dependencies. It prints one line and then waits for a client, so stop it with Ctrl+C. (If you pipe empty input to it, it also prints `database closed` and exits.)

```text
uvx --from dist/notebook_mcp-0.1.0-py3-none-any.whl notebook-mcp
```

```text
database ready at :memory:
```

Then run `try_installed.py`. It starts the same command with the SDK's stdio client, sets `NOTEBOOK_DB` to a temporary file, lists the tools and adds a note.

```text
"""Run the built wheel the way a client would, with uvx, and talk to it over stdio."""
import sys
import tempfile
from pathlib import Path

import anyio

from fastmcp import Client
from fastmcp.client.transports import StdioTransport


async def main(wheel: str) -> None:
    with tempfile.TemporaryDirectory() as folder:
        database = Path(folder) / "notes.db"
        server = StdioTransport(
            command="uvx",
            args=["--from", str(Path(wheel).resolve()), "notebook-mcp"],
            env={"NOTEBOOK_DB": str(database)},
        )
        async with Client(server) as client:
            tools = await client.list_tools()
            print("tools:", [tool.name for tool in tools])
            result = await client.call_tool("add_note", {"text": "installed from the wheel"})
            print("add_note ->", result.content[0].text)
        print("database file created:", database.exists())


anyio.run(main, sys.argv[1])
```

```bash
uv run python try_installed.py dist/notebook_mcp-0.1.0-py3-none-any.whl
```

```text
database ready at /tmp/tmpk4or0qfm/notes.db
tools: ['add_note', 'search_notes', 'delete_note', 'export_notes']
added note 1
add_note -> {
  "id": 1,
  "text": "installed from the wheel",
  "tags": []
}
database closed
database file created: True
```

Your temporary path will differ. The server's own log lines (`database ready`, `added note 1`, `database closed`) come from its standard error, which the client passes through to your terminal.

**Step 7: Read the publishing steps. Do not run them yet.** For a real release the order is: put your own GitHub login where `your-github-username` appears (in `server.json` and in the README), upload the package to PyPI, then publish the entry.

```bash
uv build
uv publish
mcp-publisher login github
mcp-publisher validate
mcp-publisher publish
```

`uv publish` needs a PyPI account and token, and PyPI does not accept the same version twice, so bump the version everywhere before you publish again. `mcp-publisher login github` opens a browser. `mcp-publisher publish` validates the file, then the registry looks for the `mcp-name` line in your package description and checks your namespace. To retire a version later, run `mcp-publisher status --status deprecated --message "Please upgrade" io.github.your-github-username/notebook 0.1.0`. When you have the publisher installed, run `validate` on your file and compare its answers with the four experiments below. I could not run it here, so I cannot show its output.

**Experiment 1:** In `server.json`, make the description longer than 100 characters, for example `Keep short notes in a local SQLite file on your own machine, with tools to add, search, export and delete them, and a prompt for a weekly review.` Run the check, then restore the file.

```text
PROBLEM: server.json description: 'Keep short notes in a local SQLite file on your own machine, with tools to add, search, export and delete them, and a prompt for a weekly review.' is too long
```

**Experiment 2:** In `README.md`, change `notebook` to `notes` in the ownership line. Run the check, then restore the file.

```text
PROBLEM: README mcp-name 'io.github.your-github-username/notes' does not match server.json name 'io.github.your-github-username/notebook'
```

**Experiment 3:** In `pyproject.toml`, change `version` to `0.2.0` and change nothing else. Run the check, then restore the file.

```text
PROBLEM: versions disagree: {'pyproject.toml': '0.2.0', 'server.json': '0.1.0', 'server.json package': '0.1.0', 'FastMCP(version=...)': '0.1.0'}
```

**Experiment 4:** In `server.json`, change `name` to just `notebook`. Run the check, then restore the file.

```text
PROBLEM: server.json name: 'notebook' does not match '^[a-zA-Z0-9.-]+/[a-zA-Z0-9._-]+$'
PROBLEM: README mcp-name 'io.github.your-github-username/notebook' does not match server.json name 'notebook'
```

Each failing run exits with status 1, and the clean run exits with 0.

**Read the output against the module.**

- Experiments 1 and 4 are caught by the schema, which is the same file the registry validates against. Experiments 2 and 3 pass the schema, because they break a rule across files, and no schema can express that. That is why the script has a second set of checks.
- Experiment 4 produced two lines for one mistake, because the name that the README points at no longer matched. Fix the first problem and rerun before you reason about the second.
- The ownership line has to survive the build. `check_wheel.py` printed it from the package description inside the wheel, which is what PyPI shows to the registry.
- The server falls back to an in-memory database when `NOTEBOOK_DB` is unset, as the Step 6 output shows. In a registry entry that would be a silent data loss, so the entry marks the variable as required and the README says what happens without it.
- In my sandbox, running `try_installed.py` before the terminal run of Step 6 failed, and the traceback ended in `MCPError: Connection closed`. The cause was printed at the top, by the server process on its standard error: `error: Failed to fetch: https://pypi.org/simple/mcp/` with `invalid peer certificate: UnknownIssuer`. The SDK starts a server with only a short list of environment variables (on Linux and macOS HOME, LOGNAME, PATH, SHELL, TERM and USER; on Windows APPDATA, HOMEDRIVE, HOMEPATH, LOCALAPPDATA, PATH, PATHEXT, PROCESSOR_ARCHITECTURE, SYSTEMDRIVE, SYSTEMROOT, TEMP, USERNAME and USERPROFILE; plus whatever you put in `env`), and my sandbox's proxy settings were not among them, so uvx could not reach PyPI. On an ordinary connection the first run works anyway. The lesson holds everywhere: a server sees the variables you list, not your terminal's, so "works in my terminal, fails in the client" is usually an environment difference, and the first place to look is the server's own error output.

**What this lab does not show.**

- It does not upload to PyPI, sign in, run `mcp-publisher`, call the registry's API or create a registry entry. The publisher's commands are described from the registry's reference.
- The schema URL named in `$schema` returned HTTP 403 from my environment, so the checks use the draft schema from the registry's repository. For this file the two should agree. The draft differs from the 2025-12-11 version in accepting remote URLs that start with a template variable, which this file does not use.
- The script checks the agreement rules I chose. It is not the registry's validator, which also applies rules that the schema cannot, such as the ones `mcp-publisher validate` is documented to run.
- Only the PyPI route was built. An npm package, an MCPB bundle and a remote server entry have different ownership proofs and are described above, not built.
- It ran on Linux. The commands are the same on Windows, except that you may write paths with backslashes there.

### Check yourself

1. A proposal for a new protocol feature has a sponsor and is being discussed in its pull request. What status does it have, what must exist before it can become final, and by when must it be final to ship in a release?
1. Sampling was deprecated in the 2026-07-28 release. Can it disappear in the 2027-03-30 release? Why or why not?
1. What does an entry in the official registry prove, and what does it not prove? Name two other things the registry does not do.
1. Your `server.json` name is `io.github.sam/notes`, and your README ends with `<!-- mcp-name: io.github.sam/notes. -->`. What does `check_release.py` report, and why is that a real problem and not a style point?
1. What does it mean that extensions are opt-in, and where is the opt-in written down?
1. Elastic reports that 43% of the server implementations in one study had command injection. Give two reasons not to read that as "43% of MCP servers are vulnerable".
1. Checkly measured about 48,000 to 50,000 tokens with an MCP server and 45,000 to 48,000 with a command line tool on one browser task. What can you conclude, and what can you not?
1. Three agents from three companies must hand a long job to one another over several hours. Which protocol is aimed at that, and where would MCP still appear?

Answers (cover them while you work):

1. Draft. Before it can be final, the specification text, a reference implementation and any required conformance tests must exist, and the pull request must be merged (accepted comes first, after the Core Maintainers' decision). To ship in a release it must be final and merged by the soft freeze, 2.5 months before the release. The date does not move for unfinished proposals.
1. No. The minimum deprecation window is twelve months, so the earliest removal is the first specification revision released on or after 28 July 2027. Only an active security risk can shorten the window, with Core Maintainer approval, and never below ninety days. Deprecated means: start nothing new on it and plan a migration.
1. It proves that the publisher controls the namespace (a GitHub account or a domain) and, through the ownership line, the package. It does not prove the code is safe. The registry also does not scan code, does not host code, does not accept private servers, and is not meant to be queried directly by host applications.
1. A PROBLEM line saying that the README's name `io.github.sam/notes.` does not match `io.github.sam/notes`. The period is part of the string, so the ownership proof names a different server, and the registry compares that name with the one in `server.json` when it verifies the package.
1. A client or server uses an extension only when both sides declare it in the `extensions` map of their capabilities (the client's per request, and the server's in its `server/discover` answer). A side that does not support it keeps working without it.
1. It is quoted second hand from one study from March 2025, it covers the implementations that study tested and not all servers, and it measures ordinary coding mistakes in the servers of that time, not a property of the protocol. Numbers like this also age.
1. On that task, with Claude Code in mid-2026, the two cost about the same, so the claim that MCP always costs far more does not hold there. The author credits deferred tool loading and links instead of inlined snapshots. You cannot conclude the same for a server with dozens of tools or large results, or for other hosts, and the command line tool calls the MCP tools underneath. Measure your own server.
1. A2A, which is aimed at independent agents working as peers on long-running, stateful tasks. Each agent would still use MCP inside to reach its own tools and data. The A2A project's own advice is MCP for tools and A2A for agents. The MCP Tasks extension reaches into similar territory, so check both specifications.

Sources: the MCP documentation pages [SEP guidelines](https://modelcontextprotocol.io/community/sep-guidelines), [release cycle](https://modelcontextprotocol.io/community/release-cycle), [feature lifecycle](https://modelcontextprotocol.io/community/feature-lifecycle), [SDK tiers](https://modelcontextprotocol.io/community/sdk-tiers), [extensions overview](https://modelcontextprotocol.io/extensions/overview), [MCP Apps](https://modelcontextprotocol.io/extensions/apps/overview), [client support matrix](https://modelcontextprotocol.io/extensions/client-matrix), [Server Card working group charter](https://modelcontextprotocol.io/community/working-groups/server-card) and [roadmap](https://modelcontextprotocol.io/development/roadmap); the MCP blog post [A More Predictable Release Cycle for MCP](https://blog.modelcontextprotocol.io/posts/mcp-release-cycle/) (11 November 2026); the registry's [About](https://modelcontextprotocol.io/registry/about) and [Package types](https://modelcontextprotocol.io/registry/package-types) pages and its [publisher command reference](https://github.com/modelcontextprotocol/registry/blob/main/docs/reference/cli/commands.md); the foundation's posts [AAIF turns one](https://aaif.io/blog/aaif-turns-one-the-people-building-the-internet-of-agents) and [MCP usage surged as the protocol went stateless](https://aaif.io/blog/mcp-usage-surged-as-the-protocol-went-stateless); and the independent sources Simon Willison's [The lethal trifecta for AI agents](https://simonwillison.net/2025/Jun/16/the-lethal-trifecta/), Elastic Security Labs' [MCP tools: attack vectors and defense recommendations](https://www.elastic.co/security-labs/mcp-tools-attack-defense-recommendations), [Semantic Attacks on Tool-Augmented LLMs](https://arxiv.org/abs/2512.06556) (arXiv), Niels Rogge's [On CLIs vs. MCP](https://huggingface.co/blog/nielsr/mcp-vs-cli), Stefan Judis's [CLIs are more token-efficient than MCP. Or are they?](https://www.checklyhq.com/blog/mcp-vs-cli-token-efficiency/) (Checkly), Rob Barton's [MCP and A2A: a network engineer's mental model for agentic AI](https://blogs.cisco.com/ai/mcp-and-a2a-a-network-engineers-mental-model-for-agentic-ai) (Cisco), and the A2A project's [A2A and MCP](https://a2aproject.github.io/A2A/topics/a2a-and-mcp). Pages in the specification repository were read from a clone dated 8 December 2026, so check the live pages, because stages and dates change. Run for this module: the release check (clean run and four experiments), `uv build`, the wheel inspection, and the built wheel started with uvx and driven by the SDK's stdio client, on FastMCP 4.2.11 (MCP SDK 2.3.0), uv 0.11.32 and Python 3.13. Not run: `mcp-publisher` (init, login, validate, publish, status), the upload to PyPI, any call to the registry's API, and a build of an npm, MCPB or remote-server entry. Those are described from the registry's documentation. The independent sources were read as published and not re-measured, and their numbers are given with the limits their authors state or that apply.

---

**Runnable code and tests:** [`examples/`](examples/).

[Previous: Module 11 — Designing servers that agents use well](../11-agent-centered-server-design/) · [Next: Module 13 — Capstone, build and ship Deadline Desk](../13-deadline-desk-capstone/)
