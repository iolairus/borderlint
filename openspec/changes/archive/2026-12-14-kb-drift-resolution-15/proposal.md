# Proposal: kb-drift-resolution-15

## Why

The live 2026-12-14 drift run reports two uncovered model IDs. Amazon Ergo already has US
provenance for its Bedrock identifier, but Perplexity Orchestrator exposes the same model through a
different namespace. SubQ Savant 1.4 Free is a new OpenCode Go route to Subquadratic's first-party
model and has no provenance mapping.

## What Changes

- Resolve Perplexity Orchestrator's Amazon Ergo route to Amazon/`us`, including its direct API form,
  without weakening the existing Bedrock mapping.
- Resolve SubQ Savant API and OpenCode Go free-route identifiers to Subquadratic/`us`, without
  extending the assignment to other SubQ families.
- Advance the provenance review date and add regression tests for both upstream IDs, direct API
  forms, later family versions, and near-misses. Add no provider entry, provider default, or residue.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `model-provenance`: resolve the wave-15 Amazon Ergo and SubQ Savant routes through their
  documented developers.

## Impact

Update `borderlint/data/provenance.json` and `tests/test_borderlint.py`. All actionable provider,
model-family, sovereignty, staleness, and SDK sections should return to zero. The acknowledged
residue remains 829 IDs and the standing data-practice backlog remains 119. No dependencies or
network access are added to the scanner.

## Non-goals

- No provider additions, endpoint-detection changes, matcher changes, or release in this change.
- No generic `ergo`, `subq`, or provider-wide mappings and no inferred lineage.
- No data-practice curation, unrelated residue review, or changes to existing Bedrock assignments.
