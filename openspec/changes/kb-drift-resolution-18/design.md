# Design: kb-drift-resolution-18

## Context

See `proposal.md` — Why. The 2027-01-02 snapshot starts at 152 providers, 863 acknowledged residue
IDs, and 126 standing data-practice gaps. Seven IDs are actionable; all seven have attributable
lineage. `arrangements.json` and `regimes.json` are 92 days old. The existing longest-prefix matcher
supports the OpenRouter exceptions but cannot exclude arbitrary suffixes from the exact Evon and
Gradium IDs, so it needs a narrowly scoped exact-match marker.

Sources checked:

- Guardian ownership, Qwen4 backbone, versioned ID, and moving alias:
  https://www.perplexity.ai/hub/blog/perplexity-guardian-1-decider-for-cybersecurity
- Guardian direct Decisions API ID: https://docs.perplexity.ai/docs/decisions/decisions
- Qwen4 developer and base checkpoint: https://huggingface.co/Qwen/Qwen4-35B-A3B
- Hydra's GLM-5.3-Flash base, Perplexity post-training, and Hugging Face ID:
  https://huggingface.co/perplexity-ai/Hydra-1-Flash
- Hydra Orchestrator route: https://docs.perplexity.ai/docs/orchestrator/models
- GLM base developer: https://huggingface.co/zai-org/GLM-5.3-Flash
- Evon 3.5's Nemotron base, Gnani post-training, and official API ID:
  https://www.gnani.ai/press-releases/gnani-ai-launches-evon-3-5-indic-language-model and
  https://www.gnani.ai/resources/evon-v3-5
- Gradium's translating STT model and direct model name:
  https://docs.gradium.ai/guides/speech-to-text-overview and
  https://docs.gradium.ai/guides/release-notes/2026-12
- Oathbreaker Hy4.1 and Muse Glimmer derivatives:
  https://oathbreaker.ai/models/hy4-1-flash-abliterated and
  https://oathbreaker.ai/models/muse-glimmer-1-5-abliterated
- Base-model confirmation: https://huggingface.co/tencent/Hy4.1-flash and
  https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B
- All official URLs embedded in `arrangements.json` were re-fetched and reviewed on 2027-01-02.
  Current Singapore and Malaysia guidance also confirms the existing summaries:
  https://www.pdpc.gov.sg/organisations/resources/guidance-by-topic/guide-to-cross-border-data-transfers
  and https://www.pdp.gov.my/en/akta/personal-data-protection-guidelines-on-cross-border-transfer-of-personal-data-cbpdt/

## Goals / Non-Goals

**Goals:**

- Resolve every reviewed ID through its disclosed base or first-party developer.
- Make direct and qualified runtime forms agree without broad provider attribution.
- Support exact bundled and user patterns without changing existing prefix semantics.
- Complete the stale legal-reference review with dated, source-backed metadata.
- Preserve the snapshot's residue and provider envelopes.

**Non-Goals:**

- No provider, endpoint, sovereignty, SDK, residue, or other matcher changes.
- No lineage assignment for unreviewed Evon versions, generic STT names, or later major families.

## Decisions

- **D0 — A trailing `$` marks exact normalized-candidate matching.** Store an exact flag alongside
  each pattern and remove the marker before comparing. Exact entries use candidate equality;
  unmarked entries retain prefix matching. Sorting, user-over-bundled precedence, candidate
  normalization, and full-literal evidence remain unchanged, so a supported `@` version suffix still
  resolves through the base exact ID. Sort by unmarked pattern length so the marker does not alter
  longest-match ordering. `$` is outside the accepted model-ID character set and cannot be confused
  with a literal model character.

  Alternative: add a parallel exact-pattern field to the KB schema; rejected because the marker
  reuses the existing bundled and user mapping structure with less schema surface. Alternative:
  treat all version-looking entries as exact; rejected because established version-bounded prefixes
  must retain their behavior. Alternative: keep prefix matching for Evon and Gradium; rejected
  because it incorrectly attributes arbitrary future suffixes such as `stt-translate-v2`.

- **D1 — Guardian 1 inherits Alibaba/`cn`.** Add version-bounded `guardian-1-`,
  `perplexity/guardian-1-`, and `openrouter/perplexity/guardian-1-` prefixes with organisation
  `Alibaba (Perplexity Guardian post-train)`. Add bare, Perplexity, and OpenRouter mappings for the
  current `guardian-decider-latest` alias. The longer OpenRouter entries override
  the existing `openrouter/perplexity/` Perplexity/`us` mapping; Sonar remains unchanged.

  Alternative: assign Perplexity/`us`; rejected because Perplexity explicitly identifies its Qwen4
  backbone and derived models inherit base provenance. Alternative: use broad `guardian-`; rejected
  because an explicitly versioned future Guardian 2 remains visible for fresh lineage review.

- **D2 — Hydra 1 inherits Zhipu AI/`cn`.** Add `hydra-1-`, `perplexity/hydra-1-`,
  `perplexity/perplexity/hydra-1-`, `perplexity_orchestrator/perplexity/hydra-1-`,
  `perplexity-ai/hydra-1-`, and `openrouter/perplexity/hydra-1-` with organisation
  `Zhipu AI (Perplexity Hydra post-train)`. This covers both current upstream keys and the direct,
  Orchestrator, Hugging Face, and OpenRouter runtime forms without relying on the drift-only suffix
  walk.

  Alternative: treat the Perplexity catalog section as proof of US weights; rejected because the
  model card explicitly names GLM-5.3-Flash as the base. Alternative: map only the two full LiteLLM
  keys; rejected because documented direct and hub forms would remain unresolved.

- **D3 — Evon 3.5 uses exact NVIDIA inheritance.** Map only `gnani/evon-v3.5$` and official API ID
  `gnani-evon-3.5$` to `NVIDIA (Gnani AI Evon 3.5 post-train)`/`us`. Do not add bare `evon-`, broad
  `gnani-evon-`, or a Gnani provider default.

  Alternative: assign Gnani/`in`; rejected because Gnani identifies NVIDIA Nemotron as the base and
  describes continued pre-training, fine-tuning, and reinforcement learning. Alternative: map every
  Evon version; rejected because 3.5's lineage does not establish earlier or future base models.

- **D4 — Gradium translation uses exact first-party mappings.** Map `stt-translate$` and
  `gradium/stt-translate$` to Gradium/`eu`, consistently with the existing exact Gradium default/TTS
  entries. Add no generic `stt`, `stt-`, or Gradium provider default.

  Alternative: acknowledge the ID as unknown-lineage residue; rejected because Gradium documents it
  as one of its two hosted STT model choices. Alternative: map the whole Gradium STT namespace;
  rejected because future models must remain reviewable.

- **D5 — Oathbreaker derivatives retain base developers.** Add qualified and Oathbreaker-prefixed
  `oathbreaker-hy4.` prefixes resolving to `Tencent (Oathbreaker abliteration)`/`cn`, and
  `oathbreaker-muse-glimmer-1.` prefixes resolving to `Meta (Oathbreaker abliteration)`/`us`. The
  qualified forms are `oathbreaker/oathbreaker-hy4.` and
  `oathbreaker/oathbreaker-muse-glimmer-1.`. Existing direct `hy4` and `muse-` base mappings stay
  unchanged and do not acquire an Oathbreaker label. Add no Oathbreaker default.

  Alternative: assign Formacha/`us`; rejected because the serving operator is not the base weights
  developer. Alternative: map only exact current IDs; rejected because the reviewed Hy4 and Glimmer
  1.x families retain the same disclosed bases, while later major/version boundaries stay visible.

- **D6 — Refresh review dates and pin the complete envelope.** Set `provenance.updated`,
  `arrangements.updated`, and `regimes.updated` to 2027-01-02. Legal names, summaries, arrangement
  links, and regime mappings remain unchanged after source review. Test exact equality, arbitrary
  suffix rejection, supported `@` versions, user exact overrides, and unchanged prefix behavior.
  Parameterize all seven current IDs, every documented alternate above, OpenRouter longest-match
  behavior, provider defaults, and near-misses. Keep provider count at 152 and make no
  suppression-file edit.

  Run JSON/load checks, focused and full pytest suites, strict change and all-spec validation,
  `git diff --check`, real CLI scans for every current and alternate form, and a final live drift
  run. For this snapshot expect zero actionable providers, model families, sovereignty gaps, stale
  KBs, SDK gaps, and stale data-practice entries; exactly 863 residue IDs and 126 standing
  data-practice gaps remain. New upstream findings require a reviewed scope update.

## Risks / Trade-offs

- [Guardian's moving alias may later select different base weights] → keep its current-alias mapping
  separate from versioned Guardian 1 patterns and re-review it whenever the alias moves.
- [An exact marker could leak into comparisons or bypass normalization] → test literal `$` rejection,
  suffix exclusion, supported version pins, user overrides, and existing prefix behavior.
- [Provider branding can obscure base provenance] → organisation labels name both base developer and
  post-trainer/abliterator, never substituting the host's domicile.
- [A broad OpenRouter publisher mapping already resolves the new models incorrectly] → add longer
  Guardian/Hydra entries and test first-party Sonar alongside both overrides.
- [Upstream may change during implementation] → repeat the live check and update the spec before
  reconciling any newly reviewed item.

## Migration Plan

No migration is required. Existing unmarked bundled and user patterns retain prefix behavior. The
seven routes gain provenance after upgrading; OpenRouter Guardian and Hydra correct from
Perplexity/`us` to their base developers' `cn` bloc. Roll back by reverting `borderlint/kb.py` and
the three data files if primary sources establish different facts.

## Open Questions

None. All seven current IDs and the stale legal-reference content have primary-source support.
