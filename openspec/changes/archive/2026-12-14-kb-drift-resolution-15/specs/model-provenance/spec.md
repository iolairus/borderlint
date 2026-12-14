# model-provenance Delta

## ADDED Requirements

### Requirement: Wave-15 Amazon Ergo Orchestrator routes resolve provenance

Perplexity Orchestrator Amazon Ergo references SHALL resolve to Amazon, bloc `us`, in both the
direct `amazon/ergo-` API form and the LiteLLM-qualified
`perplexity_orchestrator/amazon/ergo-` form. Existing Bedrock `amazon.ergo-` assignments SHALL
remain unchanged. No bare `ergo-` pattern or Perplexity provider-level default SHALL be introduced.

#### Scenario: Direct and qualified Orchestrator Ergo references resolve to Amazon

- **GIVEN** Perplexity documents `amazon/ergo-1.0` as an Orchestrator model ID
- **WHEN** `amazon/ergo-1.0` and `perplexity_orchestrator/amazon/ergo-1.0` are matched or evaluated
  by the coverage check
- **THEN** both resolve to Amazon/`us`

#### Scenario: Bedrock Ergo assignments remain stable

- **GIVEN** wave 14 assigned Bedrock Ergo to Amazon/`us`
- **WHEN** `amazon.ergo-1.0`, `global.amazon.ergo-1.0`, or `us.amazon.ergo-1.0` is matched
- **THEN** the existing Amazon/`us` result remains unchanged

#### Scenario: Incomplete and unqualified Ergo names stay unknown

- **GIVEN** no bare Ergo family has been reviewed
- **WHEN** `amazon/ergo` or `ergo-1.0` is matched
- **THEN** neither gains provenance through a wave-15 pattern

### Requirement: Wave-15 SubQ Savant routes resolve provenance

SubQ Savant references SHALL resolve to Subquadratic, bloc `us`, through the anchored
`subq-savant-` family. This SHALL cover direct API IDs, the current OpenCode Go free route, and
later Savant versions. Other SubQ families SHALL remain unassigned, and OpenCode Go SHALL NOT gain
a provider-level provenance default.

#### Scenario: Direct and OpenCode Go Savant references resolve to Subquadratic

- **GIVEN** Subquadratic identifies Savant as its first-party model
- **WHEN** `subq-savant-1.4`, `subq-savant-2.0`, and
  `opencode_go/subq-savant-1.4-free` are matched or evaluated by the coverage check
- **THEN** all three resolve to Subquadratic/`us`

#### Scenario: Other SubQ families and incomplete names stay reviewable

- **GIVEN** this wave reviewed Savant but not the Snap family
- **WHEN** `subq-savant` or `opencode_go/subq-snap-1.3` is matched or evaluated
- **THEN** neither inherits Savant provenance and the Snap route remains actionable
