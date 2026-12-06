# Tasks: kb-drift-resolution-14

## 1. Providers and service residue

- [x] 1.1 Add Lyceum, Seltz, and Zoom AI Services with the documented categories, SDK keys, hosts,
      residency, sovereignty, and notes in design D1; advance provider and sovereignty review dates
      (spec: Wave-14 providers resolve documented destinations)
- [x] 1.2 Add exact, dated, source-backed residue for three Seltz search IDs, Zoom automatic routing,
      and three Zoom add-on features; add no generic or whole-provider residue (design D4; spec:
      Wave-14 service operations and dynamic routing remain unassigned)
- [x] 1.3 Test provider endpoint/SDK detection, category, residency, and sovereignty, including the
      distinction between undisclosed hosted residency and US sovereignty (design D1, D5)

## 2. Provenance reconciliation

- [x] 2.1 Add anchored Amazon Ergo, Gnani Timbre, Zoom Scribe, and qualified Zoom Whisper mappings
      with the developers and blocs in design D2; add no new provider default or bare Whisper pattern
      (spec: Wave-14 Amazon, Gnani, and Zoom models resolve provenance)
- [x] 2.2 Add the three Jina v3 mappings with their named base and component lineage, retain the
      existing v3.5 and unbound-provider behavior, and advance the provenance review date (design D3;
      spec: Jina v3 models resolve through disclosed base lineage)
- [x] 2.3 Parameterize all 27 actionable upstream IDs by expected outcome; test all 12 Scribe IDs,
      both Amazon profiles, both Timbre versions, direct API forms, and all seven exact residue IDs
      (design D2–D5)
- [x] 2.4 Test all 14 Lyceum catalog IDs as covered without duplicate patterns or a provider default;
      test Jina m0/v3/v3.5 consistency, generic near-misses, future residue variants, and unchanged
      Jina EU default (specs: Lyceum catalog, Jina v3, and modified wave-10 requirements)

## 3. Documentation and verification

- [x] 3.1 Update the two README provider counts from 142 to 145; parse every edited JSON file, load
      the bundled KB, run focused wave-14 tests, and run the full pytest suite (design D5)
- [x] 3.2 Re-run `scripts/kb_drift.py` against live upstream data: require zero actionable providers,
      model families, sovereignty gaps, stale KBs, SDK gaps, and stale data-practice entries; confirm
      only acknowledged residue and 119 standing data-practice gaps remain (design D5)
- [x] 3.3 Run `openspec validate kb-drift-resolution-14 --strict` and `git diff --check`; review the
      final diff for guessed residency or lineage, generic stems, conflicting requirements, and
      out-of-scope data-practice curation (design D3–D5)
