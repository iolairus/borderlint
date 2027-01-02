# Spec Delta: model-provenance

## ADDED Requirements

### Requirement: Exact provenance patterns match normalized model IDs

A trailing `$` in a bundled or user provenance pattern SHALL require equality with a complete
normalized model candidate. Patterns without the marker SHALL retain prefix behavior. Exact matching
SHALL preserve existing user-over-bundled precedence, longest-match ordering, and supported `@`
version-suffix normalization.

#### Scenario: Exact patterns reject arbitrary suffixes and accept supported version pins

- **WHEN** `stt-translate$` is installed and `stt-translate`, `stt-translate@latest`, or
  `stt-translate-v2` is matched
- **THEN** the first two forms resolve through the exact mapping while the arbitrary suffix does not

#### Scenario: User exact patterns retain override precedence

- **WHEN** bundled and user provenance define the same exact pattern with different results
- **THEN** the user result wins for the exact model ID

#### Scenario: Existing prefix patterns remain unchanged

- **WHEN** an unmarked version-bounded family pattern is matched against a model ID beginning with
  that pattern
- **THEN** prefix matching and longest-match ordering continue to apply

### Requirement: Wave-18 Guardian models inherit Qwen provenance

Guardian 1 Decider and its current moving alias SHALL resolve to Alibaba/`cn`, naming Perplexity's
post-training. Bare, Perplexity-qualified, and longer OpenRouter Guardian forms SHALL agree; later
major versions SHALL remain reviewable.

#### Scenario: Guardian current version and alias resolve by base model

- **WHEN** `guardian-1-decider`, `perplexity/guardian-1-decider`,
  `openrouter/perplexity/guardian-1-decider`, `guardian-decider-latest`,
  `perplexity/guardian-decider-latest`, or `openrouter/perplexity/guardian-decider-latest` is matched
- **THEN** each resolves to Alibaba/`cn` with an organisation naming Perplexity's Guardian
  post-training

#### Scenario: Guardian longest-match and version boundaries apply

- **WHEN** `openrouter/perplexity/sonar`, `guardian-2-decider`, or bare `guardian` is matched
- **THEN** Sonar retains Perplexity/`us`, while the later Guardian major version and incomplete name
  gain no wave-18 mapping

### Requirement: Wave-18 Hydra models inherit GLM provenance

Hydra 1 Flash SHALL resolve to Zhipu AI/`cn`, naming Perplexity's post-training. Bare, API,
Orchestrator, Hugging Face, and longer OpenRouter forms SHALL agree; later major versions SHALL
remain reviewable.

#### Scenario: Both current Hydra catalog routes and documented alternates resolve

- **WHEN** `perplexity/perplexity/hydra-1-flash`,
  `perplexity_orchestrator/perplexity/hydra-1-flash`, `hydra-1-flash`,
  `perplexity/hydra-1-flash`, `perplexity-ai/hydra-1-flash`, or
  `openrouter/perplexity/hydra-1-flash` is matched or evaluated by the coverage check
- **THEN** each resolves to Zhipu AI/`cn` with an organisation naming Perplexity's Hydra
  post-training

#### Scenario: Hydra longest-match and version boundaries apply

- **WHEN** `openrouter/perplexity/sonar`, `hydra-2-flash`, or bare `hydra` is matched
- **THEN** Sonar retains Perplexity/`us`, while the later Hydra major version and incomplete name
  gain no wave-18 mapping

### Requirement: Wave-18 Gnani Evon 3.5 inherits Nemotron provenance

The exact IDs `gnani/evon-v3.5` and `gnani-evon-3.5` SHALL resolve to NVIDIA/`us`, naming Gnani's
Evon 3.5 post-training. Other Evon versions and unbound Gnani flows SHALL NOT inherit this result.

#### Scenario: LiteLLM and official API forms resolve to the base developer

- **WHEN** `gnani/evon-v3.5` or `gnani-evon-3.5` is matched
- **THEN** each resolves to NVIDIA/`us` with an organisation naming Gnani AI's Evon 3.5 post-training

#### Scenario: Other Evon versions remain unassigned

- **WHEN** `gnani/evon-v3.3`, `gnani/evon-v4.0`, `gnani-evon-4.0`, bare `evon-v3.5`, or an unbound
  `gnani` flow is evaluated
- **THEN** none gains NVIDIA provenance through a wave-18 mapping or provider default

### Requirement: Wave-18 Gradium translating STT resolves to its first-party developer

The exact IDs `stt-translate` and `gradium/stt-translate` SHALL resolve to Gradium/`eu`. Generic STT
names, future translation versions, and unbound Gradium flows SHALL NOT inherit this result.

#### Scenario: Bare and qualified translation models resolve

- **WHEN** `stt-translate` or `gradium/stt-translate` is matched
- **THEN** each resolves to Gradium/`eu`

#### Scenario: Gradium mapping remains exact

- **WHEN** `stt-default`, `stt-translate-v2`, `gradium/stt-translate-v2`, or an unbound `gradium`
  flow is evaluated
- **THEN** none gains Gradium provenance through a wave-18 mapping or provider default

### Requirement: Wave-18 Oathbreaker derivatives retain Tencent and Meta provenance

Oathbreaker Hy4 and Muse Glimmer 1.x forms SHALL resolve respectively to Tencent/`cn` and Meta/`us`,
naming Oathbreaker's abliteration. Qualified and distinctive Oathbreaker-prefixed forms SHALL agree;
existing unqualified base-family mappings SHALL remain unchanged.

#### Scenario: Both current Oathbreaker routes and direct forms resolve

- **WHEN** `oathbreaker/oathbreaker-hy4.1-flash`, bare `oathbreaker-hy4.1-flash`,
  `oathbreaker/oathbreaker-muse-glimmer-1.5`, or bare `oathbreaker-muse-glimmer-1.5` is matched or
  evaluated by the coverage check
- **THEN** Hy resolves to Tencent/`cn` and Muse to Meta/`us`, each naming Oathbreaker's abliteration

#### Scenario: Existing base forms and derivative boundaries remain distinct

- **WHEN** `hy4.1-flash`, `muse-glimmer-1.5`, `oathbreaker-hy5.0`, or
  `oathbreaker-muse-glimmer-2.0` is matched
- **THEN** the existing base forms retain Tencent/`cn` and Meta/`us` without an Oathbreaker label,
  while both later derivative names gain no wave-18 mapping
