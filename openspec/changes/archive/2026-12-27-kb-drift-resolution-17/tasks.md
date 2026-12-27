# Tasks: kb-drift-resolution-17

## 1. Add standalone providers and route boundaries

- [x] 1.1 Add CoreWeave, Cysuo, Eevo, and Oathbreaker with the D1 fields and 2026-12-27 review dates; verify JSON loading, endpoint classification, sovereignty, conservative residency, and Eevo's EU-host override in focused tests (specs: provider destination requirements)
- [x] 1.2 Add the `ollama_chat` alias, Cysuo npm coordinate, and drift-only JVM/.NET exemption; verify Ollama remains a single local provider, Cysuo package detection works, and SDK drift checks pass without inferred packages (spec: route aliases and SDK boundaries; design D1)

## 2. Reconcile OpenCode and the reviewed model IDs

- [x] 2.1 Add path-scoped OpenCode Console, narrow Go to its longer API path, correct both to unknown residency, and update every README provider count from 147 to 152; verify Console/Go precedence, non-API exclusions, provider counts, and documentation regression checks (spec: OpenCode endpoint paths; design D2, D6)
- [x] 2.2 Add Eevo/Upright, EmpirioLabs/Baidu, and Oathbreaker base-lineage patterns and Eevo's first-party default; verify all 15 current IDs, direct/qualified/later forms, labels, defaults, and near-misses in parameterized tests (specs: Eevo, Unlimited, Oathbreaker, multi-vendor defaults; design D1, D3, D4)
- [x] 2.3 Add the four OpenCode attributable mappings and three exact stealth-model residue reasons; verify all seven current IDs, direct/qualified forms, `recursive/flint-v1.1`, BGE-M3 suffixed derivatives, Sonic 3.5/3.6 and qualified 3.5, Flint 1.2/Sonic 4 exclusions, unchanged existing OpenCode catalog coverage, future-variant actionability, and absence of provider defaults or broad residue prefixes (specs: OpenCode attributable models, stealth residue, multi-vendor defaults; design D5)

## 3. Verify the complete reconciliation

- [x] 3.1 Run JSON/load checks, focused and full pytest suites, strict change and all-spec validation, `git diff --check`, and real CLI scans for every new provider and all reviewed model forms; confirm all pass and no unrelated files change (design D6)
- [x] 3.2 Run the live drift check and confirm zero actionable providers, model families, sovereignty gaps, stale KBs, SDK gaps, and stale data-practice entries, with exactly 857 acknowledged residue IDs and 126 standing data-practice gaps for the reviewed snapshot (design D6)
