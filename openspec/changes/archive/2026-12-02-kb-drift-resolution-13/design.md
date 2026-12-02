# Design: kb-drift-resolution-13

## Context

Issue #39 last reported one provider gap on 2026-11-23. The live 2026-11-30 run reports
`huawei_maas` and `perplexity_orchestrator`, plus nine uncovered IDs in the `dola`, `seedream`, and
`parse` families. All sovereignty, SDK, KB-staleness, and data-practice-staleness sections are empty;
the standing data-practice backlog is 116 entries.

Perplexity now needs more than alias suppression. Its Orchestrator API serves Anthropic, OpenAI,
Google, xAI, Zhipu, DeepSeek, and Moonshot models through `api.perplexity.ai`. The existing broad
`perplexity/` → Perplexity/us pattern and `perplexity` provider default predate that multi-vendor
catalog. They can turn a model's China- or EU-bloc provenance into US provenance.

Sources checked:

- Huawei MaaS model catalog: https://support.huaweicloud.com/intl/en-us/price-maas/price-maas-0002.html
- LiteLLM Orchestrator route, shared host, and shared key:
  https://docs.litellm.ai/docs/providers/perplexity_orchestrator
- Perplexity's model/vendor catalog: https://docs.perplexity.ai/docs/orchestrator/models
- BytePlus Seedream/Dola Seedream model documentation:
  https://docs.byteplus.com/en/docs/modelark/image-generation-tutorial
- Nace Parse tool and effort pricing: https://console.nace.ai/docs/perception/pricing

## Goals / Non-Goals

**Goals:**

- Clear every actionable provider and model-family item in the reviewed wave.
- Correct Perplexity provenance for first-party, third-party, and unbound flows.
- Use anchored model mappings and exact or product-bounded residue.
- Preserve deterministic offline scanning and leave the 116-entry data-practice backlog unchanged.

**Non-Goals:**

- No duplicate provider entries, endpoint matcher changes, or exact-match matcher extension.
- No model lineage for document tools, search products, presets, or automatic routing.
- No unrelated residue review, data-practice curation, dependency, or release.

## Decisions

- **D1 — Record route aliases, not duplicate providers.** Add `huawei_maas` → `huawei_modelarts`
  and `perplexity_orchestrator` → `perplexity` in `scripts/kb_drift_aliases.json`. Huawei's upstream
  name denotes the existing ModelArts MaaS service. Perplexity Orchestrator shares the existing
  provider's API host and key. Update the Perplexity provider note to describe both the first-party
  Sonar surface and the multi-vendor Orchestrator surface, and advance the provider file's review
  date. The aliases remain drift-check-only and never enter scanner detection. Alternative: add two
  provider entries; rejected because duplicate host entries cannot distinguish API paths and would
  make provider selection order-dependent.

- **D2 — Resolve Perplexity's catalog by the selected model's developer.** Remove the broad
  `perplexity/` mapping and the `perplexity` entry in `provider_defaults`. Retain
  `openrouter/perplexity/` as a publisher-qualified first-party route. Add a bounded
  `perplexity/sonar` mapping to Perplexity/us and retain the existing more specific Sonar and
  `pplx-` mappings. Add no provider default: an unrecognised Orchestrator model or a host-only flow
  remains `unknown`.

  Direct matcher checks show that arbitrary provider prefixes are not stripped; only the drift check
  walks every suffix. Add explicit route-qualified mappings rather than relying on that walk:
  `perplexity/anthropic/`, `perplexity/openai/`, `perplexity/google/`, and `perplexity/xai/` resolve
  to their named US developers; `perplexity/codellama` and `perplexity/llama-` to Meta/us;
  `perplexity/mistral-` and `perplexity/mixtral-` to Mistral AI/eu; and `perplexity/pplx-` to
  Perplexity/us. Under `perplexity/perplexity/`, map `deepseek-` to DeepSeek/cn, `glm-` to Zhipu
  AI/cn, `kimi-` to Moonshot AI/cn, `nemotron-` to NVIDIA/us, and `sonar` to Perplexity/us. Also
  map `perplexity/deepseek-`, `perplexity/glm-`, and `perplexity/kimi-` so the API-form IDs used
  directly against the Orchestrator host resolve without LiteLLM's outer route. Add the four vendor
  prefixes and the DeepSeek/GLM/Kimi family prefixes under `perplexity_orchestrator/` with the same
  developer assignments. All family stems retain their existing dashes or vendor slashes.

  Do not add bare `sonar` or `sonar-`: they would also claim `sonarqube` and `sonar-scanner`, which
  the current tests explicitly leave unmatched. Bare Sonar forms without an existing specific mapping
  therefore remain unresolved when no qualified form matches. Alternative: retain the provider
  default for Sonar; rejected because the same host serves third-party models and an unknown future
  model would inherit US provenance. Alternatives: add exact-match syntax or make Perplexity a
  passthrough namespace; rejected because both change matcher semantics for a data-only KB correction,
  and passthrough stripping would hide the qualified first-party Sonar mapping.

- **D3 — Add two anchored ByteDance families.** Map `seedream-` and `dola-seedream-` to ByteDance,
  bloc `cn`. These cover `seedream-4-0-250828`, `seedream-4-5-251128`, `seedream-5-0-lite-260128`,
  `dola-seedream-5-0-flash-260915`, `dola-seedream-5-0-pro-260628`, and
  `dola-seedream-5-5-261028`. Dola is part of the product name, not a separate weights developer.
  Keep the dash anchors and add no Volcengine provider default. Advance `provenance.updated` to the
  implementation review date. Alternative: treat Dola as an unknown separate family; rejected because
  BytePlus identifies the models as Dola Seedream.

- **D4 — Acknowledge only non-model products with bounded residue.** Add exact entries for
  `nace/parse-low`, `nace/parse-medium`, and `nace/parse-high`: Nace documents these as effort levels
  for its document-processing Parse tool, not disclosed checkpoints. Add exact `perplexity/search`,
  product-bounded `perplexity/preset/`, and exact `perplexity/auto` plus
  `perplexity_orchestrator/perplexity/auto` entries for search, presets, and automatic routing. Do
  not map any of them to Perplexity/us or to whichever model automatic routing selects at runtime.
  The final live run also surfaced `replicate/prunaai/p-video-2-pro-lipsync`. Add exact
  undisclosed-lineage residue for it: Pruna documents the lip-sync operation but no base checkpoint,
  and the sibling Avatar endpoint's MiniMax H3 stack is not evidence of this endpoint's lineage.
  Alternative: give Nace Parse US provenance from its provider; rejected because provider domicile is
  not model lineage and Nace deliberately has no first-party default.

- **D5 — Test both the visible drift and the hidden misclassification.** Add focused tests for both
  aliases, all six ByteDance IDs, direct Perplexity API forms, LiteLLM Orchestrator coverage forms,
  retained first-party mappings, removed broad/default behavior, near-misses, and every new residue
  boundary. Assert that `perplexity/perplexity/future-model` and `nace/parse-ultra` remain
  reviewable. Run JSON/load checks, the full pytest suite, strict change validation, and a fresh live
  drift run. The expected final report has zero actionable providers, model families, sovereignty
  gaps, stale KBs, SDK gaps, and stale data-practice entries; only acknowledged residue and the 116
  standing data-practice gaps remain.

## Risks / Trade-offs

- [Removing Perplexity's default changes some unbound or bare-Sonar flows from `us` to `unknown`] →
  this is intentional deny-safe behavior because the shared host no longer proves first-party
  weights; tests and the release note must call out the correction.
- [Existing family patterns may resolve a different model after the broad mapping is removed] →
  parameterize all current Perplexity and Orchestrator upstream IDs by developer/bloc, not only the
  four China-bloc examples.
- [Product-bounded preset residue could hide a future model in that namespace] → limit it to the
  documented `perplexity/preset/` product namespace; keep all other prefixes and future Nace variants
  exact and actionable.
- [Upstream can change during implementation] → capture a reviewed fixture for deterministic tests,
  then repeat the live check and reconcile only newly reviewed items if the wave changes.

## Migration Plan

No data or configuration migration is required. Users may see corrected `cn`/`eu` provenance or
conservative `unknown` instead of an incorrect Perplexity/us result; policy evaluation then follows
the corrected value. Roll back by reverting the single change commit if curation evidence is later
found to be wrong.

## Open Questions

None. The provider aliases, model developers, non-model classifications, and conservative unbound
behavior are supported by the cited sources and existing matcher semantics.
