# Proposal: kb-drift-resolution-13

## Why

The live 2026-11-30 drift run reports two provider aliases and nine uncovered model IDs. Review
also found that the broad `perplexity/` mapping and first-party provider default misclassify
third-party models now served by Perplexity Orchestrator, so a zero-gap drift summary alone would
hide incorrect provenance.

## What Changes

- Record `huawei_maas` as an alias of the existing `huawei_modelarts` provider and
  `perplexity_orchestrator` as an alias of `perplexity`; do not create duplicate host entries.
- Replace the broad `perplexity/` US mapping with source-backed model resolution through the
  underlying developer namespaces. Keep explicit Perplexity Sonar and `pplx-` mappings, remove the
  Perplexity provider-level default, and leave ambiguous unbound flows `unknown`.
- Add anchored ByteDance `cn` mappings for the three Seedream and three Dola Seedream IDs.
- Acknowledge Nace Parse effort levels as exact document-processing residue, not model weights.
  Classify Perplexity search, presets, and automatic routing without assigning them model lineage.
  Acknowledge the new Pruna lip-sync endpoint as exact unknown-lineage residue; its documentation
  does not identify a base checkpoint or bind it to the sibling Avatar endpoint's MiniMax H3 stack.
- Update the Perplexity provider note, advance the provenance review date, and add regression tests
  for direct API forms, LiteLLM-qualified forms, first-party models, near-misses, exact residue,
  and the removed provider default.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `model-provenance`: reconcile wave-13 models and ensure Perplexity's multi-vendor catalog resolves
  by model developer rather than by the hosting provider.

## Impact

Update `provenance.json`, the Perplexity note in `providers.json`, `kb_drift_aliases.json`, and
focused tests. Provider/model/sovereignty/staleness sections should converge to zero; the standing
116-entry data-practice backlog remains unchanged. No dependencies or network access are added to
the scanner.

## Non-goals

- No duplicate Huawei or Perplexity provider entries and no new endpoint-detection behavior.
- No inferred lineage for Nace Parse, search products, presets, or automatic model routing.
- No curation of the existing data-practice backlog.
- No changes to acknowledged residue outside the reviewed wave, and no release in this change.
