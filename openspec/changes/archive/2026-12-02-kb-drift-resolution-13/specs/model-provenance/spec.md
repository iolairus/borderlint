# model-provenance Delta

## ADDED Requirements

### Requirement: Perplexity multi-vendor models resolve by developer

Perplexity and Perplexity Orchestrator model references SHALL resolve to the developer of the
selected weights, not to Perplexity by default. The bundled map MUST NOT contain a broad
`perplexity/` mapping or a `perplexity` provider-level default. Existing first-party Sonar and
`pplx-` mappings SHALL remain `us`, and the publisher-qualified `openrouter/perplexity/` mapping
SHALL remain unchanged. An unbound Perplexity flow or an unrecognised third-party model SHALL
keep provenance `unknown`.

#### Scenario: Third-party API-form models resolve to their developers

- **WHEN** API-form model references `perplexity/glm-5.3`,
  `perplexity/deepseek-v4-pro-0813`, `perplexity/kimi-k3`, and
  `perplexity/mistral-7b-instruct` are matched directly, including without LiteLLM's outer route
- **THEN** they resolve respectively to Zhipu AI/`cn`, DeepSeek/`cn`, Moonshot AI/`cn`, and
  Mistral AI/`eu`, never to Perplexity/`us`

#### Scenario: Orchestrator catalog resolves through vendor and family namespaces

- **WHEN** the coverage check evaluates `perplexity_orchestrator/openai/gpt-6-luna`,
  `perplexity_orchestrator/anthropic/claude-haiku-5-5`, and
  `perplexity_orchestrator/perplexity/glm-5.3`
- **THEN** they count as covered through OpenAI/`us`, Anthropic/`us`, and Zhipu AI/`cn`
  respectively

#### Scenario: First-party Perplexity models retain US provenance

- **WHEN** model references `openrouter/perplexity/sonar`, `perplexity/sonar-pro`, and
  `pplx-decider-latest` are matched
- **THEN** each resolves to Perplexity/`us`

#### Scenario: Ambiguous Perplexity flows stay unknown

- **WHEN** an unbound flow on provider `perplexity` has no model reference, or a reference such as
  `perplexity/perplexity/future-model` matches no developer pattern
- **THEN** its provenance is `unknown`; neither a provider default nor a broad `perplexity/`
  mapping assigns `us`

### Requirement: Wave-13 ByteDance image models resolve provenance

The bundled provenance map SHALL resolve the six wave-13 Volcengine image-model IDs through
anchored `seedream-` and `dola-seedream-` family patterns to ByteDance, bloc `cn`. The patterns
SHALL retain their dash anchors and MUST NOT introduce a bare `seedream`, `dola`, or provider-level
Volcengine default.

#### Scenario: Seedream and Dola Seedream references resolve

- **WHEN** references `seedream-4-0-250828`, `seedream-4-5-251128`,
  `seedream-5-0-lite-260128`, `dola-seedream-5-0-flash-260915`,
  `dola-seedream-5-0-pro-260628`, and `dola-seedream-5-5-261028` are matched directly or evaluated
  with their `volcengine/` qualifier by the coverage check
- **THEN** all six resolve to ByteDance, bloc `cn`

#### Scenario: Similar names do not inherit ByteDance provenance

- **WHEN** hypothetical references `seedream`, `seedling-1b`, or `dola-other-model` are matched
- **THEN** none resolves through a wave-13 pattern and each keeps provenance `unknown`

### Requirement: Wave-13 tools and routing products remain unassigned

The system SHALL leave Nace Parse effort IDs, Perplexity search and preset products, and Perplexity
automatic routing without model-weight provenance. The three current Nace IDs SHALL be acknowledged
by exact residue entries; Perplexity non-model products SHALL use exact or product-bounded residue
entries. No generic `parse`, `search`, `preset`, or `auto` model pattern SHALL be added, and future
Nace variants SHALL remain actionable.

#### Scenario: Nace Parse efforts are acknowledged without lineage

- **WHEN** the coverage check evaluates `nace/parse-low`, `nace/parse-medium`, and `nace/parse-high`
- **THEN** each remains without a provenance match and is counted only as exact, source-backed
  document-processing residue

#### Scenario: A future Nace Parse variant remains reviewable

- **WHEN** the coverage check evaluates `nace/parse-ultra`
- **THEN** the exact wave-13 residue entries do not acknowledge it and it remains actionable

#### Scenario: Perplexity non-model products receive no lineage

- **WHEN** references `perplexity/search`, `perplexity/preset/fast-search`, or
  `perplexity_orchestrator/perplexity/auto` are evaluated
- **THEN** none receives Perplexity or selected-model provenance, and any residue classification is
  limited to the named search product, preset namespace, or exact automatic-routing ID

### Requirement: Wave-13 Pruna lip-sync lineage remains unknown

The full key `replicate/prunaai/p-video-2-pro-lipsync` SHALL be acknowledged individually because
Pruna's endpoint documentation identifies no base checkpoint. The sibling Avatar endpoint's MiniMax
H3 lineage MUST NOT transfer to this lip-sync endpoint, and no prefix residue SHALL hide future
variants.

#### Scenario: Current lip-sync endpoint is acknowledged without assigning a bloc

- **WHEN** the drift check evaluates `replicate/prunaai/p-video-2-pro-lipsync`
- **THEN** the exact undisclosed-lineage residue applies and no provenance match is invented

#### Scenario: Future lip-sync variant remains actionable

- **WHEN** the drift check evaluates `replicate/prunaai/p-video-2-pro-lipsync-v2`
- **THEN** the exact residue entry does not acknowledge it
