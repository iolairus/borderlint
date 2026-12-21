# Design: kb-drift-resolution-16

## Context

Issue #39's 2026-12-15 body predates this wave. A fresh 2026-12-21 run reports providers
`anthropic_google_cloud` and `bivia`, plus five actionable IDs: `zoom_ai/voice-agent`,
`zoom_ai/voice-agent-byol`, `bivia/bivia`, `bivia/dec-1`, and
`replicate/pixverse/pixverse-v7`. Other actionable sections are empty; the initial run recorded 837
acknowledged residue IDs and a standing data-practice backlog of 119. The implementation-day upstream
snapshot contains two additional already-acknowledged IDs, raising the pre-wave baseline to 839 and
the expected post-wave envelope to 841.

Sources checked:

- Anthropic-managed Google Cloud setup, host, models, and API behavior:
  https://platform.claude.com/docs/en/build-with-claude/claude-models-on-google-cloud/anthropic-managed
- Anthropic inference/workspace geography:
  https://platform.claude.com/docs/en/manage-claude/data-residency
- LiteLLM route distinction: https://docs.litellm.ai/docs/providers/anthropic_google_cloud
- Bivia model, `dec-1`, host, and SDKs: https://www.articul8.ai/bivia
- Articul8 legal entity and governing law: https://www.articul8.ai/terms
- PixVerse V7 and in-house V-series: https://pixverse.ai/en/blog/pixverse-unveils-v7
- PixVerse operator, headquarters, and law: https://pixverse.ai/en/terms-of-service
- Replicate V7 owner route: https://replicate.com/pixverse/pixverse-v7
- Zoom Voice Agent defaults and caller-selected providers:
  https://developers.zoom.us/docs/ai-services/voice-agent/live-mode/

## Goals / Non-Goals

**Goals:**

- Reconcile only the five reviewed model IDs and two provider names with primary-source evidence.
- Preserve separate residency, sovereignty, and provenance dimensions and conservative boundaries.
- Return every actionable drift section to zero without hiding future variants.

**Non-Goals:**

- No matcher, detection-engine, report-schema, or data-practice changes.
- No parsing of request-level `inference_geo` or Zoom session configuration.
- No broad namespace claim, duplicate SDK ownership, or release.

## Decisions

- **D1 — Add Anthropic-managed Claude as a separate provider.** Add `anthropic_google_cloud` with
  endpoint `claude.googleapis.com`, residency `unknown`, sovereignty `us`, and no SDK/npm/JVM/.NET
  keys. Anthropic runs Claude and processes the data; Google handles access and billing. The default
  inference geography is global, while US-only inference is a per-request/workspace control, so the
  static host cannot establish `us` residency. The existing `anthropic` package supplies the
  `AnthropicGoogleCloud` client; assigning that package to both providers would misclassify ordinary
  Anthropic imports or create ambiguous ownership. Add tier-2 default `us` because this product's
  catalog contains only Claude models. Existing `claude-` patterns already cover every upstream ID.

  Alternative: alias the route to `anthropic`; rejected because its `api.anthropic.com` host and `us`
  residency describe a different destination. Alternative: alias to `vertex_ai`; rejected because
  Anthropic explicitly distinguishes this Anthropic-managed product from Google-managed Vertex AI.

- **D2 — Add Bivia and its two model forms.** Add provider `bivia` with endpoint
  `api.articul8.ai`, Python key `bivia`, npm key `@articul8/bivia`, residency `unknown`, and
  sovereignty `us`. The official page names those SDKs plus Go and Rust, none of which needs a new
  scanner coordinate here. Record a drift-only JVM/.NET exemption. Articul8 AI, Inc. and
  California/US law establish the US provider/model bloc; no static processing country is stated.

  Map exact `bivia/bivia`, qualified `bivia/dec-`, and bare dash-anchored `dec-` to Articul8 AI/`us`.
  The explicit qualified pattern makes `bivia/dec-1` resolve in both the scanner and drift coverage;
  bare `dec-1` and later versions use the same direct API family. Add provider default
  `bivia` → `us` because Bivia is Articul8's own decision-model service. Do not add bare `bivia`,
  which would prefix-match unreviewed names.

  Alternative: mark `dec-1` unknown because no base checkpoint is disclosed; rejected because this
  is Articul8's own proprietary model, so the operator's bloc applies without inferring another
  base. Alternative: claim US hosting from the US company; rejected because sovereignty is not
  residency.

- **D3 — Assign PixVerse V-series to its documented Singapore operator.** Add
  `pixverse/pixverse-v` → `PixVerse (AIVORA PTE. LTD.)`/`sg`. PixVerse says its proprietary V-series
  is developed in-house; its current terms identify AIVORA PTE. LTD., Singapore headquarters, and
  Singapore law. The owner-qualified pattern covers direct `pixverse/pixverse-v7` and the Replicate
  route through the existing hosting passthrough, plus later V versions. Replicate retains no
  provider default and unrelated publisher namespaces stay unmatched.

  Alternative: assign `cn` from reports about AIsphere's Chinese parent or origins; rejected because
  the current primary product and legal sources identify the Singapore operator, and parent-company
  reporting is not stronger evidence. Alternative: map only V7 exactly; rejected because the same
  official announcement explicitly covers the proprietary in-house V-series.

- **D4 — Acknowledge both Zoom Voice Agent IDs exactly.** Add exact residue for
  `zoom_ai/voice-agent` and `zoom_ai/voice-agent-byol`. Zoom defaults sessions to provider `zoom`
  and model `gemma-4`, but the same session configuration accepts `openai` or `anthropic` and a
  caller-selected model. The route ID therefore does not bind fixed model weights; BYOL makes that
  variability explicit. No `voice-agent`, `voice-agent-`, or `zoom_ai/` residue prefix is allowed.

  Alternative: map standard Voice Agent to Google/`us`; rejected because its Gemma 4 setting is a
  default, not a fixed route property. Alternative: map both to Zoom/`us`; rejected because Zoom is
  the service operator, not necessarily the developer of the selected model.

- **D5 — Pin the complete wave and expected drift envelope.** Advance `providers.updated`,
  `sovereignty.updated`, and `provenance.updated` to 2026-12-21. Update README and count assertions
  from 145 to 147 providers. Parameterize all five current IDs, direct and qualified Bivia/PixVerse
  forms, provider fields, first-party defaults, and near-misses. Assert exact-only Zoom residue and
  unchanged Anthropic, Vertex AI, Replicate, and Zoom behavior.

  Run JSON/load checks, focused and full pytest suites, strict change and all-spec validation,
  `git diff --check`, real CLI scans, and a final live drift run. Expect zero actionable providers,
  model families, sovereignty gaps, stale KBs, SDK gaps, and stale data-practice entries; 841
  acknowledged residue IDs and 121 standing data-practice gaps remain.

- **D6 — Clean strict spec warnings editorially.** Replace generated Purpose placeholders with a
  concise description of each capability. Shorten over-long requirements at complete sentence or
  clause boundaries, keeping every rule self-contained and preserving every normative rule and
  existing scenario. Use concrete behavioral scenarios for moved detail; generic detail placeholders
  are forbidden. Reflow must never split an inline-code literal. Do not change product behavior or
  use the cleanup to rewrite unrelated requirements. Strict validation of all 20 current specs must
  pass alongside strict validation of this change.

## Risks / Trade-offs

- [Anthropic supports US-only inference on some requests] → retain `unknown` host residency; the
  scanner does not inspect that request field and must not turn an optional control into a default.
- [PixVerse has a wider corporate history than its current terms] → use the current primary operator
  evidence, name the legal entity, and revisit if primary developer evidence changes.
- [Zoom's default could be mistaken for fixed lineage] → exact residue records the configurable
  route while leaving future IDs actionable.
- [Two providers lack curated data-practice entries] → report 121 honestly rather than inventing
  retention or training claims.
- [Upstream may change during implementation] → pin reviewed IDs and repeat the live check; update
  the spec before reconciling any newly reviewed item.

## Migration Plan

No migration is required. New hosts and models gain classifications after upgrading. Roll back by
reverting the data and suppression changes if primary sources establish different facts.

## Open Questions

None. The reviewed provider, model, legal-entity, and dynamic-routing facts are supported by the
cited primary sources.
