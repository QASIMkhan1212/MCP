# Module 3: Server features: tools, resources and prompts

*MCP Python SDK 2.x edition · Module 3 of 13*

A server offers three kinds of things to an AI application: tools, resources and prompts. On the wire they look alike, since each has a list call and a use call. What differs is who is in control of them: the model, the application or the user. Getting that choice right is most of the design work in an MCP server.

### Goals

By the end of this module you can:

- choose between a tool, a resource and a prompt by asking who controls the capability;
- read a tool definition and explain every field in it;
- tell a protocol error from a tool execution error, and know which one to produce;
- build resources and resource templates, and keep file-serving resources safe;
- write prompts with arguments and multi-message output;
- explain completion, pagination, caching hints and change notifications;
- build and probe a bookshop server that uses all of it (Lab 3).

### Who is in control?

![tools, resources and prompts · 3 controllers](../../docs/assets/image5.png)

Each feature has one natural controller: the model calls tools, the application loads resources, and the user picks prompts. The table below shows what each one looks like in practice.

| Question | Tools | Resources | Prompts |
| --- | --- | --- | --- |
| Controlled by | The model | The application | The user |
| What it is | A function the model can call to compute or to act | Data the application can load as context, addressed by a URI | A message template the user picks, with arguments |
| Typical surface | The model calls it mid-conversation, usually after the user approves | A file picker, an attachment list, or automatic context loading | A slash command or a menu entry |
| Side effects | Allowed, with a human in the loop | None: read only | None: it only produces messages |
| Wire calls | `tools/list`, `tools/call` | `resources/list`, `resources/templates/list`, `resources/read` | `prompts/list`, `prompts/get` |
| In Lab 3 | `search_books`, `create_basket` | `books://BK-001`, `catalog://stats` | `recommend`, `book_club` |

The specification calls this the user interaction model of each primitive, and says plainly that the protocol does not enforce it: a host may show any primitive in any way. Treat the control row as design intent. When you add a capability, ask three questions. Should the AI decide to use it on its own? Make it a tool. Should the application load it as background context? Make it a resource. Should a person trigger it on purpose from a menu? Make it a prompt. Hosts also differ in which primitives they show to users, so check what your target host supports before you rely on resources or prompts. Module 6 looks at Claude Code.

### Tools

A tool is a function the model can call. The model reads the tool's name, description and input schema, decides when it is useful, and fills in the arguments. The host runs the call against your server and gives the result back to the model.

**What a tool definition looks like.** This is `get_book` from the lab, as `tools/list` returns it. It is abridged: your own output also has Pydantic-generated `title` keys inside each schema.

```json
{
  "name": "get_book",
  "title": "Get one book",
  "description": "Fetch one book by its SKU, for example BK-001.",
  "inputSchema": {
    "type": "object",
    "properties": {"sku": {"type": "string"}},
    "required": ["sku"]
  },
  "outputSchema": {
    "type": "object",
    "properties": {
      "sku": {"type": "string"},
      "title": {"type": "string"},
      "author": {"type": "string"},
      "genre": {"type": "string", "enum": ["sci-fi", "fantasy", "mystery"]},
      "price": {"type": "number", "description": "Price in US dollars."}
    },
    "required": ["sku", "title", "author", "genre", "price"]
  },
  "annotations": {"readOnlyHint": true, "openWorldHint": false}
}
```

In Python you never write that JSON. The SDK builds it from your function: the name from the function name, the description from the docstring, `inputSchema` from the parameter type hints, and `outputSchema` from the return annotation.

| Field | Required | Purpose |
| --- | --- | --- |
| `name` | Yes | The identifier used in `tools/call`. For programs |
| `title` | No | A display name for people |
| `description` | No | Text the model reads to decide when and how to use the tool. Always write one |
| `inputSchema` | Yes | JSON Schema for the arguments. It must be an object schema, never null |
| `outputSchema` | No | JSON Schema for the `structuredContent` the tool returns |
| `annotations` | No | Behavior hints, described below |
| `icons` | No | Icons for user interfaces |

Schemas follow JSON Schema 2020-12 unless a `$schema` key says otherwise. A tool with no parameters should use `{"type": "object", "additionalProperties": false}`. Properties may carry an `x-mcp-header` annotation that copies a value into an HTTP header, which Module 5 covers.

Names should be 1 to 128 characters long, case-sensitive, and use only letters, digits, underscore, hyphen and dot. They should be unique within one server. A host that merges tools from several servers has to handle collisions itself, for example by adding a prefix; a server's self-reported name is not unique and must not be relied on for that.

**Annotations.** These four hints describe how a tool behaves. A host can use them to decide, for example, whether to ask before running it. The defaults are pessimistic, which is why Lab 3 states them explicitly.

| Hint | Meaning | Default |
| --- | --- | --- |
| `readOnlyHint` | The tool does not modify its environment | `false` |
| `destructiveHint` | The tool may make destructive updates. Meaningful only when not read-only | `true` |
| `idempotentHint` | Repeating the call with the same arguments has no further effect. Meaningful only when not read-only | `false` |
| `openWorldHint` | The tool may touch an open world of external things, such as the web, rather than a closed domain | `true` |

All of them are hints, not guarantees. The spec says clients must treat annotations as untrusted unless they come from a trusted server, so never use them as a security control.

**Calling a tool and reading the result.** A call is a `tools/call` request with the tool's `name` and an `arguments` object. The result has three parts that matter:

| Field | Read by | What it holds |
| --- | --- | --- |
| `content` | The model | A list of blocks: `text`, `image`, `audio`, `resource_link` (a pointer to a resource) or `resource` (a resource embedded in full). Any block can carry annotations such as `audience`, `priority` and `lastModified` |
| `structuredContent` | The application | Any JSON value matching the tool's `outputSchema`. Servers must conform to the schema and clients should validate |
| `isError` | Both | `true` when the tool ran and failed |

For backwards compatibility, a tool that returns `structuredContent` should also put the same data in a text block, which is why the lab results show it twice. `structuredContent` has nothing to do with the structured-output feature of language models; it is just the server's typed result. In the Python SDK, a Pydantic model, dataclass or `dict[str, ...]` return type becomes the output schema directly, while scalars and lists are wrapped as `{"result": ...}`. You will see that wrapper for `search_books`.

A tool call can also answer with `resultType: "input_required"` when the server needs something from the user first. Module 4 covers that.

**Two kinds of errors.** Tools can fail in two different ways, and the difference matters because only one of them reaches the model.

|  | Protocol error | Tool execution error |
| --- | --- | --- |
| Shape | A JSON-RPC `error` object. There is no result | A normal result with `isError: true` and the message in `content` |
| Means | The request itself is wrong, or the server broke | The tool ran and could not do the job |
| Spec examples | Unknown tool, malformed request, server error | Upstream API failure, invalid input value, broken business rule |
| Who can act on it | The host or client developer | The model, which reads the message and tries again |

A test from the Python SDK docs helps: could a smarter model have avoided this failure? If yes, return a tool execution error that says what to change, such as `No book with SKU 'BK-999'. Use search_books to find a valid SKU.` If no, it is a protocol error. Clients should hand tool execution errors to the model, and may hand it protocol errors too, though those rarely lead to recovery.

This is what mcp 2.3.0 actually returned over raw stdio for each situation (Lab 3 and its experiments):

| Situation | Result |
| --- | --- |
| Tool raises `ToolError("...")` | Result, `isError: true`, text `Error executing tool get_book: No book with SKU ...` |
| An argument breaks the schema (`limit` of 999) | Result, `isError: true`, a validation message naming the field |
| A required argument is missing | Result, `isError: true`, `Field required` |
| An unexpected exception inside the tool | Result, `isError: true`, text is only `Error executing tool broken_lookup`. The traceback stays in the server log |
| The function returns the text `Error: no book BK-999` | Result with `isError: false`. It looks like success |
| An unknown tool name | Result, `isError: true`, text `Unknown tool: no_such_tool` |

Two lessons. First, raise the error and never return error text, because a returned string is reported as success. The SDK also keeps exception details from the model on purpose, since a KeyError or a database message can reveal how your server works. Second, the last row differs from the spec: its tools page shows an unknown tool as a protocol error with code `-32602`, while this SDK version reports it as a tool error. A robust client handles both.

**State without sessions: handles.** MCP has no protocol session, so a server cannot remember a conversation between two calls. When tools need continuity, such as a basket, an open browser tab or a database transaction, the spec's guidance is an explicit handle. One tool creates the thing and returns an identifier, and later tools take that identifier as an argument. The model carries it forward. Lab 3 does this with `create_basket` and `add_to_basket`. Design handles with care:

- Authorization: a handle is a name, not a permission. On authenticated servers, check the caller's rights against it on every call. On unauthenticated servers, make it unguessable, for example a UUIDv4, and give it a limited lifetime.
- Opacity: do not encode internal structure in it, which invites parsing and guessing.
- Lifetime: state the retention policy in the creation tool's description, such as baskets expire after 24 hours of inactivity, so the model can see it.
- Expiry: a call with an unknown or expired handle should return a tool execution error that says so, so the model can create a new one.

The lab keeps baskets in a Python dictionary, so a second server process does not know them (experiment 4). That is fine for a lab. Behind a load balancer, baskets belong in a shared store such as a database.

**Listing rules.** `tools/list` supports pagination and caching (see the utilities below). The list may be empty and may change over time, but it must not differ per connection or as a side effect of other requests. It may differ by authorization, because credentials travel with every request. Return tools in a stable order, which helps client caches and helps model providers reuse their prompt caches.

**Human in the loop.** The spec says there should always be a human able to deny a tool call. Hosts should show which tools are exposed, show a clear indicator when one runs, and ask for confirmation on sensitive operations. On the server side the spec requires you to validate every input, enforce access control, rate-limit calls and sanitize outputs. Module 10 returns to why.

### Resources

A resource is a piece of data addressed by a URI. Where a tool is something the model does, a resource is something the application reads and puts in front of the model as context: a file, a database schema, a record, a log. The application decides what to load, for example through a picker the user clicks, a search box, or its own heuristics.

**Fixed resources and templates.** A server lists fixed resources with `resources/list`. A resource template is a URI pattern with placeholders, written in [RFC 6570](https://datatracker.ietf.org/doc/html/rfc6570) syntax, that stands for many resources. Clients discover templates with `resources/templates/list`, fill in the placeholders and read a concrete URI. In the lab, `catalog://stats` is fixed and `books://{sku}` is a template, so `books://BK-002` works without being listed.

**Reading.** `resources/read` takes a `uri` and returns a `contents` array. Each item has the `uri`, a `mimeType` and either `text` or a base64 `blob`. One read may return several items, such as the files of a directory. Your read function runs only when the resource is read, not when it is listed, so listing thousands of resources is cheap.

**Metadata.** A resource has a `uri` and a `name`, and optionally a `title`, `description`, `mimeType`, `size`, `icons` and `annotations`. Annotations are hints to the client: `audience` (`user`, `assistant` or both), `priority` from 0.0 (optional) to 1.0 (effectively required), and `lastModified` as an ISO 8601 time.

**URI schemes.** The spec defines `https://` (only when the client can fetch the page itself without your server), `file://` (anything that behaves like a filesystem; it need not be a real one) and `git://`. You may define custom schemes that follow RFC 3986, as the lab does with `catalog://`, `books://` and `manuals://`.

**Missing resources.** If a URI does not exist, return the JSON-RPC error `-32602` with the URI in `data`. Never return an empty `contents` array for this, because it is ambiguous: it could mean empty or missing. Earlier versions used `-32002`, and clients should still accept it.

**Changes.** A server can announce that its resource list changed (`resources.listChanged`) and that a specific resource changed (`resources.subscribe`). Both travel over a `subscriptions/listen` stream, described in the utilities below.

**Security: path safety.** Template values come from the client. If a template such as `manuals://{+path}` feeds a filesystem, a value like `../../etc/passwd` is an attempt to escape your folder. The spec requires servers to validate URIs and to sanitize file paths. The Python SDK adds a default filter before your function runs: it rejects `..` segments that escape, absolute paths and null bytes. It also offers `safe_join`, which resolves a path and checks that it stays inside your base folder; the SDK documents it as catching symlink escapes. The SDK calls the filter a heuristic pre-filter and `safe_join` the real boundary, so use both. Experiment 3 throws six URIs at the lab server.

### Prompts

A prompt is a message template that the server offers and the user chooses, usually as a slash command or a menu entry. Choosing one fills in its arguments, and the rendered messages go into the conversation. User-controlled describes who decides to use the prompt, not who writes it: the server defines the content.

`prompts/list` returns each prompt's `name`, `title`, `description` and `arguments`. Arguments are a flat list of names, each with a description and a `required` flag. There is no JSON Schema and the values are strings, because a person fills them in on a form. `prompts/get` takes the name and the argument values and returns a `description` and `messages`. Each message has a `role`, either `user` or `assistant`, and `content`: text, an image, audio, a resource link or an embedded resource.

Two patterns are worth knowing. Embed a resource so the model receives a document verbatim and the client can show it as an attachment. End with a pre-filled `assistant` message to steer the model's next reply, which `book_club` in the lab does.

The spec says an unknown prompt name and a missing required argument are both `-32602`. On mcp 2.3.0 both came back as `-32603` Internal error (see the `wire.py` output below). The SDK's main branch already raises `-32602`, which a later release may pick up. Because prompt text comes from the server and lands in the model's context, the spec requires validating all prompt inputs and outputs to prevent injection.

### Shared utilities

**Completion.** A client building a form can ask the server for suggestions as the user types. The `completion/complete` request names what is being completed (`ref/prompt` with a prompt name, or `ref/resource` with a template URI), the `argument` (its name and the text typed so far) and optionally `context.arguments`, the values already chosen. The server returns up to 100 `values`, best first, plus optional `total` and `hasMore`. Completion applies only to prompt arguments and resource template parameters. A server that supports it declares the `completions` capability; in Python, registering one `@mcp.completion()` handler declares it, and without a handler the call fails with `-32601` Method not found. The SDK does not filter for you: your handler matches the typed prefix.

**Pagination.** The four list operations (`tools/list`, `prompts/list`, `resources/list`, `resources/templates/list`) can return one page and a `nextCursor`. To continue, the client repeats the request with `cursor` set to that value. The rules: the server chooses the page size; cursors are opaque, so clients must not parse or change them; a missing `nextCursor` means the end of the list; an empty string is a valid cursor and is not the end; an invalid cursor should get `-32602`.

**Caching hints.** Results of `server/discover`, `tools/list`, `prompts/list`, `resources/list`, `resources/templates/list` and `resources/read` must carry two hints. `ttlMs` is how many milliseconds the client may treat the result as fresh, where 0 means immediately stale. `cacheScope` is `public`, safe to share between users, for example through a gateway, or `private`, reusable only within the same authorization context. They work like HTTP `Cache-Control`: the server caches nothing, and a change notification makes a cached result stale at once. The Python SDK defaults to `ttlMs: 0` and `cacheScope: private`, which is always safe. The lab overrides two with `cache_hints`: the tool list is identical for everyone, so 60 seconds and `public`; resource reads get 5 seconds and stay `private`. Remember that `public` lets any shared cache serve the response to any user, even for an authenticated request. Never use it for user-specific data and never treat `cacheScope` as access control. It is a label, not a lock.

**Change notifications.** In 2026-07-28 a client opens a long-lived `subscriptions/listen` request with a filter: `toolsListChanged`, `promptsListChanged`, `resourcesListChanged`, and a list of `resourceSubscriptions` (URIs). The server's first message is `notifications/subscriptions/acknowledged`, naming what it will honor. After that it sends `notifications/tools/list_changed`, `notifications/resources/updated` and so on, each tagged with the subscription id, which is the id of the listen request. The stream ends when the client cancels, the server finishes gracefully, or the transport closes. On stdio the server keeps no subscription state across a reconnect, so the client must send `subscriptions/listen` again. This replaces the older `resources/subscribe` request and the HTTP GET stream. Notifications are an optimization, so a client may always list again.

### Lab 3: Build and probe a bookshop server

You will build one server that uses all three primitives plus completions and caching hints, then probe it two ways: with the SDK's in-memory `Client`, and with raw JSON over stdio. Tested on 2026-12-09 with Python 3.13 and `mcp` 2.3.0. Work in the `mcp-lab` folder from Lab 2.

Step 1: make a folder named `manuals` and save this as `manuals/returns.md`.

```text
# Returns policy

Customers may return unread books within 30 days.
```

Step 2: save the server as `bookshop_server.py`. Read it once from top to bottom. Each part matches a section of this module.

**Python source:** [`examples/bookshop_server.py`](examples/bookshop_server.py)
Step 3: save the in-memory tour as `tour.py`. It uses the same `Client` you would use in tests, and prints a compact summary of every result.

**Python source:** [`examples/tour.py`](examples/tour.py)
Step 4: run it. A few log lines such as `Tool 'get_book' failed: ...` appear on stderr. That is the server telling its operator what the model just saw.

```bash
uv run python tour.py
```

The output starts with the five-line tools summary shown below, then prints the full `get_book` definition (compare it with the abridged JSON above), then continues as shown. The basket id is random.

```text
== TOOLS
tools/list cache hints              [60000, "public"]
  search_books                      [{"readOnlyHint": true, "openWorldHint": false}, true]
  get_book                          [{"readOnlyHint": true, "openWorldHint": false}, true]
  create_basket                     [{"destructiveHint": false, "openWorldHint": false}, true]
  add_to_basket                     [{"destructiveHint": false, "openWorldHint": false}, true]
(the get_book definition prints here)
search_books                        {"isError": false, "text": "{\n  \"sku\": \"BK-004\",\n  \"title\": \"A Wizard of Earthsea\",\n  \"author\": \"Ursula K. L", "structured": {"result": [{"sku": "BK-004", "title": "A Wizard of Earthsea", "author": "Ursula K. Le Guin", "genre": "fantasy", "price": 7.99}]}}
search_books limit=999              {"isError": true, "text": "Error executing tool search_books: 1 validation error for search_booksArguments\n", "structured": null}
get_book BK-999                     {"isError": true, "text": "Error executing tool get_book: No book with SKU 'BK-999'. Use search_books to fi", "structured": null}
create_basket                       {"isError": false, "text": "{\n  \"basket_id\": \"bsk_e9be0068\",\n  \"skus\": [],\n  \"total\": 0.0\n}", "structured": {"basket_id": "bsk_e9be0068", "skus": [], "total": 0.0}}
add_to_basket                       {"isError": false, "text": "{\n  \"basket_id\": \"bsk_e9be0068\",\n  \"skus\": [\n    \"BK-001\"\n  ],\n  \"total\": 9.99\n}", "structured": {"basket_id": "bsk_e9be0068", "skus": ["BK-001"], "total": 9.99}}

== RESOURCES
resources/list                      [["catalog://stats", "application/json"]]
resources/templates/list            ["books://{sku}", "manuals://{+path}"]
read catalog://stats                ["application/json", "{\n  \"books\": 5,\n  \"genres\": 3\n}", 5000, "private"]
read books://BK-002                 ["application/json", "{\n  \"sku\": \"BK-002\",\n  \"title\": \"Neuroma", 5000, "private"]
read manuals://returns.md           ["text/markdown", "# Returns policy\n\nCustomers may return u", 5000, "private"]
read books://BK-999                 [-32602, "No book with SKU 'BK-999'.", {"uri": "books://BK-999"}]
read manuals://../bookshop_server.py[-32602, "Unknown resource: manuals://../bookshop_server.py", {"uri": "manuals://../bookshop_server.py"}]

== PROMPTS
  recommend                         [["genre", true], ["max_price", false]]
  book_club                         [["sku", true]]
prompts/get recommend               [["user", "Use the Bookshop tools to recommend one sci-fi boo"]]
prompts/get book_club               [["user", "Plan a book-club meeting about the book with SKU B"], ["assistant", "I'll look the book up, then suggest three discussi"]]

== COMPLETIONS
genre starting with 's'             ["sci-fi"]
sku starting with 'BK-00'           ["BK-001", "BK-002", "BK-003", "BK-004", "BK-005"]
```

Read the output against the module. `search_books` returned a list, so `structured` shows the `{"result": [...]}` wrapper. The two failing tool calls are results with `isError: true`, so `tour.py` printed them instead of crashing. The two failing resource reads raised `MCPError` with code `-32602`. `resources/list` shows only the fixed resource, because the two templates are listed separately. The cache hints differ by method, exactly as configured.

Step 5: probe the protocol directly. The in-memory `Client` is convenient, but it hides the wire. This script starts the server over stdio, as in Lab 2, and prints the raw reply to ten requests that go wrong in different ways. Save it as `wire.py`.

**Python source:** [`examples/wire.py`](examples/wire.py)
```bash
uv run python wire.py
```

Expected output on mcp 2.3.0:

```text
--- unknown tool
{"content": [{"text": "Unknown tool: no_such_tool", "type": "text"}], "isError": true, "resultType": "complete"}
--- bad argument
{"content": [{"text": "Error executing tool search_books: 1 validation error for search_booksArguments\nlimit\n  Input should be less than or equal to 20 [type=less_than_equal, input_value=999, input_type=int]\n    For further information visit https://errors.pydantic.dev/2.14/v/less_than_equal", "type": "text"}], "isError": true, "resultType": "complete"}
--- missing argument
{"content": [{"text": "Error executing tool get_book: 1 validation error for get_bookArguments\nsku\n  Field required [type=missing, input_value={}, input_type=dict]\n    For further information visit https://errors.pydantic.dev/2.14/v/missing", "type": "text"}], "isError": true, "resultType": "complete"}
--- tool error
{"content": [{"text": "Error executing tool get_book: No book with SKU 'BK-999'. Use search_books to find a valid SKU.", "type": "text"}], "isError": true, "resultType": "complete"}
--- resource not found
{"code": -32602, "message": "No book with SKU 'BK-999'.", "data": {"uri": "books://BK-999"}}
--- no template matches
{"code": -32602, "message": "Unknown resource: nothing://here", "data": {"uri": "nothing://here"}}
--- path traversal
{"code": -32602, "message": "Unknown resource: manuals://../bookshop_server.py", "data": {"uri": "manuals://../bookshop_server.py"}}
--- prompt missing argument
{"code": -32603, "message": "Internal server error"}
--- prompt unknown
{"code": -32603, "message": "Internal server error"}
--- method not found
{"code": -32601, "message": "Method not found", "data": "tools/delete"}
```

The output follows the module. Bad input is a tool error the model can read. Missing resources are `-32602` with the URI in `data`. Calling a method the server does not have is `-32601`. Two lines differ from the spec: the unknown tool is a result instead of an error, and the two prompt failures are `-32603` where the spec says `-32602`.

**Docs versus your install.** The SDK's online docs describe its main branch, which can be ahead of the release on PyPI. On 2026-12-09 the latest release was 2.3.0 (published 2026-10-02), and the main branch had moved on. That is why the docs say schemas have no `title` keys and prompt errors are `-32602`, while 2.3.0 prints both differently. When output differs from the docs, trust what your own run prints and check the release notes.

Step 6: break things on purpose. Each result below was observed on this server.

1. Mismatched placeholder. Rename the parameter of `book_record` from `sku` to `id` but leave `{sku}` in the URI. The server refuses to start with `ValueError: Mismatch between URI parameters {'sku'} and function parameters {'id'}`. A mismatch can only be a bug, so it is caught at import time. Undo the change.
1. Return instead of raise. Save this helper as `try_tool.py`, which calls any tool by name. Give it the tool name, then the arguments as name=value pairs, which look the same in every shell. A single JSON object also works, but Windows PowerShell 5.1 and Command Prompt mangle the quote marks inside it.

**Python source:** [`examples/try_tool.py`](examples/try_tool.py)
Run `uv run python try_tool.py polite_failure sku=BK-999` and the same with `broken_lookup`. The client imports the lab-only tools from `failure_examples.py`.

**Python source:** [`examples/failure_examples.py`](examples/failure_examples.py)
`polite_failure` reports `isError: false` with the text `Error: no book BK-999`, so the model is told the call worked. `broken_lookup` reports `isError: true` with only `Error executing tool broken_lookup`, and the KeyError appears in the server's log instead. Remove both tools afterwards.

1. Path traversal. Run `wire.py` again; its path-safety check reads a normal manual and tries five traversal URIs.

**Python source:** [`examples/wire.py`](examples/wire.py)

The first URI returns the file. The other five, including the percent-encoded versions, are refused with `-32602 Unknown resource`, the same error a URI that matches no template gets, so an attacker learns nothing extra. Now open `read_manual` and imagine it called `open(MANUALS / path)` instead of `safe_join`. The default filter would still stop these five, but it is a pre-filter. The containment check belongs in your code.

1. Handles live in the process. Run `uv run python try_tool.py create_basket` and copy the `basket_id`. Then run `uv run python try_tool.py add_to_basket basket_id=PASTE_ID sku=BK-001`. Each command starts a fresh server, so the second one answers `isError: true` with `Unknown basket ... Call create_basket to start a new one.` The error tells the model how to recover, as the spec advises for expired handles. Behind a load balancer, the same thing would happen whenever a request reached a different instance.

### Check yourself

1. Who controls tools, resources and prompts? Give a bookshop example of each.
1. A model asks for a SKU that does not exist. Is that a protocol error or a tool execution error? What does the Python SDK do when you raise `ToolError`?
1. What is wrong with writing `return "Error: not found"` inside a tool?
1. Why does `books://BK-002` work even though `resources/list` never shows it?
1. A resource read targets a missing book. Which error code does 2026-07-28 expect, and what must a server never return instead?
1. What do `ttlMs: 0` and `cacheScope: private` mean, and when is `public` safe?
1. With no sessions, how does a server keep a basket across calls? Name two things the design should include.
1. A client treats `nextCursor: ""` as the end of a list. Is it right?

Answers (cover them while you work):

1. Tools: the model, such as `search_books`. Resources: the application, such as `books://BK-001` attached as context. Prompts: the user, such as the `recommend` menu entry.
1. The model could fix it by choosing a valid SKU, so it is a tool execution error. Raising `ToolError` produces a normal result with `isError: true` and your message in `content`, which the model can read and retry.
1. A returned string is reported with `isError: false`, so the model and the host treat it as a successful answer. Raise the error instead.
1. It matches the template `books://{sku}`. Templates are listed through `resources/templates/list`, and one function serves every URI that fits.
1. `-32602` (invalid params) with the URI in `data`. It must never return an empty `contents` array, because that cannot be told apart from an existing empty resource.
1. The result is immediately stale and belongs to one authorization context only. `public` is safe only when the result is identical for every caller, and it is never a substitute for access control.
1. With an explicit handle: one tool returns an identifier and later tools accept it as an argument. Any two of: check authorization on every call, make the handle opaque or unguessable, state its lifetime in the creation tool's description, return a clear tool error when it is unknown or expired.
1. No. An empty string is a valid cursor. Only a missing `nextCursor` means the end of the list.

Sources: [Tools, spec 2026-07-28](https://modelcontextprotocol.io/specification/2026-07-28/server/tools), [Resources](https://modelcontextprotocol.io/specification/2026-07-28/server/resources), [Prompts](https://modelcontextprotocol.io/specification/2026-07-28/server/prompts), [Completion](https://modelcontextprotocol.io/specification/2026-07-28/server/utilities/completion), [Pagination](https://modelcontextprotocol.io/specification/2026-07-28/server/utilities/pagination), [Caching](https://modelcontextprotocol.io/specification/2026-07-28/server/utilities/caching), [Subscriptions](https://modelcontextprotocol.io/specification/2026-07-28/basic/patterns/subscriptions), [Schema reference: ToolAnnotations](https://modelcontextprotocol.io/specification/2026-07-28/schema#toolannotations), Python SDK docs: [Tools](https://github.com/modelcontextprotocol/python-sdk/blob/main/docs/servers/tools.md), [Structured output](https://github.com/modelcontextprotocol/python-sdk/blob/main/docs/servers/structured-output.md), [Resources](https://github.com/modelcontextprotocol/python-sdk/blob/main/docs/servers/resources.md), [URI templates and path safety](https://github.com/modelcontextprotocol/python-sdk/blob/main/docs/servers/uri-templates.md), [Prompts](https://github.com/modelcontextprotocol/python-sdk/blob/main/docs/servers/prompts.md), [Completions](https://github.com/modelcontextprotocol/python-sdk/blob/main/docs/servers/completions.md), [Handling errors](https://github.com/modelcontextprotocol/python-sdk/blob/main/docs/servers/handling-errors.md), [Caching hints](https://github.com/modelcontextprotocol/python-sdk/blob/main/docs/client/caching.md). Release dates from [PyPI](https://pypi.org/project/mcp/), checked 2026-12-09.

---

**Runnable code and tests:** [`examples/`](examples/).

[Previous: Module 02 — Architecture and the protocol on the wire](../02-protocol-architecture/) · [Next: Module 04 — Client features: letting the server ask](../04-client-features/)
