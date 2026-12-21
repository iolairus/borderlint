# Spec Delta: model-provenance

## ADDED Requirements

### Requirement: Wave-16 Bivia decision models resolve provenance

The bundled map SHALL resolve `bivia/bivia` and the dash-anchored `dec-` family to Articul8 AI/`us`.
This SHALL cover both current catalog IDs, direct `dec-1`, and later `dec-` versions without a bare
`bivia` pattern.

#### Scenario: Bivia catalog and direct API forms resolve

- **WHEN** `bivia/bivia`, `bivia/dec-1`, `dec-1`, or `dec-2` is matched or evaluated by the
  coverage check
- **THEN** each resolves to Articul8 AI/`us`

#### Scenario: Incomplete and unrelated decision names stay unassigned

- **WHEN** `bivia`, `dec`, or `decision-1` is matched
- **THEN** none gains provenance through a wave-16 pattern

### Requirement: PixVerse V-series models resolve through their owner namespace

The bundled map SHALL resolve the owner-qualified `pixverse/pixverse-v` family to PixVerse (AIVORA
PTE. LTD.)/`sg`, including Replicate-hosted forms. No bare `pixverse-` or Replicate default SHALL
be introduced.

#### Scenario: Current and later PixVerse V-series routes resolve

- **WHEN** `pixverse/pixverse-v7`, `replicate/pixverse/pixverse-v7`, or
  `replicate/pixverse/pixverse-v8` is matched or evaluated by the coverage check
- **THEN** each resolves to PixVerse (AIVORA PTE. LTD.)/`sg`

#### Scenario: Other publishers and incomplete names stay unassigned

- **WHEN** `pixverse-v7`, `pixverse/vision-1`, or `replicate/other/pixverse-v7` is matched
- **THEN** none gains provenance through the wave-16 PixVerse pattern

### Requirement: Wave-16 first-party providers resolve unbound flows

Unbound flows on `anthropic_google_cloud` and `bivia` SHALL resolve to provenance `us` through
first-party defaults. Existing providers and Zoom AI Services SHALL retain their current defaults.

#### Scenario: New first-party defaults apply without model references

- **WHEN** an unbound flow on either `anthropic_google_cloud` or `bivia` is resolved
- **THEN** its provenance is `us`

#### Scenario: Zoom's multi-model catalog retains unknown provenance

- **WHEN** an unbound flow on `zoom_ai` is resolved
- **THEN** its provenance remains `unknown` and no provider default is added

### Requirement: Wave-16 Zoom Voice Agent routes remain unassigned

The exact IDs `zoom_ai/voice-agent` and `zoom_ai/voice-agent-byol` SHALL remain without fixed
model provenance and SHALL be acknowledged individually as configurable service routes. No generic
Voice Agent or Zoom residue prefix SHALL be added.

#### Scenario: Both configurable Voice Agent routes are acknowledged

- **GIVEN** Zoom defaults to Gemma 4 but permits caller-selected OpenAI or Anthropic models
- **WHEN** the drift check evaluates `zoom_ai/voice-agent` and `zoom_ai/voice-agent-byol`
- **THEN** each has no provenance match and is counted only as exact, dated, source-backed residue

#### Scenario: Future Voice Agent routes remain reviewable

- **WHEN** the drift check evaluates `zoom_ai/voice-agent-pro` or `zoom_ai/voice-agent-byol-v2`
- **THEN** neither exact residue entry acknowledges it and it remains actionable
