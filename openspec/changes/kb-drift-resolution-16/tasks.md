# Tasks: kb-drift-resolution-16

## 1. Add the reviewed providers

- [x] 1.1 Add `anthropic_google_cloud` and `bivia` to the provider and sovereignty KBs with the D1/D2 fields and 2026-12-21 review dates; verify JSON loading, 147-provider counts, endpoint classification, sovereignty, and conservative residency in focused tests (specs: both provider requirements)
- [x] 1.2 Add Bivia's documented Python/npm coordinates and drift-only JVM/.NET exemption without duplicating Anthropic's shared SDK; verify SDK detection, existing Anthropic/Vertex boundaries, and drift SDK checks in focused tests (design D1, D2)

## 2. Reconcile the reviewed model IDs

- [x] 2.1 Add the Bivia and PixVerse patterns and the two first-party defaults to the provenance KB with review date 2026-12-21; verify every current ID, direct/qualified/later forms, defaults, and near-misses in parameterized tests (specs: Bivia, PixVerse, first-party defaults; design D1–D3)
- [x] 2.2 Add exact dated residue reasons for both configurable Zoom Voice Agent routes; verify both remain unmatched, future variants stay actionable, and no generic Zoom/Voice Agent mapping or prefix exists (spec: Zoom Voice Agent routes; design D4)

## 3. Verify the complete reconciliation

- [x] 3.1 Update both README provider counts from 145 to 147 and verify the documentation/count regression checks pass (design D5)
- [x] 3.2 Clean every placeholder Purpose and over-long requirement warning in the current specs without changing specified behavior, splitting inline-code literals, or adding generic scenarios; confirm strict all-spec validation and spec review pass (design D6)
- [x] 3.3 Run JSON/load checks, focused and full pytest suites, strict change and all-spec validation, `git diff --check`, and real CLI scans for both new endpoints and all reviewed model forms; confirm all pass and no unrelated files change (design D5, D6)
- [x] 3.4 Run the live drift check and confirm zero actionable providers, model families, sovereignty gaps, stale KBs, SDK gaps, and stale data-practice entries, with exactly 841 acknowledged residue IDs and 121 standing data-practice gaps (design D5)
