# Proposal: kb-drift-resolution-17

## Why

The live 2026-12-27 drift run for issue #39 reports six uncovered provider names and 22 model IDs in
nine families. The current KB also conflates OpenCode Console with OpenCode Go despite their distinct
API paths and multi-region hosting.

## What Changes

- Add **CoreWeave**, **Cysuo**, **Eevo**, **Oathbreaker**, and **OpenCode Console** with documented
  API destinations and conservative residency. Assign sovereignty `us`, `cn`, `eu`, `us`, and `us`
  respectively; alias LiteLLM's `ollama_chat` adapter to the existing Ollama provider.
- Path-scope OpenCode Console under `opencode.ai/inference/` and Go under
  `opencode.ai/inference/go`. Keep both as multi-vendor aggregators with `unknown` residency because
  requests may be hosted in the US or EU; retain `us` sovereignty and no provider default.
- Resolve five Eevo IDs to Upright/`eu` and add Eevo's first-party default. Resolve both EmpirioLabs
  Unlimited models to Baidu/`cn`, and eight Oathbreaker derivatives to their disclosed DeepSeek,
  Zhipu, Moonshot, or Alibaba base developers, all `cn`, naming Oathbreaker's abliteration.
- Resolve OpenCode Amazon Ergo to Amazon/`us`, BGE-M3 to BAAI/`cn`, Flint 1.1 to Recursive/`us`, and
  Sonic 3.x to Cartesia/`us`. Keep Big Pickle and both Iceman routes unassigned as three exact,
  source-backed residue entries.
- Advance touched KB review dates, update provider counts from 147 to 152, and add regression tests
  for every reviewed ID, endpoint boundary, direct and qualified form, and near-miss.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `jurisdiction-classification`: five new providers, one route alias, and OpenCode path/residency
  corrections.
- `model-provenance`: 19 attributable model IDs, one first-party default, and three exact residue
  entries.

## Impact

Update provider, sovereignty, provenance, drift-suppression, README, and test files. The snapshot's
expected post-change envelope is zero actionable findings, 857 acknowledged residue IDs, and 126
standing data-practice gaps. No runtime dependency or scanner network-access change.

## Non-goals

- No guessed hosting country, legal entity, model lineage, SDK coordinate, or generic residue prefix.
- No curation of the standing data-practice backlog or unrelated residue review.
- No matcher changes, duplicate coverage for already-resolved catalog IDs, or release in this change.
