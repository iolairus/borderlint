# flow-detection Specification

## Purpose
Static detection of AI SDKs, endpoints, model references, agent tools, and observability flows in
source and configuration.
## Requirements
### Requirement: Detect AI provider SDK usage
The system SHALL detect usage of known AI provider SDKs in a scanned codebase and record each as a
detection identifying the provider.

#### Scenario: Python source imports a provider SDK
- **WHEN** a Python source file imports a known provider SDK (for example `openai`)
- **THEN** a detection is recorded identifying that provider, with the source file and line number

### Requirement: Detect AI provider endpoint references
The system SHALL detect references to known AI provider endpoint hosts in source files and in
configuration/text files, and record each as a detection identifying the provider.

#### Scenario: Endpoint host appears in a source string
- **WHEN** a scanned file contains a known provider endpoint host (for example `api.deepseek.com`)
- **THEN** a detection is recorded identifying that provider, with the file and line number

#### Scenario: Endpoint host appears in a configuration file
- **WHEN** a configuration or text file (for example `.env`) contains a known provider endpoint host
- **THEN** a detection is recorded identifying that provider

### Requirement: Exclude non-source locations

The system SHALL exclude version-control, dependency, and build directories from scanning so that
vendored or generated code does not produce detections: name-based exclusions (`.git`,
`node_modules`, `__pycache__`, `.venv`, `venv`, `site-packages`, cache and build output) and marker-
based exclusions — any directory containing a `pyvenv.cfg` file or a `conda-meta` subdirectory SHALL
be skipped as a whole subtree, regardless of the directory's name.

#### Scenario: Exclude non-source locations details

- **WHEN** the detailed conditions for this requirement apply
- **THEN** the following rules apply: Application code outside such directories SHALL be scanned as
  usual.

#### Scenario: Match inside an excluded directory
- **WHEN** a provider endpoint host appears in an excluded directory (for example `node_modules`)
- **THEN** no detection is recorded for that location

#### Scenario: A nonstandard-named virtualenv is excluded by its marker
- **WHEN** the scanned path contains `.venv-cuda/` with a `pyvenv.cfg` and site-packages full of AI libraries
- **THEN** no detections are recorded from inside it

#### Scenario: A conda environment is excluded
- **WHEN** the scanned path contains an environment directory with a `conda-meta` subdirectory
- **THEN** no detections are recorded from inside it

#### Scenario: A bare site-packages directory is excluded by name
- **WHEN** the scanned path contains a `site-packages/` directory with no environment marker
- **THEN** no detections are recorded from inside it

#### Scenario: Application code beside an environment is still scanned
- **WHEN** the scanned path contains both an environment directory and application source files
- **THEN** the application files' flows are detected as usual

### Requirement: Record traceable evidence
Each detection SHALL record the provider, the matched evidence, the file path, and the line number.

#### Scenario: Detection carries file and line
- **WHEN** any detection is produced
- **THEN** it includes the provider, the matched evidence, the file path, and the line number

### Requirement: Resilient scanning
The system SHALL continue scanning the remaining files when an individual file cannot be parsed.

#### Scenario: A file fails to parse
- **WHEN** a file cannot be parsed during a scan
- **THEN** the scan continues and other files are still scanned

### Requirement: De-duplicate detections
The system SHALL report at most one detection for the same provider, evidence, file, and line.

#### Scenario: Same flow detected more than once
- **WHEN** the same provider would be detected more than once at the same file and line
- **THEN** only one detection is reported for it

### Requirement: Detect AI SDK usage in TypeScript and JavaScript
The system SHALL detect imports of known AI SDK packages in TypeScript and JavaScript source files —
covering `import`, `require`, and dynamic `import()` forms — and record each as a detection
identifying the provider.

#### Scenario: ES module import
- **WHEN** a TypeScript or JavaScript file imports a known AI SDK package (for example `import OpenAI from "openai"`)
- **THEN** a detection is recorded identifying that provider

#### Scenario: CommonJS require
- **WHEN** a JavaScript file requires a known AI SDK package (for example `require("@anthropic-ai/sdk")`)
- **THEN** a detection is recorded identifying that provider

#### Scenario: Dynamic import
- **WHEN** a TypeScript or JavaScript file dynamically imports a known AI SDK package (for example `await import("openai")`)
- **THEN** a detection is recorded identifying that provider

### Requirement: Detect multi-provider aggregator usage
The system SHALL detect usage of known multi-provider aggregator or router libraries (for example
litellm, langchain) in any supported language and record each as a flow.

#### Scenario: Aggregator import in Python
- **WHEN** a Python file imports a known aggregator library (for example `import litellm`)
- **THEN** a detection is recorded for that aggregator

#### Scenario: Aggregator import in JavaScript
- **WHEN** a JavaScript file imports a known aggregator package (for example `@langchain/openai`)
- **THEN** a detection is recorded for that aggregator

### Requirement: Detect AI endpoints declared in configuration

The system SHALL detect endpoints referenced by known AI-endpoint configuration keys (for example
`base_url`, `api_base`, `azure_endpoint`, `openai_api_base`, `endpoint`) in YAML, JSON, and TOML
files, and record each as a detection.

#### Scenario: Detect AI endpoints declared in configuration details

- **WHEN** the detailed conditions for this requirement apply
- **THEN** the following rules apply: The system SHALL also detect env-style keys — underscore-
  segmented names, matched case-insensitively, whose final segment is `URL`, `ENDPOINT`, `BASE`, or
  `HOST` and where some whole segment is an AI stem from a curated list — in any scanned file,
  including `.env` files and settings-module assignments. Keys with no AI-stem segment SHALL NOT be
  flagged. A captured value SHALL be treated as an endpoint only when it is host-shaped, loopback,
  or carries an explicit URL scheme — a scheme-bearing value MAY have a single-label host (a compose
  service name) and resolves as a custom endpoint; a capture containing code-call punctuation (an
  environment getter) SHALL NOT be flagged.

#### Scenario: Custom endpoint in a YAML config
- **WHEN** a YAML file contains `base_url: https://llm.acme.cn/v1`
- **THEN** a detection is recorded for that endpoint

#### Scenario: Known provider endpoint via a config key
- **WHEN** a JSON file contains `"api_base": "https://api.deepseek.com"`
- **THEN** a detection is recorded identifying DeepSeek

#### Scenario: A prefixed env-style key resolves a packaged endpoint
- **WHEN** a scanned `.env` file contains `TELLMEWHY_LLM_SERVER_URL=http://localhost:8080`
- **THEN** a detection is recorded resolving to `local`

#### Scenario: A prefixed provider key resolves
- **WHEN** a config file contains `OPENAI_BASE_URL=https://api.openai.com/v1`
- **THEN** a detection is recorded identifying OpenAI

#### Scenario: A non-AI key is not flagged
- **WHEN** a config file sets a non-AI URL under a non-AI key (for example `database_url: https://db.example.com`)
- **THEN** no detection is recorded for it

#### Scenario: An AI-substring inside a segment does not match
- **WHEN** a scanned `.env` file contains `EMAIL_URL=https://mail.example.com`
- **THEN** no detection is recorded, because no whole segment is an AI stem

#### Scenario: A compose service hostname resolves as a custom endpoint
- **WHEN** a compose file contains `- OLLAMA_BASE_URL=http://ollama:11434`
- **THEN** a detection is recorded as a custom endpoint with `unknown` jurisdiction, governable by `on_unknown`

#### Scenario: An environment-getter assignment is not flagged
- **WHEN** a settings module contains `LLM_SERVER_URL = os.environ.get("TELLMEWHY_LLM_SERVER_URL", "http://localhost:8080")`
- **THEN** no detection is recorded for the assignment — the value is runtime-resolved; the packaged `.env` file is the declaration the scanner reads

### Requirement: Detect AI client endpoint overrides in code
The system SHALL detect an AI client endpoint override supplied in Python or JavaScript/TypeScript
code (for example a `base_url` argument) and record the referenced endpoint.

#### Scenario: base_url override in Python
- **WHEN** Python code constructs a client with `base_url="https://llm.acme.cn"`
- **THEN** a detection is recorded for that endpoint

### Requirement: Inline waiver annotations
The system SHALL recognise an inline waiver annotation — a `borderlint: allow` comment with a
justification — on the flagged line or the line immediately above it, and associate its
justification with every flow detected on that line.

#### Scenario: Waiver on the flagged line
- **WHEN** a detected flow's line contains a `borderlint: allow <reason>` comment
- **THEN** that flow is associated with the waiver and its justification `<reason>`

#### Scenario: Waiver on the preceding line
- **WHEN** the line immediately above a detected flow contains a `borderlint: allow <reason>` comment
- **THEN** that flow is associated with the waiver and its justification `<reason>`

#### Scenario: One waiver covers every flow on the line
- **WHEN** a single line carries more than one detected flow and a `borderlint: allow <reason>` comment
- **THEN** every flow detected on that line is associated with the waiver

### Requirement: Detect OpenAI-compatible API calls

The system SHALL detect an OpenAI-compatible API call in any supported source language by its
request-path signature — `/v1/chat/completions`, `/v1/completions`, `/v1/responses`, or
`/v1/embeddings` — even when the host is supplied at runtime, and record a detection.

#### Scenario: Detect OpenAI-compatible API calls details

- **WHEN** the detailed conditions for this requirement apply
- **THEN** the following rules apply: The system SHALL resolve the jurisdiction from a static host
  in the **same string literal** (a single quoted or template-literal token on one source line) as
  the path: a loopback host as `local`, and a known provider host to that provider's jurisdiction.
  When the host is dynamic (a variable or interpolation), supplied outside that literal, or absent
  (a relative path), the system SHALL record the `custom_endpoint` pseudo-provider with jurisdiction
  `unknown`. The system SHALL NOT flag a `/v1/` path outside this signature, and SHALL NOT record a
  duplicate detection for a flow already detected on the same line — at most one detection per
  provider and jurisdiction per line.

#### Scenario: Call to a runtime-configured endpoint is unknown
- **WHEN** source contains `fetch(`${LLAMA_URL}/v1/chat/completions`)` with a host supplied at runtime
- **THEN** a detection is recorded with the `custom_endpoint` provider and jurisdiction `unknown`

#### Scenario: A host outside the path's literal is unknown
- **WHEN** the host is concatenated from a separate variable, for example `base + "/v1/chat/completions"`
- **THEN** a detection is recorded with jurisdiction `unknown`

#### Scenario: Call to a static loopback endpoint is local
- **WHEN** source contains a call to `http://localhost:8080/v1/chat/completions`
- **THEN** a detection is recorded with jurisdiction `local`

#### Scenario: A static known-provider endpoint is identified once
- **WHEN** source contains a call to `https://api.openai.com/v1/chat/completions`
- **THEN** exactly one detection identifies OpenAI with jurisdiction `us`, not duplicated by the path-signature detector

#### Scenario: A non-AI v1 path is not flagged
- **WHEN** source contains a path such as `/v1/users` or `/api/v1/health`
- **THEN** no OpenAI-compatible call detection is recorded

### Requirement: Detect managed vector-database usage

borderlint SHALL detect managed vector-database (vector DBaaS) usage — via the provider's SDK
import or its managed endpoint host — and treat it as an AI data flow subject to the residency
policy. Each such provider MUST carry the category `vector_store`. Because a vector cluster's
region is chosen per deployment, the default jurisdiction for a vector-store provider SHALL be
`unknown`, refined to a specific jurisdiction only when its endpoint host resolves one.

#### Scenario: Vector-store SDK import is detected
- **WHEN** Python source imports a managed vector-database SDK (e.g. `import pinecone`)
- **THEN** a detection is recorded for that provider with category `vector_store` and
  jurisdiction `unknown`

#### Scenario: Vector-store endpoint is detected
- **WHEN** a source or config file references a managed vector-database host (e.g. a
  `*.pinecone.io` URL)
- **THEN** a detection is recorded for that provider with category `vector_store`

#### Scenario: A vector-store flow is governed by the policy
- **WHEN** a vector-store detection resolves to `unknown` and the policy sets `on_unknown: fail`
- **THEN** the flow fails the build, exactly as any other unknown-jurisdiction flow would

### Requirement: Exclude oversized files

borderlint SHALL skip any file whose size exceeds a fixed threshold (5 MB) before reading it, so a
very large file is excluded from scanning rather than read into memory. Skipping an oversized file
MUST NOT fail the scan.

#### Scenario: An oversized file is skipped
- **WHEN** a file with a scanned extension exceeds the size threshold
- **THEN** it is excluded from detection and the scan continues without error

#### Scenario: A normal-sized file is still scanned
- **WHEN** a file is at or under the threshold
- **THEN** it is scanned as usual

### Requirement: Detect model references
The system SHALL detect model references in scanned source as a `model_reference` detection
kind, by matching string literals against the anchored model-identifier patterns of the
provenance map. Detection SHALL cover the same languages and file kinds as provider detection.
Matching SHALL be anchored to model-identifier shapes; the system SHALL NOT flag arbitrary
substrings that merely resemble model names.

#### Scenario: A model identifier string literal is detected
- **WHEN** a scanned Python file contains the string literal `"claude-sonnet-4-6"` as a model argument
- **THEN** a `model_reference` detection is recorded with the file, line, and the matched identifier as evidence

#### Scenario: A resembling variable name is not flagged
- **WHEN** a scanned file contains a variable named `gpt` with no model-identifier string literal
- **THEN** no `model_reference` detection is recorded

### Requirement: Model references bind to same-file provider detections

A `model_reference` detection SHALL bind to an eligible provider detection in the same file when the
file's matched model references resolve to exactly one distinct provenance bloc, assigning that bloc
to the flow; when several same-bloc references bind, the first matched reference's identifier SHALL
be recorded as the flow's model identifier, representing its siblings.

#### Scenario: Model references bind to same-file provider detections details

- **WHEN** the detailed conditions for this requirement apply
- **THEN** the following rules apply: When a file's model references resolve to more than one
  distinct bloc, binding would be ambiguous: no binding SHALL occur and each reference SHALL stand
  alone. A `model_reference` with no eligible provider detection in its file SHALL stand alone as
  its own finding. Binding SHALL NOT cross file boundaries. Model references SHALL NOT bind to
  detections of kind `agent_tool_endpoint` or `observability_endpoint`, nor to detections whose
  provider KB category is `observability`. Those detections SHALL retain provenance `unknown`; when
  only ineligible detections occur in the file, each reference SHALL stand alone.

#### Scenario: Model reference in the same file as a provider flow
- **WHEN** a file contains both a provider detection and a matching model reference
- **THEN** the provider flow carries the model reference's provenance and both evidences are traceable

#### Scenario: Ambiguous blocs do not bind
- **WHEN** a file contains a provider detection and model references resolving to two distinct blocs
- **THEN** the provider flow keeps its two-tier provenance and each reference is reported as its own standalone finding

#### Scenario: Standalone model reference
- **WHEN** a file contains a matching model reference but no provider detection
- **THEN** a standalone `model_reference` finding is reported with its resolved provenance

#### Scenario: Model reference does not bind to an agent tool
- **WHEN** a file contains an `agent_tool_endpoint` detection and a matching model reference but no other provider flow
- **THEN** the tool detection keeps provenance `unknown` and the model reference is reported standalone

#### Scenario: Model reference binds beside an agent tool
- **WHEN** a file contains an eligible model provider flow, an `agent_tool_endpoint` detection, and one matching model reference
- **THEN** the reference binds only to the eligible provider flow and not to the tool endpoint

#### Scenario: Model reference does not bind to an observability SDK
- **WHEN** a file contains a Langfuse or LangSmith SDK detection and a matching model reference but no eligible provider flow
- **THEN** the observability detection keeps provenance `unknown` and the model reference is reported standalone

#### Scenario: Model reference does not bind to an observability endpoint
- **WHEN** a file contains an `observability_endpoint` detection and a matching model reference but no eligible provider flow
- **THEN** the observability detection keeps provenance `unknown` and the model reference is reported standalone

#### Scenario: Model reference binds beside observability
- **WHEN** a file contains an eligible model provider flow, an observability detection, and one matching model reference
- **THEN** the reference binds only to the eligible provider flow and not to the observability detection

### Requirement: Detections carry a provenance value
Each detection SHALL carry a provenance bloc, defaulting to `unknown`, populated during scanning
from the two-tier provenance resolution.

#### Scenario: A detection with no model reference on a first-party provider
- **WHEN** a provider that serves only its own models is detected with no bound model reference
- **THEN** the detection's provenance is the provider organisation's bloc

### Requirement: Detect AI SDK usage in Java and Kotlin
The system SHALL detect imports of known AI SDK packages in Java and Kotlin source files —
covering plain and static import forms — and record each as a detection identifying the
provider. Package matching SHALL be prefix-based on dot boundaries, so an import deeper in a
known package resolves to that provider while an unrelated package sharing a leading substring
does not.

#### Scenario: Java import
- **WHEN** a Java file imports a known AI SDK package (for example `import com.openai.client.OpenAIClient;`)
- **THEN** a detection is recorded identifying that provider

#### Scenario: Kotlin import
- **WHEN** a Kotlin file imports a known AI SDK package (for example `import com.anthropic.client.AnthropicClient`)
- **THEN** a detection is recorded identifying that provider

#### Scenario: JVM aggregator import
- **WHEN** a Java or Kotlin file imports a known aggregator library (for example `dev.langchain4j.model.chat.ChatLanguageModel`)
- **THEN** a detection is recorded for that aggregator with an `unknown` jurisdiction

#### Scenario: Dot-boundary matching
- **WHEN** a Java file imports a package whose leading characters merely resemble a known prefix (for example `com.openaiutils.Foo` against the prefix `com.openai`)
- **THEN** no detection is recorded for that provider

### Requirement: JVM sources receive full flow scanning
Java and Kotlin source files SHALL receive the same non-import scanning as other supported
languages: endpoint-reference literals, OpenAI-compatible API call paths, configuration-endpoint
keys, inline waiver annotations, and model-reference binding.

#### Scenario: Endpoint literal in a Java file
- **WHEN** a Java file contains a known provider endpoint host in a string literal
- **THEN** an endpoint-reference detection is recorded for that provider

#### Scenario: Waiver in a Java file
- **WHEN** a flagged line in a Java file carries an inline `// borderlint: allow <reason>` waiver
- **THEN** the finding is reported as waived with its justification

#### Scenario: OpenAI-compatible call path in a Kotlin file
- **WHEN** a Kotlin file references an OpenAI-compatible API path (for example `/v1/chat/completions`) against a runtime-configured host
- **THEN** an api-call detection is recorded with an `unknown` jurisdiction

#### Scenario: Model reference binds in a Java file
- **WHEN** a Java file contains a known model identifier alongside a provider detection
- **THEN** the flow's provenance resolves from that model reference

### Requirement: Detect AI SDK usage in C#
The system SHALL detect `using` directives referencing known AI SDK namespaces in C# source
files — covering plain, `global`, `static`, and alias forms — and record each as a detection
identifying the provider. Namespace matching SHALL be case-sensitive and prefix-based on dot
boundaries, so a directive deeper in a known namespace resolves to that provider while an
unrelated namespace sharing a leading substring does not.

#### Scenario: Plain using directive
- **WHEN** a C# file contains `using OpenAI.Chat;` and `OpenAI` is a known SDK namespace prefix
- **THEN** a detection is recorded identifying that provider

#### Scenario: Global and static forms
- **WHEN** a C# file contains `global using Azure.AI.OpenAI;` or `using static Anthropic.SDK.Constants;`
- **THEN** a detection is recorded identifying the respective provider

#### Scenario: Alias form resolves the right-hand side
- **WHEN** a C# file contains `using Client = OpenAI.Chat.ChatClient;`
- **THEN** the detection resolves from the aliased namespace, not the alias name

#### Scenario: Aggregator using directive
- **WHEN** a C# file contains `using Microsoft.SemanticKernel;`
- **THEN** a detection is recorded for that aggregator with an `unknown` jurisdiction

#### Scenario: Dot-boundary matching
- **WHEN** a C# file contains `using OpenAIUtils.Helpers;` against the known prefix `OpenAI`
- **THEN** no detection is recorded for that provider

#### Scenario: Using declaration is not a directive
- **WHEN** a C# file contains a `using` declaration or statement (for example `using var client = new HttpClient();`)
- **THEN** no SDK detection is recorded from that line

### Requirement: C# sources receive full flow scanning
C# source files SHALL receive the same non-import scanning as other supported languages:
endpoint-reference literals, OpenAI-compatible API call paths, configuration-endpoint keys,
inline waiver annotations, and model-reference binding.

#### Scenario: Endpoint literal in a C# file
- **WHEN** a C# file contains a known provider endpoint host in a string literal
- **THEN** an endpoint-reference detection is recorded for that provider

#### Scenario: Waiver in a C# file
- **WHEN** a flagged line in a C# file carries an inline `// borderlint: allow <reason>` waiver
- **THEN** the finding is reported as waived with its justification

#### Scenario: OpenAI-compatible call path in a C# file
- **WHEN** a C# file references an OpenAI-compatible API path (for example `$"{baseUrl}/v1/chat/completions"`) against a runtime-configured host
- **THEN** an api-call detection is recorded with an `unknown` jurisdiction

#### Scenario: Model reference binds in a C# file
- **WHEN** a C# file contains a known model identifier alongside a provider detection
- **THEN** the flow's provenance resolves from that model reference


### Requirement: Detect MCP server configurations
The detection surface SHALL include MCP configuration files, producing detections of kind `mcp_server` — a new kind alongside `sdk_import`, `endpoint_reference`, `config_endpoint`, `api_call`, and `model_reference`. Resolution behavior is specified by the `mcp-config-scanning` capability; the existing exclusion rules (ignored directories, oversized files) and evidence rules (file, line, matched text) apply to MCP config files as to any other scanned file.

#### Scenario: MCP config detections carry the standard evidence
- **WHEN** a `.mcp.json` inside the scanned tree declares a server
- **THEN** the resulting detection has kind `mcp_server` and carries the config file path, the entry's line, and the server's identifying evidence

#### Scenario: Exclusion rules apply to MCP configs
- **WHEN** a `.mcp.json` sits under an ignored directory (e.g. `node_modules`)
- **THEN** it produces no detections


### Requirement: Detect explicitly declared agent-tool endpoints

The scanner SHALL recognise curated configuration keys that explicitly declare an MCP or agent-tool
endpoint in scanned source and configuration files, and SHALL record each declaration as an
`agent_tool_endpoint` detection. The recognised forms SHALL include MCP-specific and agent-tool-
specific snake_case, environment-style, and camelCase keys.

#### Scenario: Detect explicitly declared agent-tool endpoints details

- **WHEN** the detailed conditions for this requirement apply
- **THEN** the following rules apply: The scanner SHALL NOT create this detection kind for arbitrary
  URLs or keys without explicit MCP/agent-tool context. Known hosts SHALL resolve through the
  provider KB, loopback hosts SHALL resolve to `local`, and unmapped or runtime-templated
  destinations SHALL resolve to `unknown`. Evidence SHALL identify the declaration key and only a
  sanitized host or runtime-resolved marker; it SHALL NOT retain URL userinfo, paths, query strings,
  fragments, headers, or complete assignment values. An explicit detection SHALL take precedence
  over a generic endpoint detection for the same declaration. These detections SHALL use the
  existing policy, waiver, reporting, and exit-code paths without a new CLI option.

#### Scenario: Unknown MCP destination in environment config
- **WHEN** a `.env` file contains `MCP_SERVER_URL=https://mcp.example.com/sse`
- **THEN** one `agent_tool_endpoint` detection identifies `custom_endpoint`, jurisdiction `unknown`, and sanitized host `mcp.example.com`

#### Scenario: Known MCP provider resolves without a duplicate
- **WHEN** a scanned config declares `MCP_SERVER_URL=https://mcp.sentry.dev/mcp`
- **THEN** one `agent_tool_endpoint` detection resolves Sentry's curated jurisdiction and sovereignty, and no generic endpoint detection is emitted for that declaration

#### Scenario: Camel-case agent-tool key resolves a custom host
- **WHEN** a TypeScript settings object contains `agentToolEndpoint: "https://tools.internal.example/mcp"`
- **THEN** an `agent_tool_endpoint` detection identifies the custom destination with jurisdiction `unknown`

#### Scenario: Loopback tool endpoint is local
- **WHEN** a declaration contains `mcp_endpoint: http://localhost:8931/sse`
- **THEN** the detection resolves to provider and jurisdiction `local`

#### Scenario: Runtime-templated destination remains visible
- **WHEN** a declaration contains `MCP_SERVER_URL=${MCP_GATEWAY_URL}/sse`
- **THEN** an `agent_tool_endpoint` detection resolves to `unknown` and uses a runtime-resolved evidence marker

#### Scenario: Sensitive URL components are excluded from evidence
- **WHEN** a declaration contains `https://user:secret@mcp.example.com/sse?token=secret#fragment`
- **THEN** its evidence contains the key and `mcp.example.com` but none of the userinfo, path, query, fragment, or secrets

#### Scenario: Arbitrary URL lacks tool context
- **WHEN** a scanned file contains `fetch("https://example.com/data")` or an ordinary `url` field with an unmapped host
- **THEN** no `agent_tool_endpoint` detection is produced

#### Scenario: Authentication URL is not a tool destination
- **WHEN** a scanned file declares `MCP_AUTH_URL=https://auth.example.com/authorize`
- **THEN** no `agent_tool_endpoint` detection is produced

#### Scenario: Disallowed tool destination fails residency
- **WHEN** an agent-tool endpoint resolves outside the active classification's allow-list
- **THEN** the finding fails with reason `residency` and the normal nonzero exit status

#### Scenario: Unknown handling and waivers retain existing semantics
- **WHEN** an agent-tool destination is unknown or carries a justified inline waiver
- **THEN** existing `on_unknown` and waiver behavior applies without a tool-specific override

#### Scenario: Tool findings use existing output contracts
- **WHEN** a scan with an `agent_tool_endpoint` detection renders as text, JSON, SARIF, SBOM, evidence, HTML, Mermaid, or badge output
- **THEN** the existing rendering path handles the finding without a new output schema or CLI option


### Requirement: Detect Langfuse and LangSmith observability flows

The scanner SHALL detect curated Langfuse and LangSmith SDK imports and documented hosted endpoint
references, with provider category `observability` and default jurisdiction `unknown`.

#### Scenario: Detect Langfuse and LangSmith observability flows details

- **WHEN** the detailed conditions for this requirement apply
- **THEN** the following rules apply: The Langfuse JS/TS package set SHALL comprise
  `@langfuse/tracing`, `@langfuse/otel`, `@langfuse/openai`, `@langfuse/langchain`,
  `@langfuse/vercel-ai-sdk`, and deprecated `langfuse`, `langfuse-core`, `langfuse-node`, `langfuse-
  langchain`, and `langfuse-vercel`; other Langfuse scope packages SHALL NOT match. The scanner
  SHALL recognise exactly `LANGFUSE_BASE_URL`, `LANGFUSE_HOST`, `LANGFUSE_BASEURL`,
  `LANGFUSE_OTEL_HOST`, `LANGSMITH_ENDPOINT`, and `LANGCHAIN_ENDPOINT` as explicit observability
  destination declarations, emitting kind `observability_endpoint`. Matching SHALL use these raw key
  spellings case-sensitively; camelCase and other case variants SHALL NOT match. Known hosts SHALL
  resolve through the provider KB, loopback to `local`, and unmapped or runtime-resolved
  destinations to `custom_endpoint`/`unknown`. Evidence and declaration-scoped duplicate suppression
  SHALL follow the existing agent-tool endpoint rules. No API key, tracing-enablement variable,
  generic OpenTelemetry declaration, arbitrary URL, or undocumented destination key SHALL
  independently create this detection kind. Findings SHALL represent potential or configured
  telemetry, never proof of transmission or payload contents.

#### Scenario: Python observability SDK import
- **WHEN** a Python file contains `import langfuse` or `import langsmith`
- **THEN** an `sdk_import` detection identifies the observability provider with jurisdiction, sovereignty, and provenance `unknown`

#### Scenario: Current and legacy Langfuse JS packages
- **WHEN** a TypeScript file imports `@langfuse/tracing`, `@langfuse/otel`, `@langfuse/openai`, `@langfuse/langchain`, `@langfuse/vercel-ai-sdk`, `langfuse`, `langfuse-core`, `langfuse-node`, `langfuse-langchain`, or `langfuse-vercel`
- **THEN** an `sdk_import` detection identifies Langfuse with default jurisdiction `unknown`

#### Scenario: Non-tracing Langfuse scope packages do not match
- **WHEN** a TypeScript file imports only `@langfuse/client`, `@langfuse/core`, `@langfuse/browser`, or an arbitrary future `@langfuse/*` package
- **THEN** no Langfuse SDK detection is produced

#### Scenario: LangSmith Java SDK import
- **WHEN** a Java file imports a class under `com.langchain.smith`
- **THEN** an `sdk_import` detection identifies LangSmith with default jurisdiction `unknown`

#### Scenario: Every explicit observability key is recognized
- **WHEN** a scanned file declares any of the six explicit observability destination keys with a static host value
- **THEN** it produces an `observability_endpoint` detection

#### Scenario: Observability key variants do not match
- **WHEN** a scanned file declares `langfuseBaseUrl`, `langsmith_endpoint`, `LANGFUSE_base_URL`, or another variant of an explicit key
- **THEN** no `observability_endpoint` detection is produced

#### Scenario: Known hosted destination resolves
- **WHEN** `LANGSMITH_ENDPOINT=https://eu.api.smith.langchain.com` is declared
- **THEN** one `observability_endpoint` detection resolves LangSmith and its curated residency and sovereignty without a generic duplicate

#### Scenario: Custom and runtime destinations remain honest
- **WHEN** an explicit key declares an unmapped host, loopback host, or runtime-templated value
- **THEN** the detection resolves respectively to `unknown`, `local`, or `unknown` with a runtime-resolved evidence marker

#### Scenario: Telemetry evidence is sanitized
- **WHEN** an explicit destination contains userinfo, a path, query, fragment, or trailing assignment
- **THEN** evidence contains only the declaration key and sanitized host

#### Scenario: Generic telemetry configuration is not vendor attribution
- **WHEN** a file contains only `OTEL_EXPORTER_OTLP_ENDPOINT`, `LANGSMITH_TRACING`, `LANGSMITH_API_KEY`, or an undocumented telemetry key
- **THEN** no `observability_endpoint` detection is produced

#### Scenario: Observability flows use existing policy behavior
- **WHEN** an observability destination is disallowed, unknown, local, or carries a justified waiver
- **THEN** existing residency, `on_unknown`, local-exemption, waiver, reporting, and exit-code behavior applies without a new option
