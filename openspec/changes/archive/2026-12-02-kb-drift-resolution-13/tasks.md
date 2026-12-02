# Tasks: kb-drift-resolution-13

## 1. Provider aliases and non-model residue

- [x] 1.1 Add `huawei_maas` → `huawei_modelarts` and `perplexity_orchestrator` → `perplexity` to the
      drift aliases; update Perplexity's provider note and review date, and test that both aliases
      validate and suppress only the provider-gap entries (design D1)
- [x] 1.2 Add exact Nace Parse residue, exact Perplexity search/auto residue, and the bounded
      `perplexity/preset/` residue with dated source-backed reasons; test classification and future
      Nace variant behavior (design D4; spec: Wave-13 tools and routing products remain unassigned)

## 2. Provenance reconciliation

- [x] 2.1 Remove the broad `perplexity/` mapping and `perplexity` provider default; add the bounded
      Sonar mappings and every explicit direct/Orchestrator vendor and family mapping in design D2,
      while retaining `openrouter/perplexity/` and existing `pplx-` (spec: Perplexity multi-vendor
      models resolve by developer)
- [x] 2.2 Parameterize all current Perplexity and Orchestrator upstream IDs by expected developer
      and bloc; add explicit assertions for GLM/DeepSeek/Kimi `cn`, Mistral `eu`, first-party
      Perplexity `us`, unbound flows, and unknown future models (design D2, D5)
- [x] 2.3 Add anchored `seedream-` and `dola-seedream-` ByteDance/`cn` patterns, advance the
      provenance review date, and test all six upstream IDs in bare and Volcengine-qualified forms
      (design D3; spec: Wave-13 ByteDance image models resolve provenance)
- [x] 2.4 Test ByteDance near-misses, `sonarqube`, generic tool names, exact residue boundaries, and
      the absence of new provider defaults or broad generic stems (design D2–D5)

## 3. Verification

- [x] 3.1 Parse every edited JSON file, load the bundled KB, run the focused provenance/drift tests,
      and run the full pytest suite (design D5)
- [x] 3.2 Re-run `scripts/kb_drift.py` against live upstream data: require zero actionable providers,
      model families, sovereignty gaps, stale KBs, SDK gaps, and stale data-practice entries; confirm
      only acknowledged residue and 116 standing data-practice gaps remain (design D5)
- [x] 3.3 Run `openspec validate kb-drift-resolution-13 --strict`, `git diff --check`, and review the
      final diff for duplicate providers, guessed lineage, broad patterns, or out-of-scope backlog
      curation (design D5)
