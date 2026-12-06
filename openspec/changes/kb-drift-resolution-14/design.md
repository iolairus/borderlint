# Design: kb-drift-resolution-14

## Context

Issue #39 still carries the 2026-11-30 wave-13 report. A fresh 2026-12-06 run reports providers
`lyceum`, `seltz`, and `zoom_ai`, plus 27 actionable IDs in 11 families. Sovereignty, SDK,
KB-staleness, and data-practice-staleness sections are empty; the standing data-practice backlog is
116 before adding providers.

The provider groups need different treatment. Lyceum hosts third-party open models on European
infrastructure. Seltz is a web-search service whose LiteLLM IDs are search tiers, not checkpoints.
Zoom's Scribe API offers Zoom recognition models and OpenAI Whisper alongside routing and feature
IDs. Amazon Ergo and Gnani Timbre are new first-party families. Jina's older embedding, CLIP, and
reranker IDs need explicit lineage; the reranker evidence contradicts wave 10's own-lineage label.

Sources checked:

- Lyceum API and hosting: https://lyceum.mintlify.app/docs/inference/cursor,
  https://lyceum.technology/legal/, https://lyceum.technology/legal/imprint/
- Seltz SDKs, API, and tiers: https://docs.seltz.ai/sdks/rest/curl,
  https://docs.seltz.ai/sdks/javascript/installation,
  https://docs.seltz.ai/search/guides/choose-a-tier
- Seltz legal entity: https://seltz.ai/privacy-policy
- Zoom models, features, and endpoint: https://developers.zoom.us/docs/ai-services/scribe/speech-configuration/,
  https://developers.zoom.us/docs/ai-services/scribe/fast-mode/
- Zoom legal entity: https://www.zoom.com/en/trust/terms/
- Amazon Ergo: https://www.aboutamazon.com/amazon-ergo
- Gnani Timbre: https://docs.gnani.ai/pipecat/introduction
- Jina model cards: https://huggingface.co/jinaai/jina-embeddings-v3,
  https://huggingface.co/jinaai/jina-clip-v2, https://huggingface.co/jinaai/jina-reranker-v3
- Jina v3 training lineage: https://arxiv.org/html/2409.10173v3

## Goals / Non-Goals

**Goals:**

- Clear every actionable provider and model-family item in the reviewed wave.
- Distinguish model developers from hosting providers and non-model operations.
- Correct Jina Reranker v3 without leaving a conflicting current requirement.
- Preserve deterministic offline scanning and conservative `unknown` behavior where evidence ends.

**Non-Goals:**

- No matcher changes, runtime fetching, dependencies, or legal determinations.
- No inferred hosting country, SDK package, base lineage, or provider-level default.
- No curation of existing data-practice gaps, unrelated residue, or release.

## Decisions

- **D1 — Add three provider entries with separate residency and sovereignty decisions.** Add
  `lyceum` as `inference`, with no provider-specific SDK keys, endpoint `api.lyceum.technology`,
  residency `eu`, and sovereignty `eu`. Lyceum documents European data centres and German/Swiss
  operating entities; the broad EU residency value avoids inventing a country for every deployment.
  Its 14 upstream IDs already resolve through the drift check's suffix walk:
  `lyceum/z-ai/glm-5.3`, `lyceum/z-ai/glm-5.3-instant`, `lyceum/z-ai/glm-5.3-flash`,
  `lyceum/z-ai/glm-5.3-flash-instant`, `lyceum/moonshotai/kimi-k3.1-pro`,
  `lyceum/moonshotai/kimi-k2.7-code`, `lyceum/deepseek/deepseek-v4.1-flash-1017`,
  `lyceum/deepseek/deepseek-v4.1-flash`, `lyceum/deepseek/deepseek-v4-flash-0731`,
  `lyceum/minimax/minimax-m3.1-flash`, `lyceum/qwen/qwen3.8-27b`,
  `lyceum/qwen/qwen3.8-27b-instant`, `lyceum/qwen/qwen3.8-2.4t-a95b`, and
  `lyceum/qwen/qwen3-embedding-8b`. Add no Lyceum default.

  Add `seltz` as `service`, with Python and npm SDK key `seltz`, endpoint `api.seltz.ai`, residency
  `unknown`, and sovereignty `us`. Seltz, Inc. is US-based, but its API docs do not locate request
  processing. Record a drift-only SDK exemption because no official JVM/.NET SDK is documented. Add
  `zoom_ai` as `speech`, with no provider-specific SDK keys, endpoint
  `api.zoom.us`, residency `unknown`, and sovereignty `us`. Zoom Communications, Inc. is US-based;
  the generic host does not establish an AI Services processing country. Do not import residency
  claims for Zoom AI Companion into the distinct AI Services API. Alternative: assign US residency
  from corporate domicile; rejected because residency and sovereignty are separate dimensions.

- **D2 — Map the attributable Amazon, Gnani, and Zoom models.** Add `amazon.ergo-` → Amazon/`us`;
  the existing `global.` and `us.` passthroughs cover both upstream inference-profile IDs and the
  same pattern covers the bare Bedrock ID. Add `timbre-` → Gnani AI/`in`, covering direct API form
  `timbre-v2.5`, `timbre-v3.0`, and both `gnani/`-qualified upstream IDs. Add `zoom-scribe-` →
  Zoom Communications/`us`, covering the 12 current language, multilingual, and Pro IDs in bare and
  `zoom_ai/`-qualified forms. Add qualified `zoom_ai/whisper` → OpenAI/`us` because Zoom documents
  that model option. Do not add bare `whisper`: existing near-miss tests reject generic stems such
  as `whispering-pines`. No Zoom provider default: the catalog is not exclusively first-party.

- **D3 — Correct Jina v3 lineage with version-anchored patterns.** Add `jina-embeddings-v3` →
  Meta/`us`, organisation `Meta (Jina AI post-train)`; the paper says it is initialized from
  XLM-RoBERTa weights. Add `jina-clip-v2` → `us`, organisation
  `Meta (Jina AI post-train; BAAI EVA02 vision encoder)`: its primary text tower uses the Jina
  XLM-RoBERTa weights and its vision tower is BAAI EVA02. This follows the existing mixed-component
  convention of choosing the primary text backbone's bloc while naming auxiliary components.
  Alternative: assign `cn` from the auxiliary vision encoder; rejected as inconsistent with the
  existing Jina v5 mixed-component assignments.

  Add `jina-reranker-v3` → Alibaba/`cn`, organisation `Alibaba (Jina AI post-train)`. Its model card
  explicitly names Qwen3-0.6B. The existing longer v3.5 mapping has the same assignment, so longest
  match remains stable. Modify the wave-10 requirement to remove v3 from the earlier own-lineage
  group and test m0, v3, and v3.5 together. Keep the `jina_ai` provider default `eu` for genuinely
  unbound flows; explicit model matches take precedence.

- **D4 — Acknowledge only exact non-model or dynamically routed IDs.** Add exact residue for
  `seltz/search`, `seltz/search-base`, and `seltz/search-pro`: these identify the Search operation
  and its base/pro tiers, not model checkpoints. Add exact residue for `zoom_ai/auto` because Scribe
  selects a compatible model at request time. Add exact residue for `zoom_ai/add-on/diarization`,
  `zoom_ai/add-on/language_detection`, and `zoom_ai/add-on/text_polishing`, which are request
  features rather than disclosed checkpoints. Use no `search`, `auto`, `add-on/`, or whole-provider
  residue prefix, so future IDs remain actionable.

- **D5 — Pin the complete wave and its boundaries in tests.** Parameterize all 27 actionable IDs by
  expected outcome and test all 14 Lyceum IDs as covered through existing model patterns. Include
  bare Amazon/Timbre/Scribe API forms, qualified Zoom Whisper, Jina v3/v3.5 precedence, and unchanged
  unbound defaults. Assert that generic near-misses, future Seltz tiers, future Zoom feature IDs,
  and bare `whisper` do not gain a mapping or exact residue. Advance provider, sovereignty, and
  provenance review dates to 2026-12-06; update README's provider count to 145. Run JSON/load checks,
  the full pytest suite, strict change validation, and a fresh live drift run. The expected final
  report has zero actionable providers, model families, sovereignty gaps, stale KBs, SDK gaps, and
  stale data-practice entries; only acknowledged residue and 119 standing data-practice gaps remain.

## Risks / Trade-offs

- [Jina v3 was previously described as own-lineage] → modify the entire wave-10 requirement and add
  explicit regression coverage rather than layering a contradictory requirement over it.
- [Seltz and Zoom corporate domicile could be mistaken for hosting] → keep residency `unknown` while
  recording source-backed US sovereignty separately.
- [Qualified Zoom Whisper does not resolve a bare API literal] → retain the existing generic-stem
  safeguard; test `zoom_ai/whisper` and leave bare `whisper` unmatched rather than change the matcher.
- [Upstream can change during implementation] → capture the reviewed IDs in deterministic tests and
  repeat the live check, reconciling only newly reviewed items.
- [Three providers lack curated data-practice entries] → report the backlog honestly as 119 instead
  of inventing retention or training claims.

## Migration Plan

No configuration or data migration is required. Users may see corrected provenance for Jina v3 and
new provider detections after upgrading. Roll back by reverting the change commit if later primary
sources establish different facts.

## Open Questions

None. Provider hosts, SDKs, sovereignty, model lineage, and non-model classifications are supported
by the cited primary sources; missing hosted residency remains explicitly unknown.
