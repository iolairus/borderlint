# Proposal: kb-drift-resolution-18

## Why

The live 2027-01-02 drift run for issue #39 reports seven uncovered model IDs in five families and
stale review dates for `arrangements.json` and `regimes.json`. The new models have documented base
lineage or first-party ownership, while two qualified OpenRouter routes currently inherit an
incorrect broad Perplexity/`us` result.

## What Changes

- Resolve Perplexity Guardian 1 Decider to Alibaba/`cn` through its Qwen4 base and Hydra 1 Flash to
  Zhipu AI/`cn` through its GLM-5.3-Flash base. Cover direct, provider-qualified, Orchestrator,
  Hugging Face Hydra, Guardian moving-alias, and more-specific OpenRouter forms.
- Add a trailing-`$` exact-match marker for bundled and user provenance patterns while preserving
  existing prefix matching, longest-match ordering, user precedence, and version normalization.
- Resolve Gnani Evon 3.5 to NVIDIA/`us` through its disclosed Nemotron base, using exact mappings
  for LiteLLM's `gnani/evon-v3.5` and the official `gnani-evon-3.5` API ID.
- Resolve Gradium `stt-translate` to Gradium/`eu` in exact bare and provider-qualified forms.
- Resolve Oathbreaker Hy4.1 Flash to Tencent/`cn` and Muse Glimmer 1.5 to Meta/`us`, naming
  Oathbreaker's abliteration and preserving the existing unqualified base-family mappings.
- Re-review the official legal references and advance `arrangements.json`, `regimes.json`, and
  `provenance.json` review dates to 2027-01-02 without changing legal content.
- Add regressions for all seven current IDs, documented alternate forms, longest-match overrides,
  and near-misses. Add no provider defaults or residue entries.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `model-provenance`: exact-pattern matching plus seven attributable wave-18 IDs and their bounded
  direct and qualified forms.

## Impact

Update `borderlint/kb.py`, the matching docstring in `borderlint/detect.py`, `provenance.json`,
`arrangements.json`, `regimes.json`, and `tests/test_borderlint.py`. Provider count remains 152; the
expected post-change envelope is zero
actionable findings, 863 acknowledged residue IDs, and 126 standing data-practice gaps. No dependency
or scanner changes.

## Non-goals

- No guessed lineage, broad Gnani/Gradium family mappings, provider defaults, or residue prefixes.
- No provider, endpoint, sovereignty, SDK, data-practice curation, or other matcher changes.
- No unrelated residue review or release in this change.
