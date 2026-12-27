# Design: kb-drift-resolution-17

## Context

See `proposal.md` — Why. The 2026-12-27 upstream snapshot starts at 147 providers, 855 acknowledged
residue IDs, and 121 standing data-practice gaps. It exposes 22 actionable model IDs. All other
CoreWeave, Cysuo, Ollama-chat, and OpenCode catalog IDs already resolve through existing family
patterns and the coverage check's suffix walk; this change must not duplicate that coverage.

Sources checked:

- CoreWeave Serverless Inference base URL and OpenAI-compatible use:
  https://docs.coreweave.com/products/inference/serverless/api-reference
- CoreWeave terms and US governing law: https://docs.coreweave.com/policies/terms-of-service
- Cysuo platform, model suppliers, and API host: https://cysuo.com/en/docs and
  https://cysuo.com/en/docs/api-reference/1/pi
- Cysuo/Baidu operator, third-party routing, and PRC law: https://cysuo.com/docs/useragreement.md
- Eevo API, model family, and Upright ownership: https://eevo.io/docs and
  https://eevo.io/docs/reference/models-pricing
- Eevo EU-only endpoint: https://eevo.io/docs/how-to/mask-personal-data
- Upright's Finnish operation and EU processing: https://www.uprightproject.com/eevo/enterprise/
- Oathbreaker model families and API: https://oathbreaker.ai/agents/opencode and
  https://oathbreaker.ai/models
- Oathbreaker operator and Washington/US law: https://oathbreaker.ai/terms
- EmpirioLabs Unlimited OCR 2 and SVG author IDs:
  https://docs.empiriolabs.ai/models/unlimited-ocr-2 and
  https://docs.empiriolabs.ai/models/unlimited-svg
- OpenCode Console models, API paths, stealth labels, and US/EU hosting:
  https://opencode.ai/docs/console/models/
- OpenCode Go paths, regions, and Iceman Contributor terms: https://opencode.ai/docs/console/go/
- Go Iceman's unknown developer: https://opencode.ai/data/unknown/iceman-contributor
- OpenCode operator: https://opencode.ai/legal/terms-of-service
- Flint 1.1 authorship: https://huggingface.co/RecursiveSI/flint-v1.1 and
  https://opencode.ai/data/recursive/flint-v1-1
- Recursive's US entity and California law: https://recursive.com/terms
- BGE-M3 authorship: https://huggingface.co/BAAI/bge-m3 and https://opencode.ai/data/baai/bge-m3
- Sonic 3 model identity: https://docs.cartesia.ai/build-with-cartesia/tts-models/older-models
- Ollama chat adapter distinction: https://docs.litellm.ai/docs/providers/ollama

## Goals / Non-Goals

**Goals:**

- Resolve only the reviewed provider names and 22 model IDs with primary-source evidence.
- Preserve distinct residency, sovereignty, and base-weight provenance dimensions.
- Keep future variants visible where current sources do not establish a family.
- Return every actionable drift section to zero without scanner or matcher changes.

**Non-Goals:**

- No new runtime dependency, request-level region parsing, or data-practice curation.
- No duplicate provider/SDK ownership, broad OpenCode/Ollama passthrough, or release.

## Decisions

- **D1 — Add four standalone providers and one Ollama route alias.** Add `coreweave` with
  `api.inference.wandb.ai`, residency `unknown`, sovereignty `us`, and no dedicated SDK/default;
  `cysuo` with `api.cysuo.com`, category `aggregator`, residency `unknown`, sovereignty `cn`, npm
  `pi-provider-cysuo`, and a reasoned drift-only JVM/.NET exemption; `eevo` with path-scoped
  `eevo.io/api/` and `eu.eevo.io/api/`, residency `unknown`/`eu` respectively, sovereignty `eu`, and
  first-party default `eu`; and `oathbreaker` with `oathbreaker.ai/v1`, residency `unknown`,
  sovereignty `us`, and no default. Alias `ollama_chat` to `ollama` because LiteLLM uses that name
  for Ollama's `/api/chat` adapter, not a separate destination.

  Alternative: infer residency from each operator's domicile; rejected because the API evidence
  does not bind a static processing country. Alternative: map shared OpenAI SDKs; rejected because
  they are generic clients and would misclassify other providers.

- **D2 — Separate OpenCode Console from Go by longest path match.** Add `opencode` as an aggregator
  with endpoint `opencode.ai/inference/`, residency `unknown`, and sovereignty `us`. Narrow existing
  `opencode_go` from broad `opencode.ai` to `opencode.ai/inference/go` and correct its residency
  from `us` to `unknown`. The existing longest-substring matcher selects Go for its longer path and
  Console for other inference paths; documentation and marketing URLs select neither. Neither
  product gains a provider default because both route across model developers and host in the US/EU.

  Alternative: alias Console to Go; rejected because their API products and model catalogs differ.
  Alternative: retain the broad shared host and US default; rejected because it misclassifies
  Console/docs and contradicts the documented US/EU hosting choice.

- **D3 — Map Eevo and EmpirioLabs families to their documented developers.** Add `eevo-` and
  `eevo/eevo-` to Upright/`eu`, covering `eevo-1` and `eevo/eevo-1` through `eevo/eevo-1.4` plus
  later versions. Add `empiriolabs/unlimited-` and `baidu/unlimited-` plus exact bare
  `unlimited-ocr-2` and `unlimited-svg` to Baidu/`cn`. Do not add bare `unlimited-` or an
  EmpirioLabs default. Both catalog pages explicitly identify Baidu and the alternate `baidu/` IDs.

  Alternative: assign EmpirioLabs/`us`; rejected because the reseller is not the weights developer.
  Alternative: leave Eevo's base undisclosed and therefore unknown; rejected because Upright names
  Eevo as its own first-party model, so no third-party base inference is needed.

- **D4 — Preserve base lineage for all eight Oathbreaker derivatives.** Add qualified
  `oathbreaker/oathbreaker-deepseek-`, `oathbreaker/oathbreaker-glm-`,
  `oathbreaker/oathbreaker-kimi-`, and `oathbreaker/oathbreaker-qwen` forms plus corresponding
  distinctive bare prefixes. Resolve DeepSeek routes to `DeepSeek (Oathbreaker abliteration)`/`cn`,
  GLM routes to `Zhipu AI (Oathbreaker abliteration)`/`cn`, Kimi to
  `Moonshot AI (Oathbreaker abliteration)`/`cn`, and Qwen to
  `Alibaba (Oathbreaker abliteration)`/`cn`. Cover the three DeepSeek, three GLM, one Kimi, and one
  Qwen current IDs without an Oathbreaker default or generic abliteration mapping.

  Alternative: assign Formacha/`us` to the weights; rejected because the operator's bloc does not
  replace disclosed base-model lineage. Alternative: exact-only mappings; rejected because the
  official catalog explicitly presents named base families and serving variants.

- **D5 — Resolve four OpenCode families and acknowledge three stealth routes exactly.** Add
  qualified and distinctive bare `amazon-ergo-` → Amazon/`us`, `bge-m3` → BAAI/`cn`, `flint-v1.1`
  → Recursive/`us`, and `sonic-3` → Cartesia/`us`; include `baai/bge-m3` and the
  `recursive/flint-v1.1` owner form. These are deliberate family prefixes, not exact-version
  matchers: BGE-M3 hyphen-suffixed derivatives and identifiers beginning `flint-v1.1` retain their
  developers, while the Sonic anchor covers documented Sonic 3, 3.5, and 3.6, all Cartesia.
  Regression cases must pin those forms and exclude `bge-m4`, `flint-v1.2`, `sonic-4`, and bare
  `sonic`. Add exact residue only for `opencode/big-pickle`, `opencode/iceman-free`, and
  `opencode_go/iceman-contributor-free`, citing Console's stealth labels for the first two and
  OpenCode's `unknown/iceman-contributor` catalog entry for the Go route. No Big Pickle/Iceman
  prefix or provider default is allowed.

  Alternative: infer stealth-model developers from benchmark behavior; rejected because that is not
  lineage evidence. Alternative: acknowledge whole OpenCode namespaces; rejected because future
  models must remain reviewable.

- **D6 — Pin the wave and verify the complete envelope.** Advance `providers.updated`,
  `sovereignty.updated`, and `provenance.updated` to 2026-12-27. Update every README provider count
  from 147 to 152. Parameterize all 22 current IDs, direct and qualified forms, provider fields,
  endpoint-path precedence, defaults, and near-misses. Keep existing catalog coverage unchanged.

  Run JSON/load checks, focused and full pytest suites, strict change and all-spec validation,
  `git diff --check`, real CLI scans for every new provider and reviewed model form, and a final
  live drift run. For this snapshot expect zero actionable providers, model families, sovereignty
  gaps, stale KBs, SDK gaps, and stale data-practice entries; exactly 857 acknowledged residue IDs
  and 126 standing data-practice gaps remain. New upstream findings require another reviewed scope
  update rather than silent suppression.

## Risks / Trade-offs

- [OpenCode shares one host across products] → path-scope both entries and test longest-match
  precedence plus documentation URLs.
- [Derivative branding can obscure weight origin] → retain base developer and name Oathbreaker as
  post-trainer rather than assigning the operator's US bloc.
- [Eevo offers global and EU-only surfaces] → map only the explicit `eu.` host to `eu`; global stays
  `unknown`.
- [Upstream may change during implementation] → repeat the live check and update the spec before
  reconciling any newly reviewed item.

## Migration Plan

No migration is required. New hosts and models gain classifications after upgrading; OpenCode Go's
more accurate multi-region residency becomes `unknown`. Roll back by reverting the data and
suppression changes if primary sources establish different facts.

## Open Questions

None. The reviewed provider, model, legal-entity, and unknown-lineage facts are supported by the
cited primary sources.
