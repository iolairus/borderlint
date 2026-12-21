# model-provenance Specification

## Purpose
Model whose weights a flow runs: the bloc of the legal regime under which the model's developer
operates, as a third dimension orthogonal to residency (where the endpoint sits) and sovereignty
(who can compel disclosure from the serving provider). Provenance is resolved statically from
model references and first-party provider defaults; the map is advisory — it surfaces weight
origin and never adjudicates export-control applicability.
## Requirements
### Requirement: Provenance bloc vocabulary

The system SHALL express model provenance using the blocs `us`, `eu`, `cn`, `uk`, `ru`, `in`, `il`,
`ca`, `jp`, `kr`, `sg`, `au`, `ae`, `ch`, and `unknown` — the sovereignty vocabulary without
`local`, because model weights always have a developer, and without `vn`, which is not currently a
provenance bloc. The `unknown` bloc represents a provenance that cannot be statically determined.

#### Scenario: Provenance bloc vocabulary details

- **WHEN** the detailed conditions for this requirement apply
- **THEN** the following rules apply: The system SHALL NOT emit any provenance value outside this
  vocabulary, and SHALL reject a user-supplied provenance mapping that uses a token outside it.

#### Scenario: Invalid provenance token in a user mapping is rejected
- **WHEN** a user-supplied knowledge base maps a model pattern to the bloc `overseas`
- **THEN** loading fails with an error naming the invalid token and the accepted vocabulary

#### Scenario: A flow with no matched model reference resolves to unknown
- **WHEN** a flow carries no matched model reference and its provider has no first-party default
- **THEN** the flow's provenance is `unknown`

#### Scenario: A new bloc is accepted in a user provenance mapping
- **WHEN** a user-supplied knowledge base maps an in-house model pattern to the bloc `sg`
- **THEN** loading succeeds and flows carrying that model reference resolve to `sg`

#### Scenario: A previously deferred family resolves to its developer's bloc
- **WHEN** a flow carries the model reference `tiiuae/falcon-180B` or `falcon-40b-instruct`
- **THEN** its provenance resolves to `ae`

#### Scenario: An org-anchored family resolves via its hub org
- **WHEN** a flow carries the model reference `aisingapore/gemma-sea-lion-v4-27b-it`
- **THEN** its provenance resolves to `sg`

#### Scenario: The Apertus family resolves to Switzerland
- **WHEN** a flow carries the model reference `swiss-ai/Apertus-70B-Instruct` or `apertus-70b-instruct`
- **THEN** its provenance resolves to `ch`

### Requirement: Bundled model provenance map

The system SHALL bundle a model provenance map that resolves model references to a developer
organisation and its provenance bloc, keyed by anchored model-identifier patterns covering: managed-
platform model identifiers, bare API model names, aggregator-qualified identifiers, and model-hub
repository identifiers.

#### Scenario: Bundled model provenance map details

- **WHEN** the detailed conditions for this requirement apply
- **THEN** the following rules apply: The map SHALL carry a last-reviewed date as an ISO-8601
  (`YYYY-MM-DD`) value and an advisory note stating that it surfaces weight origin and never
  adjudicates export-control applicability. Longest matching pattern SHALL win.

#### Scenario: A managed-platform model identifier resolves
- **WHEN** a flow carries the model reference `deepseek.r1-v1:0` on a managed platform
- **THEN** its provenance resolves to `cn`

#### Scenario: A bare API model name resolves
- **WHEN** a flow carries the model reference `claude-sonnet-4-6`
- **THEN** its provenance resolves to `us`

#### Scenario: A model-hub repository identifier resolves
- **WHEN** a flow carries the model reference `Qwen/Qwen2.5-72B-Instruct`
- **THEN** its provenance resolves to `cn`

### Requirement: Two-tier provenance resolution
The system SHALL resolve a flow's provenance in two tiers: (1) a model reference bound to the
flow resolves via the provenance map; (2) absent a bound model reference, a provider that serves
only its own models SHALL resolve to that organisation's bloc via a provider-level default in
the provenance map. Providers that serve third-party models SHALL have no provider-level default
and SHALL resolve to `unknown` absent a bound model reference.

#### Scenario: First-party provider without a model reference
- **WHEN** a flow is detected for a provider that serves only its own models and no model reference is bound
- **THEN** its provenance resolves to the provider organisation's bloc

#### Scenario: Multi-model host without a model reference
- **WHEN** a flow is detected for a provider that serves third-party models and no model reference is bound
- **THEN** its provenance resolves to `unknown`

#### Scenario: A bound model reference takes precedence
- **WHEN** a flow on a multi-model host carries a bound model reference that matches the map
- **THEN** the model reference's bloc is used, regardless of the provider

### Requirement: Aggregator-qualified identifiers resolve provenance
The system SHALL resolve a flow's provenance from an aggregator-qualified model identifier whose
organisation prefix matches the provenance map, even when the flow's residency and sovereignty
are `unknown`.

#### Scenario: Aggregator flow with a qualified identifier
- **WHEN** a flow through a multi-provider router carries the model reference `deepseek/deepseek-r1`
- **THEN** its provenance resolves to `cn` while residency and sovereignty remain `unknown`

### Requirement: Local model identifiers resolve provenance

The system SHALL resolve provenance for the identifier forms used by local LLM tooling: (1) a
redistributor-qualified identifier — a quantizer or community-conversion org (GGUF/MLX hubs)
followed by a model name — SHALL resolve by disregarding the redistributor org and matching the
remaining model name against the family prefixes, because the redistributor carries no provenance;

#### Scenario: Local model identifiers resolve provenance details

- **WHEN** the detailed conditions for this requirement apply
- **THEN** the following rules apply: (2) a model-file reference ending in a model-file extension
  (`.gguf`, `.onnx`, `.safetensors`) SHALL match by its file basename, ignoring directory
  components; (3) bare local-runtime model names (e.g. Ollama tags) SHALL be covered by the family
  prefixes; (4) a leading namespace segment that carries no provenance of its own SHALL likewise be
  disregarded, namely a **host-like** segment (one containing a dot — a registry or mirror host) and
  a curated local-runtime launcher name (`ollama/`, `vllm/`, `lmstudio/`), because such a segment
  names where the weights were pulled from, not who developed them. Candidate forms SHALL be tried
  most-qualified first, so an identifier that already resolves continues to resolve unchanged. Once
  at least one host-like segment has been disregarded the reference is demonstrably an image or
  registry path, and the final segment alone SHALL also be tried. An arbitrary leading segment that
  is neither host-like nor a curated launcher name SHALL NOT be disregarded. Tool-name prefixes that
  merely resemble a model family SHALL NOT match. Two consequences of that fallback are accepted and
  recorded in the change's design (Risks, R1/R2) rather than hidden: an internal reference whose
  final segment merely *begins* with a family prefix acquires that family's provenance, and a URL
  that carries its scheme resolves nothing at all.

#### Scenario: An MLX community identifier resolves by its model name
- **WHEN** a flow carries the model reference `mlx-community/Qwen2.5-7B-Instruct-4bit`
- **THEN** its provenance resolves to `cn`

#### Scenario: A GGUF file path resolves by its basename
- **WHEN** a flow carries the model reference `models/qwen2.5-7b-instruct-q4_k_m.gguf`
- **THEN** its provenance resolves to `cn`

#### Scenario: A bare local-runtime tag resolves
- **WHEN** a flow carries the model reference `llama3.2`
- **THEN** its provenance resolves to `us`

#### Scenario: A tool name resembling a model family is not matched
- **WHEN** a scanned file contains the string literal `llama_index` or `llama-cpp-python`
- **THEN** no model reference is detected

#### Scenario: An ONNX file path resolves by its basename
- **WHEN** a flow carries the model reference `models/clip-vit-b-32.onnx`
- **THEN** its provenance resolves to `us`

#### Scenario: A safetensors path resolves by its basename
- **WHEN** a flow carries the model reference `weights/qwen2.5-vl-3b.safetensors`
- **THEN** its provenance resolves to `cn`

#### Scenario: An unlisted extension gets no basename treatment
- **WHEN** a flow carries the model reference `dir/qwen2.5.zip`
- **THEN** no basename matching occurs and the whole path faces anchored matching, resolving nothing

#### Scenario: A runtime-qualified identifier resolves by its model name
- **WHEN** flows carry the model references `ollama/deepseek-r1`, `vllm/deepseek-r1` and
  `lmstudio/qwen2.5-7b-instruct`
- **THEN** all three resolve to bloc `cn` with developer organisations DeepSeek, DeepSeek and Alibaba
  respectively

#### Scenario: A registry-host-qualified identifier resolves by its model name
- **WHEN** flows carry the model references `mirror.internal/deepseek-r1` and
  `huggingface.co/TheBloke/deepseek-coder-33B-AWQ`
- **THEN** both resolve to bloc `cn` with organisation DeepSeek, the second reaching the family name
  only after the host segment and then the redistributor org are disregarded

#### Scenario: A multi-segment image reference resolves by its final segment
- **WHEN** a flow carries the model reference `docker.io/library/llama3:8b`
- **THEN** its provenance resolves to `us` with organisation Meta

#### Scenario: An unqualified path segment is not disregarded
- **WHEN** a scanned file contains the string literal `src/deepseek/client.py`
- **THEN** no model reference is detected, because `src` is neither host-like nor a curated launcher name

#### Scenario: A near-miss internal image name stays unmatched
- **WHEN** flows carry the model references `docker.io/library/sonarqube`,
  `registry.corp/ml/internal-router` and `gcr.io/my-project/deploy-tool`
- **THEN** none of them resolves to a bloc, pinning the boundary of the final-segment fallback: dropping
  the host must still leave a segment that starts with a known family prefix

#### Scenario: An internal name beginning with a family prefix acquires that provenance (accepted)
- **WHEN** a flow carries the model reference `registry.corp/ml/mistral-serving`
- **THEN** it resolves to `eu` with organisation Mistral AI, and the finding's evidence is the original
  literal rather than the stripped form, so the attribution is auditable (design R1)

#### Scenario: A URL carrying its scheme resolves nothing (documented limit)
- **WHEN** a scanned file contains the string literal `https://huggingface.co/TheBloke/deepseek-coder-33B-AWQ`
- **THEN** no model reference is detected, because `https:` is not host-like so no segment is ever
  disregarded; the scheme-less `huggingface.co/…` form is the one that resolves (design R2)

### Requirement: User provenance overrides
The system SHALL accept provenance overrides from a user-supplied knowledge base; user entries
SHALL take precedence over bundled entries — including over longer bundled prefixes that would
otherwise win the longest-match — and SHALL be validated against the provenance bloc vocabulary.

#### Scenario: User maps an in-house model
- **WHEN** a user mapping assigns the pattern of an in-house model to the organisation's home bloc
- **THEN** flows carrying that model reference resolve to that bloc

#### Scenario: A shorter user pattern beats a longer bundled pattern
- **WHEN** a user mapping assigns `deepseek` to `eu` and the bundled map contains the longer prefix `deepseek-`
- **THEN** the model reference `deepseek-r1` resolves to `eu`

### Requirement: Base-family provenance for derived models
Fine-tuned and distilled model identifiers SHALL inherit the provenance bloc of their base model
family. The system SHALL NOT attempt derivative-weights lineage beyond the base family.

#### Scenario: A fine-tune resolves to its base family's bloc
- **WHEN** a flow carries a model reference for a fine-tune of a `us`-provenance base family
- **THEN** its provenance resolves to `us`

### Requirement: Version-pinned model identifiers resolve provenance
The system SHALL resolve a model identifier carrying a single trailing version suffix — an `@`
followed by a digit-led version token, or the literal meta-version tokens `default` or `latest`
— by matching its base identifier (the part before the `@`) against the provenance map, while
keeping the full literal as evidence. A trailing `@` segment that is neither digit-led nor one
of the two meta-version tokens SHALL NOT be treated as a version suffix, and the literal SHALL
remain unmatched.

#### Scenario: A Vertex version-pinned identifier resolves
- **WHEN** a flow carries the model reference `claude-3-5-haiku@20241022`
- **THEN** its provenance resolves to `us` and the evidence carries the full literal including the suffix

#### Scenario: A Bedrock-style aggregator version-pinned identifier resolves
- **WHEN** a flow carries the model reference `anthropic.claude-haiku-4-5@20251001`
- **THEN** its provenance resolves to `us`

#### Scenario: A meta-version pin resolves
- **WHEN** a flow carries the model reference `mistral-large@latest` or `claude-fable-5@default`
- **THEN** its provenance resolves to the base identifier's bloc (`eu` and `us` respectively)

#### Scenario: An email address is not a model reference
- **WHEN** a scanned file contains the string literal `gemini-team@google.com`
- **THEN** no model reference is detected, because the `@` segment is neither digit-led nor a meta-version token

#### Scenario: The version never changes the bloc
- **WHEN** two flows carry `mistral-large` and `mistral-large@2407`
- **THEN** both resolve to the same provenance bloc

### Requirement: MiMo model identifiers resolve provenance
The bundled provenance map SHALL resolve MiMo model identifiers — bare (`mimo-v2.5-pro`) and
provider-qualified (`xiaomi/mimo-…`, `novita/xiaomimimo/…`) — to the provenance bloc of their
developer organisation, Xiaomi (bloc `cn`), keeping the full literal as evidence.

#### Scenario: Bare MiMo identifier resolves
- **WHEN** a model reference `mimo-v2.5-pro` is detected
- **THEN** it resolves to provenance bloc `cn` with developer organisation Xiaomi

#### Scenario: Provider-qualified MiMo identifier resolves
- **WHEN** model references `xiaomi/mimo-v2.5-pro` and `novita/xiaomimimo/mimo-v2-flash` are detected
- **THEN** both resolve to provenance bloc `cn`

### Requirement: Seed, MAI, Laguna, Mellum, and Macaron model families resolve provenance

The bundled provenance map SHALL resolve model identifiers of the twelve families surfaced by the
2026-09-07 freshness run — ByteDance Seed, Baidu CoBuddy, and StepFun Step (bloc `cn`); Microsoft
MAI, Google nano-banana, Microsoft Research multilingual-e5, Thinking Machines Lab Inkling, poolside
Laguna, PrismML Ternary-Bonsai, and BigScience mt0 (bloc `us`); JetBrains Mellum (bloc `eu`); MindAI
Macaron (bloc `sg`) —

#### Scenario: Seed, MAI, Laguna, Mellum, and Macaron model families resolve provenance details

- **WHEN** the detailed conditions for this requirement apply
- **THEN** the following rules apply: to their developer organisations' blocs, keeping the full
  literal as evidence. Pattern stems MUST be specific enough that identifiers outside these families
  do not resolve through them.

#### Scenario: Chinese-bloc family resolves
- **WHEN** a model reference `deepinfra/ByteDance/Seed-1.8` is detected
- **THEN** it resolves to provenance bloc `cn` with developer organisation ByteDance

#### Scenario: US-bloc family resolves
- **WHEN** a model reference `deepinfra/thinkingmachines/Inkling` is detected
- **THEN** it resolves to provenance bloc `us` with developer organisation Thinking Machines Lab

#### Scenario: EU and Singapore families resolve
- **WHEN** model references `wandb/JetBrains/Mellum2-12B-A2.5B-Instruct` and
  `novita/mindai/macaron-v1-tall` are detected
- **THEN** the first resolves to provenance bloc `eu` and the second to bloc `sg`

#### Scenario: Generic stems do not over-match
- **WHEN** an unrelated model reference sharing a generic stem prefix (for example a
  hypothetical `seedling-1b` or `stepwise-2`) is detected
- **THEN** it does not resolve through the new patterns and keeps provenance `unknown`

### Requirement: LongCat, Nex, Agnes, Jev, and companion model families resolve provenance

The bundled provenance map SHALL resolve the model families surfaced by the 2026-09-21 freshness run
to their developer organisations' blocs, keeping the full literal as evidence: Nex AGI, Dots Studio
(Xiaohongshu), Meituan LongCat, Tencent Hunyuan hy3/hy4, ByteDance's bytedance-seed publisher org,
Anthracite magnum, and AionLabs aion (bloc `cn`);

#### Scenario: LongCat, Nex, Agnes, Jev, and companion model families resolve provenance details

- **WHEN** the detailed conditions for this requirement apply
- **THEN** the following rules apply: TypeSafe jev, Relace, Inference.net schematron, Perceptron,
  Arcee trinity, Writer palmyra, Perplexity sonar, Reka, the azure_ai whisper form, Sao10K
  l3-series, and aion-rp (bloc `us`); Black Forest Labs flux and TheDrummer's
  cydonia/skyfall/unslopnemo (bloc `eu`); Agnes AI (bloc `sg`). Fine-tuned families SHALL carry the
  bloc of their base family's developer. Pattern stems MUST be specific enough that identifiers
  outside these families do not resolve through them.

#### Scenario: Aggregator rebadges resolve through the passthrough to the underlying developer
- **WHEN** model references `aihubmix/coding-glm-5.3` and `aihubmix/coding-kimi-k3` are
  detected
- **THEN** both resolve to bloc `cn` with developer organisations Zhipu AI and Moonshot AI
  respectively

#### Scenario: Fine-tuned families inherit the base bloc
- **WHEN** model references `openrouter/anthracite-org/magnum-v4-72b` (Qwen2.5 base) and
  `openrouter/thedrummer/cydonia-24b-v4.1` (Mistral Small base) are detected
- **THEN** the first resolves to bloc `cn` and the second to bloc `eu`

#### Scenario: A publisher's exception family outranks its default
- **WHEN** model references `openrouter/aion-labs/aion-2.0` and
  `openrouter/aion-labs/aion-rp-llama-3.1-8b` are detected
- **THEN** the first resolves to bloc `cn` (DeepSeek derivative) and the second to bloc `us`
  (Llama-3.1 base), the longer prefix winning

#### Scenario: New-bloc and namespace families resolve
- **WHEN** model references `aihubmix/agnes-2.5-flash`, `openrouter/perplexity/sonar`, and
  `azure_ai/whisper` are detected
- **THEN** they resolve to blocs `sg`, `us`, and `us` respectively

#### Scenario: Generic stems do not over-match
- **WHEN** unrelated model references sharing a generic stem prefix (for example a
  hypothetical `l2-classic`, `hy-line-2`, or `coding-copilot-x`) are detected
- **THEN** they do not resolve through the new patterns and keep provenance `unknown`

### Requirement: MAI, Ember, Aya Expanse, and companion model families resolve provenance

The bundled provenance map SHALL resolve the model families surfaced by the 2026-09-30 freshness run
to their developer organisations' blocs, keeping the full literal as evidence: Microsoft AI mai-
cyber and mai-image, OpenAI fw-gpt-oss (Fireworks-on-Foundry redistribution), and Google deep-
research and virtual-try-on (bloc `us`); Cohere c4ai (bloc `ca`); Zhipu's zai-org Hugging Face org
and Fireworks Research's ember —

#### Scenario: MAI, Ember, Aya Expanse, and companion model families resolve provenance details

- **WHEN** the detailed conditions for this requirement apply
- **THEN** the following rules apply: a post-train of Moonshot AI's Kimi K3 that inherits the base
  family's bloc (bloc `cn`); and Apodex's apodex family, folded in as follow-on drift (bloc `us`).
  Together AI's Tev1-4B-experimental SHALL resolve to bloc `cn`, organisation naming Alibaba's
  Qwen3.5-4B base and Together AI's supervised fine-tune, through only the exact owner/version forms
  enumerated in design D2. The former broad `together/` and `together_ai/together/` US patterns
  SHALL be removed rather than left to misclassify present or future Qwen-derived models. The
  `prism/` and `sail/` host route prefixes SHALL pass through so the platforms' third-party catalogs
  resolve via the underlying publisher's patterns. Pattern stems MUST be specific enough that
  identifiers outside these families do not resolve through them.

#### Scenario: Host-platform catalogs resolve through the passthrough
- **WHEN** model references `prism/deepseek-v4-flash` and `sail/zai-org/GLM-5.3` are detected
- **THEN** both resolve to bloc `cn` with developer organisations DeepSeek and Zhipu AI respectively

#### Scenario: Ember inherits the Kimi base bloc
- **WHEN** a model reference `openrouter/fireworks/ember-1` is detected
- **THEN** it resolves to bloc `cn` with an organisation label naming both Moonshot AI and the
  Fireworks post-train

#### Scenario: New MAI lines and FW redistribution resolve
- **WHEN** model references `azure_ai/MAI-Cyber-1-Flash`, `azure_ai/MAI-Image-2.6`, and
  `azure_ai/FW-GPT-OSS-120B` are detected
- **THEN** the first two resolve to bloc `us` with organisation Microsoft AI and the third to
  bloc `us` with organisation OpenAI

#### Scenario: Cohere For AI, Google, and Apodex families resolve
- **WHEN** model references `c4ai-aya-expanse-32b`,
  `gemini/deep-research-max-preview-04-2026`, `vertex_ai/virtual-try-on-001`, and
  `openrouter/apodex/apodex-1.1-mini:free` are detected
- **THEN** the first resolves to bloc `ca` and the other three to bloc `us`

#### Scenario: Tev1 inherits Qwen without a broad Together default
- **WHEN** references `tev1-4b-experimental`, `together/tev1-4b-experimental`,
  `together_ai/together/tev1-4b-experimental`, `togethercomputer/tev1-4b-experimental`, and
  `openrouter/togethercomputer/tev1-4b-experimental` are detected, followed by an unrelated
  `together/unknown-future-model`
- **THEN** every Tev1 form resolves to cn with Alibaba and Together AI named, while the unrelated
  future model does not inherit Together AI/us

### Requirement: Nimble, Laya, Strands Decider, and Clef model families resolve provenance

The bundled provenance map SHALL resolve the model families surfaced by the 2026-10-05 freshness run
to their base families' blocs, keeping the full literal as evidence: Bespoke Nimble (LoRA on
Qwen3.5-9B) and Strands Decider (LoRA + pointer head on Qwen3.5-2B, AWS-published) inherit Alibaba's
bloc (bloc `cn`); the three Laya checkpoints inherit their encoder bases' bloc —

#### Scenario: Nimble, Laya, Strands Decider, and Clef model families resolve provenance details

- **WHEN** the detailed conditions for this requirement apply
- **THEN** the following rules apply: ModernBERT-large (Answer.AI/LightOn, assigned via the
  Answer.AI-led release) for english and typed-decisions, JHU mmBERT for multilingual — and
  Cloudflare's clef line resolves as Cloudflare's own (bloc `us`). Because the name collides with
  the existing Nimbleway provider, a bare `nimble` stem SHALL NOT exist: Bespoke's model resolves
  only via qualified forms. Pattern stems MUST be specific enough that identifiers outside these
  families do not resolve through them.

#### Scenario: Qwen adapters inherit Alibaba's bloc
- **WHEN** model references `bespokelabs/Bespoke-Nimble-9B` and
  `strands-decider-2B-hobson-v19` are detected (the route-prefixed litellm forms are
  covered by the freshness checker's suffix walk)
- **THEN** both resolve to bloc `cn` with organisation labels naming Alibaba and the
  respective tuner (Bespoke, AWS Strands)

#### Scenario: Qualified Nimble route forms resolve without a bare stem
- **WHEN** model references `bespoke/nimble` and `bespoke/nimble-latest` are detected
- **THEN** both resolve to bloc `cn`

#### Scenario: Laya checkpoints inherit encoder-base blocs
- **WHEN** model references `laya/english`, `laya/multilingual`, and
  `laya/typed-decisions` are detected
- **THEN** all three resolve to bloc `us` with organisation labels naming the encoder base
  and the Laya tune

#### Scenario: Clef resolves via the hub-qualified pattern
- **WHEN** model references `cloudflare/@cf/cloudflare/clef-flash` and `cloudflare/clef`
  are detected by the freshness checker's suffix walk
- **THEN** both are covered by the `cloudflare/clef` pattern resolving to bloc `us` with
  organisation Cloudflare

#### Scenario: Generic stems do not over-match
- **WHEN** unrelated model references sharing a stem prefix (for example a hypothetical
  `nimble-search-1` or `clefable-2b`) are detected
- **THEN** `nimble-search-1` does not resolve through any new pattern (no bare `nimble`
  stem exists) and `clefable-2b` does not resolve through the clef pattern; both keep
  provenance `unknown`

### Requirement: Bedrock India-region prefix and azure/whisper form resolve provenance

The bundled provenance map SHALL treat the Bedrock cross-region inference-profile prefix `in.`
(India) as a passthrough org: the prefix carries no provenance, so it is stripped and the remainder
matched against the family patterns, exactly as the existing `us.`, `eu.`, `apac.`, `au.`, `jp.`,
`global.`, and `us-gov.` region prefixes are.

#### Scenario: Bedrock India-region prefix and azure/whisper form resolve provenance details

- **WHEN** the detailed conditions for this requirement apply
- **THEN** the following rules apply: The map SHALL also resolve the qualified `azure/whisper` form
  — the same OpenAI model already covered as `azure_ai/whisper`, now carried by litellm under the
  `azure` provider namespace — to OpenAI (bloc `us`). A bare `whisper` stem SHALL NOT exist: the
  name collides with unrelated identifiers (for example `whispering-pines`), so the model resolves
  only via qualified forms.

#### Scenario: India-region inference profile resolves through the passthrough
- **WHEN** a model reference `in.moonshotai.kimi-k3` is detected
- **THEN** the `in.` region prefix is stripped and the remainder resolves through the
  `moonshotai.` pattern to bloc `cn` with organisation Moonshot AI

#### Scenario: azure/whisper resolves like azure_ai/whisper
- **WHEN** a model reference `azure/whisper` is detected
- **THEN** it resolves to bloc `us` with organisation OpenAI

#### Scenario: Generic stems do not over-match
- **WHEN** unrelated model references sharing a stem prefix (for example a hypothetical
  `whispering-pines` or `in.inhouse-7b` with no family pattern for the remainder) are
  detected
- **THEN** `whispering-pines` does not resolve through any new pattern (no bare `whisper`
  stem exists) and `in.inhouse-7b` strips the region prefix but matches no family pattern;
  both keep provenance `unknown`

### Requirement: MAI-Code, ScaleDown, Copilot Chat, and Microsoft Decision families resolve provenance

The bundled provenance map SHALL resolve the following drift-run families, all patterns matched
case-insensitively, anchored, longest-first per the existing matching rules: - `mai-code` and the
qualified `github_copilot/mai-code` → bloc `us`, organisation Microsoft AI (the MAI-Code in-house
coding-model family, per the official `microsoft/MAI-Code` repository), mirroring the existing
`mai-*` bare/qualified convention.

#### Scenario: MAI-Code, ScaleDown, Copilot Chat, and Microsoft Decision families resolve provenance details

- **WHEN** the detailed conditions for this requirement apply
- **THEN** the following rules apply: - `scaledown/` as an org-namespace prefix → bloc `us`,
  organisation ScaleDown, covering every endpoint name behind it (`classify`, `compress`,
  `decisions`, `extract`, `summarize`): ScaleDown serves its own task-specific small language
  models. NO bare `classify`, `compress`, `decisions`, `extract`, or `summarize` stem SHALL exist —
  each is a generic English word that would over-match unrelated identifiers. The map's tier-2
  provider defaults SHALL map `scaledown` → `us` (a first-party-only provider). - The qualified
  `microsoft_365_copilot/chat` form → bloc `us`, organisation Microsoft. NO bare `chat` stem SHALL
  exist. The provider SHALL carry NO tier-2 default: Microsoft routes Copilot across model vendors,
  so unbound flows remain `unknown`. - `microsoft-decision` and the qualified `azure_ai/microsoft-
  decision` → bloc `cn`, organisation naming base and tuner (`Alibaba (Microsoft Decision-1 post-
  training)`): Microsoft-Decision-1 is Microsoft-published but documented by Microsoft as post-
  trained on Qwen3.5-9B, so the fine-tunes-inherit-base rule assigns Alibaba's bloc (the Bespoke
  Nimble LoRA precedent).

#### Scenario: MAI-Code resolves on both surfaces
- **WHEN** model references `github_copilot/mai-code-1.1-flash` and `mai-code-1-flash` are
  detected
- **THEN** the first resolves through the qualified pattern and the second through the
  bare stem, both to bloc `us` with organisation Microsoft AI

#### Scenario: ScaleDown endpoint names resolve only under the namespace
- **WHEN** model references `scaledown/classify`, `scaledown/compress`,
  `scaledown/decisions`, `scaledown/extract`, and `scaledown/summarize` are detected
- **THEN** each resolves to bloc `us` with organisation ScaleDown

#### Scenario: Generic stems do not over-match
- **WHEN** unrelated model references sharing a stem (for example a hypothetical
  `chat-with-pdfs`, `classification-9b`, or `summarize-pro-2`) are detected
- **THEN** none resolves through any new pattern (no bare `chat`, `classify`,
  `summarize`, or sibling stems exist); each keeps provenance `unknown` unless an
  existing pattern independently covers it

#### Scenario: Copilot Chat resolves qualified; unbound Copilot flows stay unknown
- **WHEN** a model reference `microsoft_365_copilot/chat` is detected, and separately an
  unbound flow on provider `microsoft_365_copilot` carries no model reference
- **THEN** the reference resolves to bloc `us` with organisation Microsoft, and the
  unbound flow keeps provenance `unknown` (the provider has no tier-2 default — Copilot
  routes across model vendors)

#### Scenario: Microsoft-Decision-1 inherits the Qwen bloc
- **WHEN** model references `azure_ai/Microsoft-Decision-1` and `Microsoft-Decision-1`
  are detected
- **THEN** both resolve to bloc `cn` with the organisation label naming base and tuner
  (`Alibaba (Microsoft Decision-1 post-training)`), per the fine-tunes-inherit-base rule
  — publisher branding does not override weight lineage

#### Scenario: Unbound ScaleDown flows inherit the first-party default
- **WHEN** an unbound flow on provider `scaledown` carries no model reference
- **THEN** it resolves provenance `us` via the tier-2 provider default (ScaleDown serves
  only its own models)

### Requirement: Semantic-ranker, SAM, Alibaba video, Beam, and Drex families resolve provenance

The bundled provenance map SHALL resolve the following drift-run families, all patterns matched
case-insensitively, anchored, longest-first per the existing matching rules: - `semantic-ranker` and
the qualified `vertex_ai/semantic-ranker` → bloc `us`, organisation Google (the Ranking API models
on Vertex AI Agent Builder). - The qualified `meta/sam` form → bloc `us`, organisation Meta (the
Segment Anything line).

#### Scenario: Semantic-ranker, SAM, Alibaba video, Beam, and Drex families resolve provenance details

- **WHEN** the detailed conditions for this requirement apply
- **THEN** the following rules apply: NO bare `sam` stem SHALL exist — it prefix-matches unrelated
  identifiers such as `sambanova`. - `happyhorse` → bloc `cn`, organisation Alibaba (closed, API-
  only video family; base lineage undisclosed, so no tuner/base label). `wan2.` and `wan3.` → bloc
  `cn`, organisation naming the Wan-AI publishing line. NO bare `wan` stem SHALL exist — it prefix-
  matches every `wandb/<org>/<model>` identifier. - `beam`, the HF-org form `reflection/beam`, and
  the three observed host-qualified forms `baseten/reflection/beam`, `together_ai/reflection/beam`,
  `nebius/reflection/beam` → bloc `us`, organisation Reflection AI (Beam 1.0, pretrained from
  scratch, Apache-2.0). - The active Drex v2.0 forms `drex-v2.0`, `nace/drex-v2.0`, and `nace-
  ai/drex-v2.0`, and the immutable HF checkpoints `nace-ai/drex-v1.5` and `nace-ai/drex-max-v1` →
  bloc `cn`, organisation naming base and tuner (`Alibaba (Nace Drex post-train)`): v2.0 uses a
  Qwen3.6-35B-A3B backbone, HF v1.5 post-trains Xiaomi MiMo-V2.6-Distill-Qwen-9B, and Max v1
  declares Qwen3.8-27B as its base, so the fine-tunes-inherit-base rule assigns Alibaba's bloc. The
  bare and `nace/` API forms `drex-v1.5`, `nace/drex-v1.5`, `drex-latest`, `nace/drex-latest`,
  `drex-max`, `nace/drex-max`, `drex-max-v1.1`, and `nace/drex-max-v1.1` SHALL NOT inherit
  checkpoint lineage and SHALL keep provenance `unknown`. `nace/drex-v1.0` SHALL remain unresolved
  (lineage undisclosed in primary sources) and retain its existing accept-unknown residue. None of
  the wave-7 providers SHALL carry a tier-2 provenance default.

#### Scenario: Google rerankers resolve on both forms
- **WHEN** model references `vertex_ai/semantic-ranker-default` and
  `semantic-ranker-fast-004` are detected
- **THEN** both resolve to bloc `us` with organisation Google

#### Scenario: SAM resolves only under the Meta namespace
- **WHEN** a model reference `meta/sam-3.1` is detected, and separately a hypothetical
  `sam-3.1` or `sambanova-custom` reference is detected
- **THEN** the first resolves to bloc `us` with organisation Meta, while the others match
  no new pattern (no bare `sam` stem exists) and keep their prior resolution

#### Scenario: Alibaba video families resolve; wandb ids are untouched
- **WHEN** model references `happyhorse-1.0-i2v`, `wan2.7-i2v`, and `wan3.0-video` are
  detected, and separately a `wandb/some-org/some-model` reference is detected
- **THEN** the first three resolve to bloc `cn` with the Alibaba organisation labels,
  while the `wandb` reference matches no new pattern (no bare `wan` stem exists)

#### Scenario: Beam resolves across its distribution forms
- **WHEN** model references `beam-1.0`, `reflection/Beam-1.0-501B-A23B`,
  `baseten/reflection/Beam-1.0`, `together_ai/reflection/Beam-1.0-501B-A23B`, and
  `nebius/reflection/beam` are detected
- **THEN** each resolves to bloc `us` with organisation Reflection AI

#### Scenario: Active Drex and immutable HF checkpoints inherit the Qwen bloc
- **WHEN** model references `drex-v2.0`, `nace/drex-v2.0`, `nace-ai/drex-v2.0`,
  `nace-ai/drex-v1.5`, and `nace-ai/drex-max-v1` are detected
- **THEN** each resolves to bloc `cn` with the organisation label naming base and tuner
  (`Alibaba (Nace Drex post-train)`), per the fine-tunes-inherit-base rule

#### Scenario: Drex API v1.5, latest, Max, and v1.1 stay honestly unknown
- **WHEN** model references `drex-v1.5`, `nace/drex-v1.5`, `drex-latest`,
  `nace/drex-latest`, `drex-max`, `nace/drex-max`, `drex-max-v1.1`, and
  `nace/drex-max-v1.1` are detected
- **THEN** none inherits the cn checkpoint provenance and each keeps provenance `unknown`

#### Scenario: Drex v1.0 stays honestly unknown
- **WHEN** a model reference `nace/drex-v1.0` is detected
- **THEN** it matches no pattern (its base lineage is undisclosed in primary sources) and
  keeps provenance `unknown`

#### Scenario: Wave-7 providers carry no tier-2 defaults
- **WHEN** unbound flows on providers `coralbricks`, `inferenceapis`, `nace`, and
  `openinfer` carry no model reference
- **THEN** each keeps provenance `unknown` (multi-vendor hosts; Nace's lineage is mixed
  with undisclosed API versions)

### Requirement: Azure region-namespace o-series, Clairic, Step-5, and Baseten decision models resolve provenance

The bundled provenance map SHALL resolve the following drift-run families, all patterns matched
case-insensitively, anchored, longest-first per the existing matching rules: - The qualified
`azure/eu/o1`, `azure/eu/o3`, `azure/us/o1`, and `azure/us/o3` forms → bloc `us`, organisation
OpenAI:

#### Scenario: Azure region-namespace o-series, Clairic, Step-5, and Baseten decision models resolve provenance details

- **WHEN** the detailed conditions for this requirement apply
- **THEN** the following rules apply: the Azure namespace has grown region segments, and only the
  bare forms fail to resolve (versioned siblings already match the dash-anchored `o1-`/`o3-`/`o4-`
  patterns via the suffix walk). NO bare `o1` or `o3` stem SHALL be added — the dash anchor is what
  keeps those short stems safe, and the region segments SHALL NOT be added to the passthrough orgs
  (stripping them would expose exactly that bare-stem surface). - The hub-qualified
  `cloudflare/clairic` form → bloc `us`, organisation Cloudflare (the wave-4 `clef` precedent: the
  `@cf/cloudflare/clairic` form is covered through it via the suffix walk). Clairic is Cloudflare's
  own Workers AI extraction model with no disclosed base lineage — own model until lineage says
  otherwise. - `step-5` (version-anchored, matching the existing `step-3.` convention) and the
  qualified `opencode_go/step-5` form → bloc `cn`, organisation StepFun (Shanghai entity, CAC-filed;
  Step 5 Preview is open weights under the StepFun Model License). NO bare `step` stem SHALL exist.
  - The four documented Baseten decision-model forms — `baseten/decision-models/baseten-elephant`,
  `baseten/decision-models/baseten-mammoth`, and the HF-org forms `baselabs/elephant`,
  `baselabs/mammoth` → bloc `cn`, organisation naming base and tuner (`Alibaba (Base Labs post-
  train)`): elephant-1 and mammoth-1 are Base Labs full fine-tunes of Qwen3.5-9B and Qwen3.5-27B
  respectively (stated on the HF cards), so the fine-tunes-inherit-base rule assigns Alibaba's bloc.
  NO bare `elephant`/`mammoth` stems and NO `baseten/decision-models/` namespace wildcard SHALL
  exist — a future Baseten decision model on a non-Qwen base must surface in the drift report rather
  than inherit silently. The `opencode_go` provider SHALL carry NO tier-2 provenance default: it is
  a multi-vendor subscription gateway, and its catalog resolves model-by-model through the existing
  family patterns.

#### Scenario: Azure region-namespace bare forms resolve qualified
- **WHEN** model references `azure/eu/o1`, `azure/eu/o3`, `azure/us/o1`, and
  `azure/us/o3` are detected
- **THEN** all four resolve to bloc `us` with organisation OpenAI

#### Scenario: Azure region-namespace versioned forms stay covered
- **WHEN** the drift coverage check evaluates the `azure/eu/o*` and `azure/us/o*` id
  sets (e.g. `azure/eu/o1-mini`, `azure/us/o4-mini-2025-04-16`)
- **THEN** every id counts as covered — the bare forms via the new qualified patterns,
  the versioned forms via the suffix walk against the pre-existing dash-anchored
  `o1-`/`o3-`/`o4-` patterns, which are unchanged

#### Scenario: Baseten decision models inherit the Qwen bloc
- **WHEN** model references `baseten/decision-models/baseten-elephant-9b-latest`,
  `baseten/decision-models/baseten-mammoth-27b-latest`, `baselabs/elephant-1`, and
  `baselabs/mammoth-1` are detected
- **THEN** each resolves to bloc `cn` with the organisation label naming base and tuner
  (`Alibaba (Base Labs post-train)`), per the fine-tunes-inherit-base rule, and no bare
  `elephant` or `mammoth` stem exists

#### Scenario: Clairic resolves qualified; the hub form is covered by the suffix walk
- **WHEN** a model reference `cloudflare/clairic` is detected, and the drift coverage
  check evaluates `cloudflare/@cf/cloudflare/clairic`
- **THEN** the reference resolves to bloc `us` with organisation Cloudflare, and the hub
  form counts as covered via the suffix walk against the same pattern (the wave-4 `clef`
  precedent)

#### Scenario: Step-5 resolves bare and qualified
- **WHEN** model references `step-5-preview` and `opencode_go/step-5-preview` are
  detected
- **THEN** both resolve to bloc `cn` with organisation StepFun

#### Scenario: Short stems stay guarded
- **WHEN** hypothetical references `o1-preview-clone`, `step-up-7b`, or `o3unknown` are
  detected
- **THEN** none resolves through any new pattern (no bare `o1`, `o3`, or `step` stems
  exist); `o1-preview-clone` still resolves through the pre-existing dash-anchored
  `o1-` pattern exactly as before, and `step-up-7b` keeps provenance `unknown`

#### Scenario: OpenCode Go catalog is covered model-by-model; unbound flows stay unknown
- **WHEN** the drift coverage check evaluates the `opencode_go` catalog (e.g.
  `opencode_go/kimi-k3`, `opencode_go/beam-free`), and separately an unbound flow on
  provider `opencode_go` carries no model reference
- **THEN** every catalog id except the newly-patterned `step-5-preview` counts as covered
  via the suffix walk against the existing family patterns (Moonshot, Reflection AI, and
  so on), and the unbound flow keeps provenance `unknown` (no tier-2 default on a
  multi-vendor gateway)

### Requirement: Wave-9 provider defaults and anchored patterns resolve the drift families

The bundled provenance map SHALL resolve the following drift-run families, all patterns matched
case-insensitively, anchored, longest-first per the existing matching rules: - Tier-2 provider
default `soniox` → bloc `us`: Soniox is a first-party-only provider (its ToS forbids reselling the
service and its catalog is exclusively its own speech models), which is exactly the provider-default
contract.

#### Scenario: Wave-9 provider defaults and anchored patterns resolve the drift families details

- **WHEN** the detailed conditions for this requirement apply
- **THEN** the following rules apply: The whole `stt` family — the legacy unversioned `stt-rt-
  preview` form and the versioned `stt-rt-v3…v5` / `stt-async-*` ids — resolves through it. NO bare
  `stt`, `stt-rt`, or `stt-async` stem SHALL be added: speech-to-text shorthand is generic
  vocabulary that no single vendor may claim. - `eu-jeff` → bloc `eu`, organisation Bevelites
  (eu/jev): eu/jev serves only its own decision model, so the dash-anchored brand stem is safe to
  claim; model references (`eu-jeff-latest`, `eu-jeff-1.0.0`, and the `eu_jev/`-qualified forms via
  the suffix walk) resolve at the pattern tier. The vendor discloses no base-model lineage, so the
  classification is by operator (Bevelites GmbH, Germany) — if lineage is ever disclosed, the
  pattern SHALL be revisited. A tier-2 provider default `eu_jev` → `eu` SHALL also exist: the
  provider is first-party-only, so unbound flows on the provider resolve by operator too. (The drift
  coverage check only credits provider defaults for speech-category providers, so the pattern — not
  the default — is what covers the `eu_jev/eu-jeff-*` ids there.) - `lfm2.` → bloc `us`,
  organisation Liquid AI: LFM2.5 is Liquid AI's own architecture (MIT CSAIL spin-out) with extended
  pre-training over LFM2 — dot-anchored per the `step-3.` convention, covering LFM2.5 and future
  LFM2.x point releases. NO bare `lfm` stem SHALL exist. - `baseten/decision-models/baseten-joey` →
  bloc `cn`, organisation naming base and tuner (`Alibaba (Base Labs post-train)`): joey-1 is post-
  trained from Qwen3.5-2B (Baseten's own announcement), so the fine-tunes-inherit-base rule assigns
  Alibaba's bloc — the same org label as the wave-8 elephant/mammoth entries. NO `baseten/decision-
  models/` namespace wildcard SHALL exist: a future Base Labs model on a non-Qwen base must surface
  in the drift report rather than inherit silently. - `motif-3` → bloc `kr`, organisation Motif
  Technologies: Motif-3 is a from-scratch 314B MoE ("fully in-house, proprietary design" per the
  model card) from a Korean sovereign-AI national-team lab. Version-anchored; NO bare `motif` stem
  SHALL exist (common English word). - The providers `streamlake`, `kyma`, `aiand`,
  `clf_ai_gateway`, `zerogpu`, and `refuseless` SHALL carry NO tier-2 provenance default: each is
  multi-vendor (or, for refuseless, multi-lineage), so their catalogs resolve model-by-model through
  the existing family patterns. (`bigmodel` is not a new provider: it aliases to the existing
  `zhipu` entry, whose pre-existing tier-2 `cn` default is unchanged — honest for the whole current
  catalog since the third-party Vidu models are also cn-bloc.) - The families `abliteration/`
  (catalog placeholder ids on a non-provider namespace, per-id lineage undisclosed) and `kyma/sonar`
  (upstream model not identified in any primary source) SHALL remain provenance `unknown`, recorded
  as acknowledged residue in `scripts/kb_drift_aliases.json` with dated judgments — accept unknown
  rather than guess a bloc (the Drex v1.0 precedent).

#### Scenario: Soniox speech flows resolve through the provider default
- **WHEN** an unbound flow on provider `soniox` carries no model reference, and the
  drift coverage check evaluates the `soniox/stt-*` id set (e.g. `soniox/stt-rt-preview`,
  `soniox/stt-rt-v5`, `soniox/stt-async-v5`)
- **THEN** the unbound flow resolves to bloc `us` via the tier-2 provider default,
  every id in the set counts as covered (the first-party speech-provider rule), and
  no bare `stt` stem exists in the pattern map

#### Scenario: eu/jev model ids resolve via the brand stem; unbound flows via the default
- **WHEN** a model reference `eu-jeff-1.0.0` is detected, the drift coverage check
  evaluates the qualified forms `eu_jev/eu-jeff-1.0.0` and `eu_jev/eu-jeff-latest`,
  and separately an unbound flow on provider `eu_jev` carries no model reference
- **THEN** the reference resolves to bloc `eu` with organisation Bevelites (eu/jev)
  via the `eu-jeff` pattern, the qualified forms count as covered via the drift
  check's suffix walk against the same pattern, and the unbound flow resolves to bloc
  `eu` via the tier-2 provider default — both classifying by operator while the
  vendor's base-model lineage remains undisclosed

#### Scenario: LFM2.5 resolves via the dot-anchored stem
- **WHEN** a model reference `lfm2.5-7b-chat` is detected, and the drift coverage
  check evaluates the qualified form `zerogpu/LFM2.5-1.2B-Instruct`
- **THEN** the reference resolves to bloc `us` with organisation Liquid AI via the
  `lfm2.` anchor, and the qualified form counts as covered via the drift check's
  suffix walk against the same pattern

#### Scenario: Baseten's joey inherits the Qwen bloc
- **WHEN** a model reference `baseten/decision-models/baseten-joey-2b-latest` is
  detected
- **THEN** it resolves to bloc `cn` with the organisation label naming base and tuner
  (`Alibaba (Base Labs post-train)`), per the fine-tunes-inherit-base rule

#### Scenario: Motif-3 resolves to kr via the version anchor
- **WHEN** a model reference `motif-3` is detected, and the drift coverage check
  evaluates the qualified form `aiand/motif-technologies/motif-3`
- **THEN** the reference resolves to bloc `kr` with organisation Motif Technologies
  via the version-anchored `motif-3` pattern, and the qualified form counts as
  covered via the drift check's suffix walk against the same pattern

#### Scenario: Guarded stems stay unknown
- **WHEN** hypothetical references `stt-9-ultra`, `lfma-7b`, or
  `motif-blank-7b` are detected
- **THEN** none resolves through any pattern (no bare `stt`, `stt-rt`, `stt-async`,
  `lfm`, or `motif` stems exist) and each keeps provenance `unknown` — while a form
  like `lfm-turbo-7b` continues to resolve through the pre-existing dash-anchored
  `lfm-` pattern, exactly as before this wave

#### Scenario: Multi-vendor wave-9 providers carry no tier-2 default
- **WHEN** unbound flows on providers `streamlake`, `kyma`, `aiand`,
  `clf_ai_gateway`, `zerogpu`, or `refuseless` carry no model reference
- **THEN** each keeps provenance `unknown` (no tier-2 default on a multi-vendor or
  multi-lineage provider)

#### Scenario: Refuseless catalog ids resolve through existing base patterns
- **WHEN** the drift coverage check evaluates the `refuseless` catalog (e.g.
  `refuseless/glm-5.3-abliterated`, `refuseless/deepseek-v4.1-flash-abliterated`)
- **THEN** every id counts as covered via the suffix walk against the pre-existing
  anchored GLM and DeepSeek family patterns, which are unchanged

#### Scenario: Acknowledged residue stays unknown
- **WHEN** model references `abliteration/abliterated-model` and `kyma/sonar` are
  detected
- **THEN** both keep provenance `unknown`, and the drift report carries them only as
  acknowledged residue with dated judgments in `scripts/kb_drift_aliases.json`

### Requirement: Wave-10 reseller families, dash-normalized anchors, and new labs resolve provenance

The bundled provenance map SHALL resolve the following drift-run families, all patterns matched
case-insensitively, anchored, longest-first per the existing matching rules: -
`empiriolabs/perplexity-` → bloc `us`, organisation Perplexity: the reseller's `perplexity-*` ids
are genuine Perplexity models (author disclosed on the vendor's own model pages). The pattern is
qualified to the reseller namespace — NO bare `perplexity-` stem SHALL be added.

#### Scenario: Wave-10 reseller families, dash-normalized anchors, and new labs resolve provenance details

- **WHEN** the detailed conditions for this requirement apply
- **THEN** the following rules apply: - `seed-2-` → bloc `cn`, organisation ByteDance, and `step-3-`
  → bloc `cn`, organisation StepFun: dash-normalized forms of families whose dot-anchored patterns
  (`seed-2.`, `step-3.`) already exist. Both SHALL remain version-anchored; no bare `seed` or `step`
  stem. - `stepaudio-` → bloc `cn`, organisation StepFun; `tongyi-embedding-vision` → bloc `cn`,
  organisation Alibaba; `skylark-embedding` → bloc `cn`, organisation ByteDance. NO bare `skylark`
  stem SHALL exist (common English word). - `fugu-` → bloc `jp`, organisation Sakana AI: Sakana's
  Fugu orchestration models; the existing `sakana/` pattern cannot cover the reseller's unqualified
  `fugu-*` ids. - `aplomb-1` → bloc `cn`, organisation naming base and tuner (`Alibaba (EmpirioLabs
  post-train)`): EmpirioLabs' first-party model is a documented fine-tune of Qwen3.5-4B, so the
  fine-tunes-inherit-base rule applies. - `jina-reranker-m0`, `jina-reranker-v3`, and `jina-
  reranker-v3.5` → bloc `cn`, organisation naming base and tuner (`Alibaba (Jina AI post-train)`):
  all three rerankers document Qwen bases on their HF cards (Qwen2-VL-2B-Instruct and Qwen3-0.6B).
  The m0 and v3.5 patterns are exact version-anchored stems; v3 has the same assignment as its
  longer v3.5 successor. The jina-bert-based v1/v2 line (own lineage, covered by the `jina_ai`
  tier-2 `eu` default, which is unchanged) is NOT swept into the cn claim. - `grok4.` → bloc `us`,
  organisation xAI: the undashed Grok 4.6 alias (official id is dashed `grok-4.6`); dot-anchored,
  sibling of the existing `grok-` pattern. - `ripple-65b` → bloc `us`, organisation Ricursive
  Intelligence (from-scratch 64.8B, Apache-2.0); `rnj-1` → bloc `us`, organisation Essential AI
  (from-scratch 8B, Apache-2.0). Both version-anchored — NO bare `ripple` or `rnj` stem. -
  `together_ai/elorian-labs/glimpse-1.0` SHALL remain provenance `unknown`, recorded as acknowledged
  residue: Elorian AI post-trained it from an unnamed open-weights base, and lineage undisclosed
  means accept unknown rather than guess a bloc (the Drex v1.0 precedent). - The providers
  `empiriolabs`, `hostinger_router`, and `wally` SHALL carry NO tier-2 provenance default: all three
  serve multi-vendor catalogs.

#### Scenario: Reseller Perplexity ids resolve qualified
- **WHEN** model references `empiriolabs/perplexity-sonar-pro` and
  `empiriolabs/perplexity-advanced-deep-research` are detected
- **THEN** both resolve to bloc `us` with organisation Perplexity via the qualified
  `empiriolabs/perplexity-` pattern, and no bare `perplexity-` stem exists

#### Scenario: Dash-normalized Seed and Step forms resolve beside the dot anchors
- **WHEN** model references `seed-2-0-pro`, `seed-2-1-turbo`, `step-3-5-flash`,
  `step-3-5-flash-2603`, and `step-3-7-flash` are detected
- **THEN** the seed forms resolve to bloc `cn` with organisation ByteDance and the step
  forms to bloc `cn` with organisation StepFun, via the dash anchors — while the
  pre-existing dot-anchored forms (`seed-2.0-pro`, `step-3.5-flash`) resolve exactly as
  before

#### Scenario: StepAudio, Tongyi, and Skylark forms resolve to cn
- **WHEN** model references `stepaudio-2-5-chat`, `tongyi-embedding-vision-flash`, and
  `skylark-embedding-vision` are detected
- **THEN** they resolve to bloc `cn` with organisations StepFun, Alibaba, and ByteDance
  respectively, and no bare `skylark` stem exists

#### Scenario: Fugu resolves to Sakana AI
- **WHEN** model references `fugu-max` and `fugu-ultra-v2-0` are detected
- **THEN** both resolve to bloc `jp` with organisation Sakana AI

#### Scenario: Aplomb-1 inherits the Qwen bloc
- **WHEN** a model reference `aplomb-1` is detected
- **THEN** it resolves to bloc `cn` with the organisation label naming base and tuner
  (`Alibaba (EmpirioLabs post-train)`), per the fine-tunes-inherit-base rule

#### Scenario: Qwen-based Jina rerankers inherit cn; the earlier line stays eu
- **WHEN** model references `jina-reranker-m0`, `jina-reranker-v3`, and
  `jina-reranker-v3.5` are detected, and separately an unbound flow on provider `jina_ai` carries no
  model reference
- **THEN** all three reranker references resolve to bloc `cn` with the organisation label naming base
  and tuner (`Alibaba (Jina AI post-train)`), and the unbound flow resolves to bloc `eu` via the
  unchanged `jina_ai` tier-2 default

#### Scenario: Undashed grok4.6 resolves via the dot anchor
- **WHEN** model references `gmi/xai/grok4.6` and a bare `grok4.6` are detected
- **THEN** the bare reference resolves to bloc `us` with organisation xAI via the
  `grok4.` anchor, and the qualified form counts as covered via the drift check's
  suffix walk against the same pattern

#### Scenario: Ripple and Rnj-1 resolve to their from-scratch US labs
- **WHEN** model references `gmi/gmicloud/Ripple-65B-Preview`,
  `together_ai/ricursive-ai/Ripple-65B-Preview`, and
  `together_ai/essentialai/rnj-1-instruct` are evaluated by the drift coverage check
- **THEN** all three count as covered via the suffix walk against the `ripple-65b` and
  `rnj-1` patterns, and a bare detected reference `ripple-65b-preview` resolves to bloc
  `us` with organisation Ricursive Intelligence

#### Scenario: Guarded stems stay unknown
- **WHEN** hypothetical references `seed-9`, `step-up-7b`, `skylark-7b`,
  `ripple-effect-3b`, or `perplexity-clone` are detected
- **THEN** none resolves through any new pattern (no bare `seed`, `step`, `skylark`,
  `ripple`, or `perplexity-` stems exist) and each keeps provenance `unknown`

#### Scenario: Glimpse-1.0 stays unknown as acknowledged residue
- **WHEN** the drift coverage check evaluates `together_ai/elorian-labs/glimpse-1.0`
- **THEN** the id keeps provenance `unknown` and the drift report carries it only as
  acknowledged residue with a dated judgment in `scripts/kb_drift_aliases.json`

#### Scenario: Wave-10 providers carry no tier-2 default
- **WHEN** unbound flows on providers `empiriolabs`, `hostinger_router`, or `wally`
  carry no model reference
- **THEN** each keeps provenance `unknown` (no tier-2 default on a multi-vendor
  catalog)

### Requirement: Replicate hosting namespace is provenance-transparent

The provenance matcher SHALL treat the leading `replicate/` namespace as a hosting qualifier and
strip it before applying anchored model-family patterns. Owner and publisher namespaces following
it SHALL remain load-bearing; no Replicate provider-level provenance default SHALL be added.

#### Scenario: SDK and LiteLLM-qualified forms agree
- **GIVEN** an owner-qualified pattern resolves `recraft-ai/recraft-v3`
- **WHEN** references `recraft-ai/recraft-v3` and `replicate/recraft-ai/recraft-v3` are matched
- **THEN** both resolve to the same Recraft organisation and `us` bloc

#### Scenario: Hosting namespace does not make tools into models
- **WHEN** an exact Replicate tool or undisclosed-lineage id is listed in the wave-11 residue set
- **THEN** it remains without a provenance match and the residue entry applies only to that exact id

### Requirement: Wave-11 model families resolve through anchored patterns

The bundled provenance map SHALL resolve the source-backed wave-11 families using the exact patterns
and organisations specified in design: OpenAI CSAM/us; TypeSafe Jev/us; Alibaba Wan/cn; Bria/il;
ElevenLabs/us; HeyGen Avatar/us; Ideogram/ca; Inworld/us; Kuaishou Kling/cn; Lightricks LTX/il; Luma
Photon/us; Real-ESRGAN/cn; Isaac/cn by Qwen inheritance; PlayAI/us; Pruna's disclosed FLUX/eu,
HiDream/cn, Wan/cn, and LTX/il derivatives; QuiverAI/ca;

#### Scenario: Wave-11 model families resolve through anchored patterns details

- **WHEN** the detailed conditions for this requirement apply
- **THEN** the following rules apply: Recraft/us; Resemble AI/us; Sync Labs/us; and Nace's pinned
  open Max v1/cn. Every pattern SHALL be owner-qualified except the distinctive bare stems
  explicitly approved in design D3. Fine-tunes and optimized deployments SHALL name the base and
  post-trainer/optimizer in their organisation labels.

#### Scenario: Named model variants share their family provenance
- **WHEN** references include `replicate/ideogram-ai/ideogram-v3-turbo`,
  `replicate/wan-video/wan-2.7-videoedit`, `replicate/lightricks/ltx-2.3-pro`,
  `replicate/recraft-ai/recraft-v4.1-utility-pro`, and `replicate/resemble-ai/chatterbox-turbo`
- **THEN** they resolve respectively to ca/Ideogram AI, cn/Alibaba Wan, il/Lightricks, us/Recraft,
  and us/Resemble AI

#### Scenario: Derivatives retain base-weight provenance
- **WHEN** references include `replicate/prunaai/flux-fast`,
  `replicate/prunaai/hidream-l1-fast`, and `replicate/perceptron-ai-inc/isaac-0.1`
- **THEN** they resolve to eu with Black Forest Labs and Pruna identified, cn with HiDream and
  Pruna identified, and cn with Alibaba Qwen plus Perceptron/Google components identified

#### Scenario: Full runtime ids resolve beyond drift suffixes
- **WHEN** references `vercel_ai_gateway/typesafe-ai/jev` and
  `openrouter/perceptron/isaac-0.1` are matched directly
- **THEN** the first resolves to us/TypeSafe AI and the second to cn with Alibaba Qwen plus
  Perceptron/Google components identified

#### Scenario: Isaac overrides only its OpenRouter Perceptron family
- **WHEN** references `openrouter/perceptron/isaac-0.1` and
  `openrouter/perceptron/perceptron-mk1` are matched directly
- **THEN** Isaac resolves to cn while the other Perceptron model retains us/Perceptron AI

#### Scenario: Generic near-misses remain unresolved
- **WHEN** references such as `replicate/luma/photography`, `replicate/quiverai/arrow-2`,
  `replicate/lightricks/ltx-9`, `wan-9`, `react-2`, or `recraft-v4` without an approved namespace
  are evaluated
- **THEN** none gains provenance through an overbroad wave-11 pattern

### Requirement: Wave-11 tools and undisclosed lineage remain exact residue

The 57 full-key ids enumerated in design's exact-residue section SHALL be acknowledged individually
as search/tool/pipeline operations or models with undisclosed lineage: 55 ids from the original
145-id fixture (including `webiq/search`), plus the two non-fixture Nace routes
`nace/drex-latest` and `nace/drex-v1.5`. No whole-provider, whole-publisher, or generic family
residue prefix SHALL be added, and future variants SHALL remain reviewable.

#### Scenario: Composite applications do not inherit component provenance
- **WHEN** the drift check evaluates `replicate/flux-kontext-apps/cartoonify`,
  `replicate/elevenlabs/dubbing`, and `replicate/veed/fabric-1.0`
- **THEN** each is acknowledged by its exact residue entry and no provenance bloc is inferred from
  a component, developer domicile, or product name

#### Scenario: Future variants are not swallowed
- **WHEN** a new id differs from an exact residue key, for example
  `replicate/veed/fabric-2.0`
- **THEN** the exact residue entry does not acknowledge it

### Requirement: Bedrock Geo CA qualifier is provenance-transparent

The provenance matcher SHALL treat the bounded leading `ca.` Bedrock inference-profile qualifier
like the existing geographic qualifiers and match the underlying model family. It SHALL NOT infer
Canadian provenance or residency from that qualifier.

#### Scenario: Geo CA Amazon and Anthropic ids resolve to their developers
- **WHEN** references `ca.amazon.nova-lite-v1:0`, `ca.anthropic.claude-haiku-5-5`, and
  `ca.anthropic.claude-sonnet-5-5` are matched
- **THEN** they resolve respectively to Amazon/us, Anthropic/us, and Anthropic/us

#### Scenario: Incomplete geographic ids remain unresolved
- **WHEN** references `ca`, `ca-central-1`, or `ca.unknown.model` are matched
- **THEN** none gains provenance from the `ca.` qualifier

### Requirement: Wave-12 source-backed model families resolve through anchored patterns

The bundled provenance map SHALL resolve the 41 directly attributable wave-12 ids using the exact
anchors, organisations, and blocs enumerated in design D2.

#### Scenario: Wave-12 source-backed model families resolve through anchored patterns details

- **WHEN** the detailed conditions for this requirement apply
- **THEN** the following rules apply: These comprise Gnani Prisma/in; Gradium TTS/eu; Vispark
  Vision/in; Jina v5 text/omni small/cn and nano/eu with their named base and component
  organisations; Cohere Tiny Aya and North/ca; Respan Span/us; Baseten Bison and Groundhog/us by
  Gemma inheritance; Ideogram/ca; Juggernaut Flux/eu by FLUX inheritance; Sarvam-105B/in; Cartesia
  Sonic/us; Liquid d1/us; Adept Fuyu/us; Google Genie/us; Kev/cn and Tev1/cn by Qwen inheritance;
  Kokoro/us by StyleTTS2 inheritance; and Zyphra Zamba2/us. Patterns SHALL use the approved
  owner/version qualification and SHALL NOT introduce broad generic stems or new multi-model
  provider defaults. Fine-tune organisation labels SHALL name both base and post-trainer.

#### Scenario: Mixed Jina backbones retain distinct provenance
- **WHEN** the four Jina v5 text/omni small/nano base ids and task-suffixed variants are matched
- **THEN** small variants resolve to cn/Alibaba with Jina post-training and nano variants to
  eu/EuroBERT with Jina post-training, with Qwen auxiliary encoders named where applicable

#### Scenario: Derivatives inherit disclosed bases
- **WHEN** references `baseten/decision-models/baseten-bison-latest`,
  `rundiffusion/juggernaut-pro-flux`, `openrouter/jaredpalmer/kev-4b`,
  `together_ai/hexgrad/kokoro-82m`, and `openrouter/togethercomputer/tev1-4b-experimental`
  are matched
- **THEN** they resolve respectively to us/Google, eu/Black Forest Labs, cn/Alibaba,
  us/Columbia University, and cn/Alibaba, with the post-trainer identified in each organisation

#### Scenario: Full provider and gateway keys resolve at runtime
- **WHEN** the fully qualified Together, OpenRouter, NIM, Cohere, and Gradium forms enumerated in
  design D2 are matched directly rather than through drift suffixes
- **THEN** each resolves to the same provenance as its canonical owner/model form

#### Scenario: Generic near-misses and future versions remain reviewable
- **WHEN** near-misses such as bare `prisma`, `default`, `sonic`, `d1`, `genie-5`, `north-star-1.0`,
  `jina-embeddings-v6-text-small`, `gradium-tts-202701`, or `vispark/visionary` are matched
- **THEN** none gains provenance through a wave-12 pattern

### Requirement: Pruna P-Image-Ideogram remains exact unknown-lineage residue

The full key `together_ai/prunaai/p-image-ideogram` SHALL be acknowledged individually because its
base checkpoint and fine-tune relationship are undisclosed. No Pruna or Ideogram provenance SHALL
be inferred from collaboration, namespace, or prompt-schema compatibility, and no prefix residue
SHALL hide future variants.

#### Scenario: Current id is acknowledged without assigning a bloc
- **WHEN** the drift check evaluates `together_ai/prunaai/p-image-ideogram`
- **THEN** the exact residue reason applies and no provenance match is invented

#### Scenario: Future variant remains actionable
- **WHEN** the drift check evaluates `together_ai/prunaai/p-image-ideogram-v2`
- **THEN** the exact residue entry does not acknowledge it

### Requirement: Perplexity multi-vendor models resolve by developer

Perplexity and Perplexity Orchestrator model references SHALL resolve to the developer of the
selected weights, not to Perplexity by default. The bundled map MUST NOT contain a broad
`perplexity/` mapping or a `perplexity` provider-level default. Existing first-party Sonar and
`pplx-` mappings SHALL remain `us`, and the publisher-qualified `openrouter/perplexity/` mapping
SHALL remain unchanged. An unbound Perplexity flow or an unrecognised third-party model SHALL
keep provenance `unknown`.

#### Scenario: Third-party API-form models resolve to their developers

- **WHEN** API-form model references `perplexity/glm-5.3`,
  `perplexity/deepseek-v4-pro-0813`, `perplexity/kimi-k3`, and
  `perplexity/mistral-7b-instruct` are matched directly, including without LiteLLM's outer route
- **THEN** they resolve respectively to Zhipu AI/`cn`, DeepSeek/`cn`, Moonshot AI/`cn`, and
  Mistral AI/`eu`, never to Perplexity/`us`

#### Scenario: Orchestrator catalog resolves through vendor and family namespaces

- **WHEN** the coverage check evaluates `perplexity_orchestrator/openai/gpt-6-luna`,
  `perplexity_orchestrator/anthropic/claude-haiku-5-5`, and
  `perplexity_orchestrator/perplexity/glm-5.3`
- **THEN** they count as covered through OpenAI/`us`, Anthropic/`us`, and Zhipu AI/`cn`
  respectively

#### Scenario: First-party Perplexity models retain US provenance

- **WHEN** model references `openrouter/perplexity/sonar`, `perplexity/sonar-pro`, and
  `pplx-decider-latest` are matched
- **THEN** each resolves to Perplexity/`us`

#### Scenario: Ambiguous Perplexity flows stay unknown

- **WHEN** an unbound flow on provider `perplexity` has no model reference, or a reference such as
  `perplexity/perplexity/future-model` matches no developer pattern
- **THEN** its provenance is `unknown`; neither a provider default nor a broad `perplexity/`
  mapping assigns `us`

### Requirement: Wave-13 ByteDance image models resolve provenance

The bundled provenance map SHALL resolve the six wave-13 Volcengine image-model IDs through
anchored `seedream-` and `dola-seedream-` family patterns to ByteDance, bloc `cn`. The patterns
SHALL retain their dash anchors and MUST NOT introduce a bare `seedream`, `dola`, or provider-level
Volcengine default.

#### Scenario: Seedream and Dola Seedream references resolve

- **WHEN** references `seedream-4-0-250828`, `seedream-4-5-251128`,
  `seedream-5-0-lite-260128`, `dola-seedream-5-0-flash-260915`,
  `dola-seedream-5-0-pro-260628`, and `dola-seedream-5-5-261028` are matched directly or evaluated
  with their `volcengine/` qualifier by the coverage check
- **THEN** all six resolve to ByteDance, bloc `cn`

#### Scenario: Similar names do not inherit ByteDance provenance

- **WHEN** hypothetical references `seedream`, `seedling-1b`, or `dola-other-model` are matched
- **THEN** none resolves through a wave-13 pattern and each keeps provenance `unknown`

### Requirement: Wave-13 tools and routing products remain unassigned

The system SHALL leave Nace Parse effort IDs, Perplexity search and preset products, and Perplexity
automatic routing without model-weight provenance. The three current Nace IDs SHALL be acknowledged
by exact residue entries; Perplexity non-model products SHALL use exact or product-bounded residue
entries. No generic `parse`, `search`, `preset`, or `auto` model pattern SHALL be added, and future
Nace variants SHALL remain actionable.

#### Scenario: Nace Parse efforts are acknowledged without lineage

- **WHEN** the coverage check evaluates `nace/parse-low`, `nace/parse-medium`, and `nace/parse-high`
- **THEN** each remains without a provenance match and is counted only as exact, source-backed
  document-processing residue

#### Scenario: A future Nace Parse variant remains reviewable

- **WHEN** the coverage check evaluates `nace/parse-ultra`
- **THEN** the exact wave-13 residue entries do not acknowledge it and it remains actionable

#### Scenario: Perplexity non-model products receive no lineage

- **WHEN** references `perplexity/search`, `perplexity/preset/fast-search`, or
  `perplexity_orchestrator/perplexity/auto` are evaluated
- **THEN** none receives Perplexity or selected-model provenance, and any residue classification is
  limited to the named search product, preset namespace, or exact automatic-routing ID

### Requirement: Wave-13 Pruna lip-sync lineage remains unknown

The full key `replicate/prunaai/p-video-2-pro-lipsync` SHALL be acknowledged individually because
Pruna's endpoint documentation identifies no base checkpoint. The sibling Avatar endpoint's MiniMax
H3 lineage MUST NOT transfer to this lip-sync endpoint, and no prefix residue SHALL hide future
variants.

#### Scenario: Current lip-sync endpoint is acknowledged without assigning a bloc

- **WHEN** the drift check evaluates `replicate/prunaai/p-video-2-pro-lipsync`
- **THEN** the exact undisclosed-lineage residue applies and no provenance match is invented

#### Scenario: Future lip-sync variant remains actionable

- **WHEN** the drift check evaluates `replicate/prunaai/p-video-2-pro-lipsync-v2`
- **THEN** the exact residue entry does not acknowledge it

### Requirement: Lyceum catalog retains underlying model provenance

Lyceum model references SHALL resolve through the underlying publisher and model-family patterns.
The provider MUST NOT gain a provider-level provenance default. All 14 current Lyceum IDs enumerated
in design D1 SHALL count as covered without adding Lyceum-specific duplicate model patterns.

#### Scenario: Current Lyceum catalog resolves through existing families

- **WHEN** the coverage check evaluates the current Lyceum GLM, Kimi, DeepSeek, MiniMax, and Qwen IDs
- **THEN** each counts as covered through its underlying developer and no Lyceum provider default is
  present

#### Scenario: An unknown future Lyceum model remains reviewable

- **WHEN** the coverage check evaluates `lyceum/example-org/future-unrecognised-model`
- **THEN** it remains actionable rather than inheriting Lyceum's residency or sovereignty

### Requirement: Wave-14 Amazon, Gnani, and Zoom models resolve provenance

The bundled map SHALL resolve `amazon.ergo-` to Amazon/`us`, including the existing `global.` and
`us.` inference-profile passthroughs; `timbre-` to Gnani AI/`in`; and `zoom-scribe-` to Zoom
Communications/`us`. The 12 current Zoom Scribe IDs SHALL be covered: Arabic, German, English,
English Pro, Spanish, French, Italian, Japanese, Korean, multilingual, Portuguese, and Chinese.

#### Scenario: Wave-14 Amazon, Gnani, and Zoom models resolve provenance details

- **WHEN** the detailed conditions for this requirement apply
- **THEN** the following rules apply: Only the qualified `zoom_ai/whisper` reference SHALL resolve
  to OpenAI/`us`; no bare `whisper` pattern SHALL be added. None of these providers SHALL gain a new
  provider-level default.

#### Scenario: Amazon Ergo inference profiles resolve to Amazon

- **WHEN** references `global.amazon.ergo-1.0`, `us.amazon.ergo-1.0`, and `amazon.ergo-1.0` are
  matched
- **THEN** each resolves to Amazon/`us`

#### Scenario: Timbre direct and qualified forms resolve to Gnani

- **WHEN** references `timbre-v2.5`, `timbre-v3.0`, `gnani/timbre-v2.5`, and
  `gnani/timbre-v3.0` are matched or evaluated by the coverage check
- **THEN** each resolves to Gnani AI/`in`

#### Scenario: Zoom Scribe and Whisper retain their respective developers

- **WHEN** the 12 current Scribe IDs are evaluated in bare or `zoom_ai/`-qualified form, and
  `zoom_ai/whisper` is matched directly
- **THEN** every Scribe reference resolves to Zoom Communications/`us`, while qualified Whisper
  resolves to OpenAI/`us`

#### Scenario: Generic Whisper and incomplete family names stay unknown

- **WHEN** references `whisper`, `whispering-pines`, `amazon.ergo`, `timbre`, or `zoom-scribe` are
  matched
- **THEN** none gains provenance through a wave-14 pattern

### Requirement: Jina v3 models resolve through disclosed base lineage

The bundled map SHALL resolve `jina-embeddings-v3` to bloc `us` with organisation
`Meta (Jina AI post-train)` and `jina-clip-v2` to bloc `us` with organisation
`Meta (Jina AI post-train; BAAI EVA02 vision encoder)`. It SHALL resolve `jina-reranker-v3` to bloc
`cn` with organisation `Alibaba (Jina AI post-train)`. The existing longer v3.5 mapping SHALL retain
the same reranker result, and the `jina_ai` provider default SHALL remain `eu` for unbound flows.

#### Scenario: Jina embeddings and CLIP inherit their primary text backbone

- **WHEN** references `jina-embeddings-v3` and `jina-clip-v2` are matched
- **THEN** both resolve to `us`, naming Meta and Jina, and the CLIP result also names the BAAI EVA02
  vision encoder

#### Scenario: Jina Reranker v3 and v3.5 inherit Qwen provenance

- **WHEN** references `jina-reranker-v3` and `jina-reranker-v3.5` are matched
- **THEN** both resolve to Alibaba/`cn` with Jina's post-training named

#### Scenario: Jina's unbound default remains unchanged

- **WHEN** a flow on provider `jina_ai` carries no model reference
- **THEN** its provenance remains `eu` through the existing provider default

### Requirement: Wave-14 service operations and dynamic routing remain unassigned

The system SHALL leave the three Seltz search IDs, `zoom_ai/auto`, and the three Zoom add-on IDs
without model-weight provenance. Each SHALL be acknowledged by an exact residue entry with a dated,
source-backed reason. No generic `search`, `auto`, or `zoom_ai/add-on/` residue prefix SHALL be
added, and future variants SHALL remain actionable.

#### Scenario: Current Seltz and Zoom non-model IDs are acknowledged

- **WHEN** the drift check evaluates `seltz/search`, `seltz/search-base`, `seltz/search-pro`,
  `zoom_ai/auto`, `zoom_ai/add-on/diarization`, `zoom_ai/add-on/language_detection`, and
  `zoom_ai/add-on/text_polishing`
- **THEN** each has no provenance match and is counted only as exact residue

#### Scenario: Future service IDs remain reviewable

- **WHEN** the drift check evaluates `seltz/search-ultra`, `zoom_ai/auto-v2`, or
  `zoom_ai/add-on/translation`
- **THEN** the exact wave-14 entries do not acknowledge them and they remain actionable

### Requirement: Wave-15 Amazon Ergo Orchestrator routes resolve provenance

Perplexity Orchestrator Amazon Ergo references SHALL resolve to Amazon, bloc `us`, in both the
direct `amazon/ergo-` API form and the LiteLLM-qualified
`perplexity_orchestrator/amazon/ergo-` form. Existing Bedrock `amazon.ergo-` assignments SHALL
remain unchanged. No bare `ergo-` pattern or Perplexity provider-level default SHALL be introduced.

#### Scenario: Direct and qualified Orchestrator Ergo references resolve to Amazon

- **GIVEN** Perplexity documents `amazon/ergo-1.0` as an Orchestrator model ID
- **WHEN** `amazon/ergo-1.0` and `perplexity_orchestrator/amazon/ergo-1.0` are matched or evaluated
  by the coverage check
- **THEN** both resolve to Amazon/`us`

#### Scenario: Bedrock Ergo assignments remain stable

- **GIVEN** wave 14 assigned Bedrock Ergo to Amazon/`us`
- **WHEN** `amazon.ergo-1.0`, `global.amazon.ergo-1.0`, or `us.amazon.ergo-1.0` is matched
- **THEN** the existing Amazon/`us` result remains unchanged

#### Scenario: Incomplete and unqualified Ergo names stay unknown

- **GIVEN** no bare Ergo family has been reviewed
- **WHEN** `amazon/ergo` or `ergo-1.0` is matched
- **THEN** neither gains provenance through a wave-15 pattern

### Requirement: Wave-15 SubQ Savant routes resolve provenance

SubQ Savant references SHALL resolve to Subquadratic, bloc `us`, through the anchored
`subq-savant-` family. This SHALL cover direct API IDs, the current OpenCode Go free route, and
later Savant versions. Other SubQ families SHALL remain unassigned, and OpenCode Go SHALL NOT gain
a provider-level provenance default.

#### Scenario: Direct and OpenCode Go Savant references resolve to Subquadratic

- **GIVEN** Subquadratic identifies Savant as its first-party model
- **WHEN** `subq-savant-1.4`, `subq-savant-2.0`, and
  `opencode_go/subq-savant-1.4-free` are matched or evaluated by the coverage check
- **THEN** all three resolve to Subquadratic/`us`

#### Scenario: Other SubQ families and incomplete names stay reviewable

- **GIVEN** this wave reviewed Savant but not the Snap family
- **WHEN** `subq-savant` or `opencode_go/subq-snap-1.3` is matched or evaluated
- **THEN** neither inherits Savant provenance and the Snap route remains actionable
