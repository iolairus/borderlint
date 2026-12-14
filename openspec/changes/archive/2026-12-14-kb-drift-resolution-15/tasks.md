# Tasks: kb-drift-resolution-15

## 1. Provenance reconciliation

- [x] 1.1 Add the anchored `amazon/ergo-` and `subq-savant-` mappings with the developers and blocs
      in design D1–D2, retain the existing Bedrock Ergo mappings, and advance only the provenance
      review date (specs: Wave-15 Amazon Ergo and SubQ Savant routes)
- [x] 1.2 Test both current upstream IDs, direct Amazon and SubQ API forms, later Savant versions,
      and unchanged Bedrock Ergo profiles (design D1–D3)
- [x] 1.3 Test incomplete names, bare Ergo, and SubQ Snap boundaries; assert no generic patterns,
      provider defaults, provider additions, or residue entries were added (design D1–D3)

## 2. Verification

- [x] 2.1 Parse the edited JSON, load the bundled KB, run focused wave-15 tests, the full pytest
      suite, and real CLI inventory and policy scans (design D3)
- [x] 2.2 Re-run `scripts/kb_drift.py` against live upstream data: require zero actionable
      providers, model families, sovereignty gaps, stale KBs, SDK gaps, and stale data-practice
      entries; confirm 829 acknowledged residue IDs and 119 standing data-practice gaps (design D3)
- [x] 2.3 Run `openspec validate kb-drift-resolution-15 --strict`,
      `openspec validate --all --strict`, and `git diff --check`; review the final diff for guessed
      lineage, broad stems, provider defaults, conflicting requirements, and unrelated edits
      (design D1–D3)
