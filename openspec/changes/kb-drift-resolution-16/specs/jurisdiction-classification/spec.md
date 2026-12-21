# Spec Delta: jurisdiction-classification

## ADDED Requirements

### Requirement: Anthropic-managed Claude on Google Cloud resolves as a distinct provider

The bundled KB SHALL classify `claude.googleapis.com` as `anthropic_google_cloud`, with residency
`unknown` and sovereignty `us`. It SHALL remain distinct from Vertex AI and SHALL NOT duplicate
Anthropic's shared SDK coordinates.

#### Scenario: Anthropic-managed global host does not claim US inference

- **WHEN** a flow references `https://claude.googleapis.com/v1/projects/example/locations/global/workspaces/example/invoke/v1/messages`
- **THEN** it resolves to `anthropic_google_cloud`, residency `unknown`, and sovereignty `us`

#### Scenario: Anthropic-managed Claude remains distinct from Vertex AI

- **WHEN** the `anthropic_google_cloud` and `vertex_ai` entries are compared
- **THEN** only the former contains `claude.googleapis.com`, only the latter contains
  `aiplatform.googleapis.com`, and the shared `anthropic` SDK remains mapped only to `anthropic`

### Requirement: Bivia resolves through its documented host and SDKs

The bundled KB SHALL classify Bivia as `bivia` with `api.articul8.ai`, Python key `bivia`, npm key
`@articul8/bivia`, residency `unknown`, and sovereignty `us`. No JVM/.NET key SHALL be invented.

#### Scenario: Bivia host resolves without inferred hosting residency

- **WHEN** a flow references `https://api.articul8.ai/bivia/decide`
- **THEN** it resolves to `bivia`, residency `unknown`, and sovereignty `us`

#### Scenario: Documented Bivia packages resolve

- **WHEN** Python `bivia` or npm `@articul8/bivia` is detected
- **THEN** either resolves to provider `bivia`, while the drift SDK check accepts the documented
  absence of official JVM/.NET SDKs
