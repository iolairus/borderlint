# sovereignty Specification

## Purpose
Model which government can compel disclosure of a flow's data, as a dimension orthogonal to
residency (where the endpoint physically sits). Sovereignty is derived from the provider's home
legal regime, not the endpoint region. The map is advisory: it surfaces compelled-disclosure
exposure and never adjudicates whether a given statute legally applies.

## Requirements
### Requirement: Sovereignty is a distinct per-flow attribute
The system SHALL resolve, for every detected flow, a **sovereignty** bloc that represents the
government able to compel disclosure of that flow's data, as an attribute distinct from the
flow's jurisdiction (residency). Sovereignty reflects the provider's home legal regime for
compelled disclosure, not the endpoint region. The system SHALL NOT derive sovereignty from the
endpoint region alone.

#### Scenario: Residency and sovereignty diverge for a US provider in a non-US region
- **WHEN** a flow is detected to AWS Bedrock in `ap-east-1` (residency `hk`)
- **THEN** the flow's sovereignty is `us` while its residency remains `hk`

#### Scenario: A Chinese provider's sovereignty matches its residency
- **WHEN** a flow is detected to DeepSeek (residency `cn`)
- **THEN** the flow's sovereignty is `cn`

### Requirement: Sovereignty bloc vocabulary

The system SHALL express sovereignty using the blocs `us`, `eu`, `cn`, `uk`, `ru`, `in`, `il`, `ca`,
`jp`, `kr`, `sg`, `au`, `ae`, `ch`, `vn`, `local`, and `unknown`. The `eu` bloc represents the
EU/EEA as a single compelled-disclosure unit. The `local` bloc represents self-hosted inference with
no external sovereign. The `unknown` bloc represents a sovereignty that cannot be statically
determined.

#### Scenario: Sovereignty bloc vocabulary details

- **WHEN** the detailed conditions for this requirement apply
- **THEN** the following rules apply: The system SHALL NOT emit any sovereignty bloc outside this
  vocabulary. Every bloc in the vocabulary SHALL have a source note in the bundled sovereignty map
  and a human-readable display name in report output. Policy allow-lists SHALL accept every bloc in
  the vocabulary: the policy module's validation vocabulary and the knowledge base's vocabulary
  SHALL be identical.

#### Scenario: A US-headquartered provider resolves to us sovereignty
- **WHEN** a flow is detected to OpenAI, Anthropic, Google Gemini, or AWS Bedrock
- **THEN** the flow's sovereignty is `us`

#### Scenario: A UK-headquartered provider resolves to uk sovereignty
- **WHEN** a flow is detected to Stability AI
- **THEN** the flow's sovereignty is `uk`

#### Scenario: A Russian provider resolves to ru sovereignty
- **WHEN** a flow is detected to GigaChat (Sber)
- **THEN** the flow's sovereignty is `ru`

#### Scenario: A new bloc is accepted in a sovereignty policy allow-list
- **WHEN** a policy's sovereignty block lists `jp` for a classification
- **THEN** the policy loads and flows with sovereignty `jp` pass the sovereignty check

#### Scenario: The vn bloc is accepted in a sovereignty policy allow-list
- **WHEN** a policy's sovereignty block lists `vn` for a classification
- **THEN** the policy loads and flows with sovereignty `vn` pass the sovereignty check

#### Scenario: Every vocabulary bloc is accepted by policy validation
- **WHEN** a policy's sovereignty or provenance block lists any bloc in the knowledge
  base's vocabulary for a classification
- **THEN** the policy loads — the policy module's validation vocabulary is identical
  to the knowledge base's, so a bloc the scanner can emit is always accepted

#### Scenario: Every vocabulary bloc carries a source note
- **WHEN** the bundled sovereignty map is loaded
- **THEN** each bloc in the vocabulary has a source note

#### Scenario: The Swiss bloc is accepted in a sovereignty policy allow-list
- **WHEN** a policy's sovereignty block lists `ch` for a classification
- **THEN** the policy loads and flows with sovereignty `ch` pass the sovereignty check

### Requirement: Bundled sovereignty knowledge base
The system SHALL ship a bundled sovereignty map keyed by provider id, covering every provider in
the bundled provider knowledge base, and SHALL allow a per-endpoint-host sovereignty override for
the rare case of a ring-fenced subsidiary under a different sovereign. The map SHALL carry an
`updated` date and a `source` note per bloc. The map is advisory: it SHALL NOT adjudicate whether
a given statute legally applies.

#### Scenario: A bundled provider resolves via the sovereignty map
- **WHEN** a flow is detected for a provider present in the sovereignty map
- **THEN** the flow's sovereignty is the map's value for that provider

#### Scenario: A ring-fenced subsidiary overrides the provider sovereignty
- **WHEN** a provider KB entry defines a host-level `sovereignty` override
- **THEN** a flow to that host resolves to the overridden sovereignty, taking precedence over the provider-level value

### Requirement: Aggregators and custom endpoints resolve to unknown sovereignty
A multi-provider aggregator/router library, and a custom OpenAI-compatible endpoint whose host is not in the knowledge base, SHALL resolve to sovereignty `unknown`, because the destination provider — and thus its sovereign — is selected at runtime and cannot be statically determined. Such flows MUST be governed by the `on_unknown` policy setting.

#### Scenario: An aggregator's sovereignty is unknown
- **WHEN** a flow is detected for litellm, langchain, or openrouter
- **THEN** the flow's sovereignty is `unknown`

#### Scenario: A custom endpoint's sovereignty is unknown
- **WHEN** a flow is detected to a host not in the knowledge base and not a loopback host
- **THEN** the flow's sovereignty is `unknown`

### Requirement: Loopback flows resolve to local sovereignty
A loopback or self-hosted inference endpoint SHALL resolve to sovereignty `local`, because no
external government can compel disclosure of data that never leaves the operator's own host.

#### Scenario: A local inference server has local sovereignty
- **WHEN** a flow is detected to `http://localhost:8080` or to the Ollama provider
- **THEN** the flow's sovereignty is `local`

### Requirement: User-supplied sovereignty overrides
The system SHALL merge a user-supplied sovereignty map with the bundled one: user entries add to
the bundled providers and, on a provider-id conflict, take precedence. A user-supplied
per-endpoint-host sovereignty SHALL take precedence over any bundled or provider-level value.

#### Scenario: A user overrides a provider's sovereignty
- **WHEN** a user-supplied sovereignty map defines a sovereignty for a provider id that also exists in the bundled map
- **THEN** the user-supplied sovereignty takes precedence for that provider

#### Scenario: A user adds a sovereignty for a custom provider
- **WHEN** a user-supplied sovereignty map defines a sovereignty for a provider not in the bundled map
- **THEN** flows for that provider resolve to the user-supplied sovereignty


### Requirement: Observability sovereignty follows the demonstrated operator
Documented Langfuse Cloud and LangSmith SaaS endpoints SHALL resolve to advisory sovereignty `us`, independently of their physical residency. SDK-only detections and custom or runtime-resolved destinations SHALL retain sovereignty `unknown`; loopback SHALL retain the existing `local` behavior. The mapping SHALL record Langfuse's ClickHouse/Langfuse GmbH mixed contracting caveat and SHALL NOT adjudicate which statute applies to a particular flow.

#### Scenario: Langfuse hosted EU endpoint has US sovereignty
- **WHEN** a flow to `cloud.langfuse.com` resolves to residency `ie`
- **THEN** its sovereignty is `us`

#### Scenario: LangSmith regional SaaS retains US sovereignty
- **WHEN** flows resolve to LangSmith's Netherlands or Australia hosted endpoints
- **THEN** their sovereignty is `us` while their residencies remain `nl` and `au`

#### Scenario: SDK-only usage has no inferred operator
- **WHEN** only a Langfuse or LangSmith SDK import is detected
- **THEN** sovereignty is `unknown`

#### Scenario: Custom self-hosted destination has no inferred operator
- **WHEN** an explicit observability key declares an unmapped non-loopback host or runtime-resolved value
- **THEN** sovereignty is `unknown`
