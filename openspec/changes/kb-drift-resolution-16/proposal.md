# Proposal: kb-drift-resolution-16

## Why

The live 2026-12-21 drift run for issue #39 reports two uncovered providers and five model IDs in
four families. Anthropic-managed Claude on Google Cloud and Articul8 Bivia need provider coverage;
Bivia and PixVerse V7 need provenance. Zoom's two Voice Agent IDs are configurable service routes,
not fixed model families.

## What Changes

- Add **Claude on Google Cloud (Anthropic managed)** with `claude.googleapis.com`, `unknown`
  default residency, and `us` sovereignty. Keep it distinct from Google-managed Vertex AI and do
  not infer US inference from a host whose default is global.
- Add **Bivia by Articul8** with its documented API host and Python/npm SDK keys, `unknown`
  residency, and `us` sovereignty. Record why no JVM/.NET SDK key is added.
- Resolve Bivia's two catalog IDs to Articul8 AI/`us`, including the direct `dec-1` API form.
  Resolve PixVerse's owner-qualified V-series to PixVerse (AIVORA PTE. LTD.)/`sg`, including the
  Replicate V7 route.
- Add first-party `us` provenance defaults for Anthropic-managed Claude and Bivia. Leave Zoom's
  standard and bring-your-own-model Voice Agent routes unassigned as exact, source-backed residue
  because session configuration can select Zoom's Gemma 4 default, OpenAI, or Anthropic.
- Advance touched KB review dates, update the provider count from 145 to 147, and add regression
  tests for all reviewed IDs, provider fields, direct and qualified forms, and near-misses.
- Clean placeholder Purpose sections and over-long requirement text across the current specs without
  changing their specified behavior, so strict all-spec validation passes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `jurisdiction-classification`: two new providers with documented SDKs, hosts, residency, and
  sovereignty.
- `model-provenance`: Bivia and PixVerse coverage, two first-party defaults, and exact Zoom
  dynamic-route residue.

## Impact

Update provider, sovereignty, provenance, drift-suppression, README, and test files. Actionable
provider, model, sovereignty, staleness, and SDK sections should return to zero. Acknowledged
residue becomes 841 IDs and the standing data-practice backlog becomes 121; no facts will be
invented to fill it. No runtime dependency or scanner network access changes.

## Non-goals

- No guessed hosting country, model lineage, SDK coordinate, or generic model/residue prefix.
- No duplicate SDK mapping for Anthropic's shared package and no Vertex AI behavior changes.
- No data-practice curation, unrelated residue review, matcher changes, or release in this change.
