# Tasks: kb-drift-resolution-18

## 1. Resolve the Perplexity derivative families

- [x] 1.1 Add the D1 Guardian 1 and current moving-alias mappings; run focused tests proving all six bare/qualified/OpenRouter forms resolve to Alibaba/`cn` with Perplexity post-training, Sonar remains Perplexity/`us`, and Guardian 2/incomplete names stay unassigned (spec: Guardian models; design D1)
- [x] 1.2 Add the D2 Hydra 1 mappings; run focused tests proving both current catalog IDs and all four documented alternate forms resolve to Zhipu AI/`cn` with Perplexity post-training, the OpenRouter override wins, and Hydra 2/incomplete names stay unassigned (spec: Hydra models; design D2)

## 2. Add exact matching, resolve provider families, and refresh reviewed KBs

- [x] 2.1 Implement the D0 trailing-`$` exact marker for bundled and user provenance patterns; run focused tests for exact equality, arbitrary suffix rejection, supported `@` versions, user exact overrides, literal `$` rejection, and unchanged prefix and longest-match behavior (spec: Exact provenance patterns; design D0)
- [x] 2.2 Add the exact Evon 3.5 and Gradium STT mappings; run focused tests for both official/LiteLLM Evon forms, both Gradium forms, NVIDIA/`us` and Gradium/`eu` labels, other-version exclusions, and unchanged unknown provider defaults (specs: Gnani Evon and Gradium STT; design D3, D4)
- [x] 2.3 Add the D5 Oathbreaker Hy4 and Muse Glimmer 1.x mappings; run focused tests for both current upstream IDs, distinctive bare forms, Tencent/`cn` and Meta/`us` labels, unchanged direct base mappings, later-version exclusions, and no Oathbreaker default (spec: Oathbreaker derivatives; design D5)
- [x] 2.4 Reconfirm the D6 legal-source review, leave legal content unchanged, and set `provenance.json`, `arrangements.json`, and `regimes.json` review dates to 2027-01-02; run focused metadata, regime, and arrangement tests and confirm provider count remains 152 with no suppression-file edit (design D6)

## 3. Verify the complete reconciliation

- [x] 3.1 Run JSON/load checks, focused and full pytest suites, strict change and all-spec validation, `git diff --check`, and real CLI scans for every current and documented alternate form; confirm all pass and no unrelated files change (design D6)
- [x] 3.2 Run the live drift check and confirm zero actionable providers, model families, sovereignty gaps, stale KBs, SDK gaps, and stale data-practice entries, with exactly 863 acknowledged residue IDs and 126 standing data-practice gaps for the reviewed snapshot (design D6)
