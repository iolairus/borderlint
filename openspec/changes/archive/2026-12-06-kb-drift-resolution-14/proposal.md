# Proposal: kb-drift-resolution-14

## Why

The live 2026-12-06 drift run reports three uncovered providers and 11 model families comprising
27 actionable IDs. Source review also corrects a wave-10 assumption: `jina-reranker-v3` documents a
Qwen3 base, so it must inherit Alibaba/`cn` rather than remain under Jina's first-party EU default.

## What Changes

- Add **Lyceum**, **Seltz**, and **Zoom AI Services** with documented SDKs and API hosts. Lyceum
  resolves to EU residency and sovereignty. Seltz and Zoom retain `unknown` hosted residency because
  their public API documentation gives no static processing location; their sovereignty is `us`.
- Resolve Lyceum's multi-vendor catalog through existing publisher patterns without a provider
  default. Map Amazon Ergo to Amazon/`us`, Gnani Timbre to Gnani/`in`, and Zoom Scribe to Zoom/`us`.
  Map Zoom's documented Whisper option to OpenAI/`us` only in its qualified route.
- Resolve Jina Embeddings v3 and CLIP v2 through their Meta XLM-RoBERTa text lineage to `us`, naming
  Jina's post-training and CLIP's BAAI EVA02 vision component. Resolve Jina Reranker v3 through its
  Qwen3 base to Alibaba/`cn`, correcting the conflicting wave-10 requirement.
- Record exact non-model residue for three Seltz search tiers, Zoom automatic routing, and three
  Zoom add-on features. Add no generic `search`, `auto`, `whisper`, or provider-wide provenance
  mappings for these services.
- Advance touched KB dates, update the bundled provider count from 142 to 145, and add regression
  tests for every current ID, direct API forms, lineage corrections, and residue boundaries.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `jurisdiction-classification`: three new providers with source-backed hosts, residency, and
  sovereignty.
- `model-provenance`: wave-14 model coverage, the Jina v3 lineage corrections, and exact residue.

## Impact

Update provider, sovereignty, provenance, drift-residue, README, and test files. All actionable
provider/model/sovereignty/staleness sections should converge to zero. The standing data-practice
backlog becomes 119 with the three new providers; no facts will be invented to fill it.

## Non-goals

- No guessed hosting countries, model lineage, SDK coordinates, or provider defaults.
- No matcher changes, broad generic stems, or automatic suppression of future model variants.
- No curation of the existing data-practice backlog, unrelated residue review, or release.
