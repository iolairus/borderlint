# Spec Delta: jurisdiction-classification

## ADDED Requirements

### Requirement: Wave-17 CoreWeave and Cysuo resolve documented API destinations

CoreWeave Serverless Inference SHALL use `api.inference.wandb.ai` with `unknown` residency and `us`
sovereignty. Cysuo SHALL use `api.cysuo.com` as an aggregator with `unknown` residency and `cn`
sovereignty. Neither SHALL gain a first-party provenance default.

#### Scenario: CoreWeave host does not infer a fixed processing country

- **WHEN** a flow references `https://api.inference.wandb.ai/v1/chat/completions`
- **THEN** it resolves to `coreweave`, residency `unknown`, and sovereignty `us`

#### Scenario: Cysuo resolves as a Baidu-operated multi-supplier platform

- **WHEN** a flow references `https://api.cysuo.com/v1/chat/completions`
- **THEN** it resolves to `cysuo`, category `aggregator`, residency `unknown`, and sovereignty `cn`

### Requirement: Wave-17 Eevo and Oathbreaker resolve documented API destinations

Eevo SHALL use path-scoped `eevo.io/api/` and `eu.eevo.io/api/` endpoints, with global residency
`unknown`, EU-host residency `eu`, and sovereignty `eu`. Oathbreaker SHALL use `oathbreaker.ai/v1`
with residency `unknown` and sovereignty `us`.

#### Scenario: Eevo global and EU-only API surfaces remain distinct

- **WHEN** flows reference `https://eevo.io/api/v1/systemone` and
  `https://eu.eevo.io/api/v1/pii/mask`
- **THEN** they resolve to `eevo` with residency `unknown` and `eu` respectively, both with
  sovereignty `eu`

#### Scenario: Oathbreaker host does not inherit base-model residency

- **WHEN** a flow references `https://oathbreaker.ai/v1/chat/completions`
- **THEN** it resolves to `oathbreaker`, residency `unknown`, and sovereignty `us`

### Requirement: Wave-17 OpenCode Console and Go use distinct endpoint paths

OpenCode Console SHALL resolve through `opencode.ai/inference/` and Go through the longer
`opencode.ai/inference/go` path. Both SHALL be aggregators with `unknown` residency and `us`
sovereignty. The shared marketing host alone SHALL NOT identify either API product.

#### Scenario: Console and Go paths resolve to their respective providers

- **WHEN** flows reference `https://opencode.ai/inference/openai/v1/responses` and
  `https://opencode.ai/inference/go/openai/v1/chat/completions`
- **THEN** they resolve respectively to `opencode` and `opencode_go`, each with residency
  `unknown`, sovereignty `us`, and category `aggregator`

#### Scenario: Shared non-API pages do not create an inference flow

- **WHEN** text references only `https://opencode.ai/docs/console/models/`
- **THEN** neither OpenCode provider is selected through a bundled endpoint mapping

### Requirement: Wave-17 route aliases and SDK boundaries remain conservative

The upstream `ollama_chat` name SHALL alias to existing provider `ollama`. Cysuo's documented npm
package `pi-provider-cysuo` SHALL resolve to `cysuo`; undocumented Python, JVM, and .NET packages
SHALL NOT be invented, and the drift-only JVM/.NET exemption SHALL be explicit.

#### Scenario: Ollama chat adapter does not create a duplicate provider

- **WHEN** the drift check evaluates upstream provider `ollama_chat`
- **THEN** it uses the existing `ollama` entry and its local/self-hosted classification

#### Scenario: Documented Cysuo package resolves without inferred SDKs

- **WHEN** npm `pi-provider-cysuo` is detected or the drift SDK check evaluates `cysuo`
- **THEN** the package resolves to `cysuo`, and the check accepts the documented absence of
  provider-specific JVM/.NET SDKs

## MODIFIED Requirements

### Requirement: Bundled east-west provider knowledge base

The bundled KB SHALL map the enumerated Western, Chinese, and other providers to documented SDKs,
hosts, jurisdictions, and sovereignty. Undocumented hosts SHALL remain absent rather than guessed;
self-hosted-only runtimes SHALL be `local`; shared multi-service hosts SHALL carry an explicit
caveat.

#### Scenario: Western and Chinese providers both resolve
- **WHEN** a detection identifies `openai` and another identifies `deepseek`
- **THEN** the first resolves to jurisdiction `us` and the second to jurisdiction `cn`

#### Scenario: Xiaomi MiMo global platform resolves
- **WHEN** a detection matches `api.xiaomimimo.com`
- **THEN** it resolves to provider `xiaomi_mimo` with jurisdiction `unknown` (region-dependent:
  the international platform stores data in EU and Singapore data centres)

#### Scenario: Xiaomi MiMo Token Plan host resolves to cn
- **WHEN** a detection matches `token-plan-cn.xiaomimimo.com`
- **THEN** it resolves to provider `xiaomi_mimo` with jurisdiction `cn`

#### Scenario: SCX.ai endpoint resolves to au
- **WHEN** a detection matches `api.scx.ai`
- **THEN** it resolves to provider `scx_ai` with jurisdiction `au` and sovereignty bloc `au`

#### Scenario: Aggregator with undisclosed operator resolves to unknown
- **WHEN** a detection matches `aihubmix.com` or `api.inferera.com`
- **THEN** it resolves to provider `aihubmix` with jurisdiction `unknown` (the operating
  entity is undisclosed; third-party claims are not knowledge-base facts)

#### Scenario: AWS Transcribe regional host resolves
- **WHEN** a detection matches `transcribe.eu-west-1.amazonaws.com`
- **THEN** it resolves to provider `aws_transcribe` with the region-resolved jurisdiction
  and sovereignty bloc `us`

#### Scenario: Provider without documented endpoint carries no host
- **WHEN** the bundled knowledge base entry for `typesafe` is loaded
- **THEN** it carries jurisdiction `us` and sovereignty `us` with an empty endpoint list
  and a note recording that the upstream hostname is undocumented

#### Scenario: Open-weight host platforms resolve to us
- **WHEN** detections match `api.prisminference.com` and `api.sailresearch.com`
- **THEN** they resolve to providers `prism` and `sail` respectively, each with
  jurisdiction `us` and sovereignty bloc `us`

#### Scenario: Self-hosted decision runtimes resolve to local
- **WHEN** the bundled knowledge base entries for `bespoke`, `laya`, and `strands_decider`
  are loaded
- **THEN** each carries jurisdiction `local` and sovereignty `local` with an empty endpoint
  list and a note naming the vendor and the self-hosted, deployer-supplied-address mechanics

#### Scenario: Microsoft 365 Copilot resolves via the shared Graph host
- **WHEN** a detection matches `graph.microsoft.com`
- **THEN** it resolves to provider `microsoft_365_copilot` with jurisdiction `us` and
  sovereignty bloc `us`, and the entry's note records that the host is the shared Microsoft
  Graph surface, that the Copilot Chat API is a Graph beta (preview) endpoint, and that
  Microsoft chooses the served model

#### Scenario: ScaleDown resolves via its documented API host
- **WHEN** a detection matches `api.scaledown.xyz`
- **THEN** it resolves to provider `scaledown` with jurisdiction `us` and sovereignty bloc
  `us`, and the entry's note records that the API host is `.xyz` (distinct from the vendor's
  `.ai` marketing and docs hosts) and that ScaleDown, Inc. commits to US-only processing in
  its DPA

#### Scenario: Wave-7 hosted inference providers resolve to us
- **WHEN** detections match `inference.coralbricks.ai`, `api.inferenceapis.com`, and
  `api.openinfer.ai`
- **THEN** they resolve to providers `coralbricks`, `inferenceapis`, and `openinfer`
  respectively, each with jurisdiction `us` and sovereignty bloc `us`, and `inferenceapis`
  carries category `aggregator` (a gateway reselling Together AI and DeepInfra capacity)

#### Scenario: Nace resolves on both documented hostnames
- **WHEN** detections match `console.nace.ai` and `drex.nace.ai`
- **THEN** both resolve to provider `nace` with jurisdiction `us` and sovereignty bloc
  `us`, and the entry's note records that the two hostnames serve the same decision-model
  API (litellm's default and the vendor-documented alias)

#### Scenario: OpenCode Go resolves via the shared opencode.ai host
- **WHEN** a detection matches `opencode.ai/inference/go`
- **THEN** it resolves to provider `opencode_go` with jurisdiction `unknown`, sovereignty bloc
  `us`, and category `aggregator`, and the entry's note records that Console and Go share the
  opencode.ai host but use distinct API paths, that model hosting may be in the EU or US, and
  that per-model retention and training terms vary by upstream vendor

#### Scenario: BigModel.cn aliases to the existing Zhipu entry
- **WHEN** a detection matches `open.bigmodel.cn`, and separately the upstream route name
  `bigmodel` is evaluated by the drift check
- **THEN** the detection resolves to provider `zhipu` with jurisdiction `cn` and sovereignty
  bloc `cn` (the host has been on the `zhipu` entry since before this wave — the same
  company's domestic-China platform), the route name is recorded as an alias of `zhipu` in
  `scripts/kb_drift_aliases.json`, and the `zhipu` entry's note records the operator entity
  (Beijing Zhipu Huazhang), the domestic/international split, and that the catalog's Vidu
  section (ShengShu, also cn-bloc) makes it not strictly first-party while the pre-existing
  tier-2 cn default stays honest for every currently served id

#### Scenario: StreamLake resolves to cn on both documented hosts
- **WHEN** detections match `vanchin.streamlake.ai` and `wanqing.streamlakeapi.com`
- **THEN** they resolve to provider `streamlake` with jurisdiction `cn` and sovereignty bloc
  `cn`, and the entry's note records that the international service is operated by
  STREAMLAKE PTE. LTD. (Singapore governing law, SIAC arbitration) while the parent,
  technology, and proprietary models are Kuaishou/Beijing, and that the platform is a
  multi-vendor MaaS

#### Scenario: Kyma API aggregator resolves to us
- **WHEN** a detection matches `kymaapi.com`
- **THEN** it resolves to provider `kyma` with jurisdiction `us`, sovereignty bloc
  `us`, and category `aggregator`, and the entry's note records the provider's own disclosure
  that DeepSeek-direct routes are processed on DeepSeek-operated infrastructure in the PRC
  (a per-model routing fact, not the provider's jurisdiction)

#### Scenario: ai& resolves to jp with Japan data residency
- **WHEN** a detection matches `api.aiand.com`
- **THEN** it resolves to provider `aiand` with jurisdiction `jp` and sovereignty bloc
  `jp`, and the entry's note records that ai& Inc. (Yokohama) hosts third-party open
  weights on its own Japan-based infrastructure and contractually commits to processing
  Customer Content in Japan without transfer outside Japan (Inference API ToS §C.2)

#### Scenario: CLF AI Gateway resolves to vn
- **WHEN** a detection matches `api.clfaigateway.dev`
- **THEN** it resolves to provider `clf_ai_gateway` with jurisdiction `vn`, sovereignty bloc
  `vn`, and category `aggregator`, and the entry's note records that the gateway is
  not affiliated with Cloudflare, that its inference upstream is Cloudflare Workers AI
  (disclosed in its own data policy), and that its terms are governed by the laws of
  Vietnam

#### Scenario: ZeroGPU resolves to us and is not the Hugging Face feature
- **WHEN** a detection matches `api.zerogpu.ai`
- **THEN** it resolves to provider `zerogpu` with jurisdiction `us`
  and sovereignty bloc `us`, and the entry's note records that ZeroGPU, Inc. (Texas governing law) is an
  edge inference cloud unrelated to Hugging Face's ZeroGPU Spaces hardware tier

#### Scenario: Refuseless resolves to unknown with an undisclosed operator
- **WHEN** a detection matches `api.refuseless.com`
- **THEN** it resolves to provider `refuseless` with jurisdiction `unknown` and
  sovereignty `unknown` (the ToS and privacy policy name no legal entity, jurisdiction,
  or governing law — the `aihubmix` precedent), and the entry's note records that the
  served four-model lineup derives from cn-base weights and that the API-key-prefix hint
  tying it to the abliteration.org operator is unproven and not a knowledge-base fact

#### Scenario: eu/jev resolves to eu as a first-party decision API
- **WHEN** a detection matches `eu-jev.com`
- **THEN** it resolves to provider `eu_jev` with jurisdiction `eu` and sovereignty bloc
  `eu`, and the entry's note records that Bevelites GmbH (Munich, German governing law)
  serves only its own decision model with application, database, and model execution
  hosted in Germany

#### Scenario: EmpirioLabs resolves to us as an author-disclosed aggregator
- **WHEN** a detection matches `api.empiriolabs.ai`
- **THEN** it resolves to provider `empiriolabs` with jurisdiction `us`, sovereignty
  bloc `us`, and category `aggregator`, and the entry's note records that EmpirioLabs.ai
  LLC (New Mexico LLC, Seattle) connects users to third-party models from multiple
  sources with the upstream author disclosed on each catalog page, and that only
  `aplomb-1` is first-party

#### Scenario: Hostinger AI Router resolves to eu
- **WHEN** a detection matches `router.hostinger.com`
- **THEN** it resolves to provider `hostinger_router` with jurisdiction `eu`, sovereignty
  bloc `eu`, and category `aggregator`, and the entry's note records that the contracting
  entities are Hostinger International Ltd (Cyprus) and Hostinger Global S.à r.l
  (Luxembourg governing law) with the group HQ in Kaunas, and that the gateway resells
  OpenAI/Anthropic/Google/xAI models whose upstream inference locations are not disclosed

#### Scenario: Wally resolves to us hosting cn-origin weights
- **WHEN** a detection matches `inference.runanywhere.ai`
- **THEN** it resolves to provider `wally` with jurisdiction `us`
  and sovereignty bloc `us`, and the entry's note records that RunAnywhere, Inc. (Delaware C-corp, Redwood
  City) serves a fixed catalog of open-weight models (DeepSeek, GLM — cn-origin weights)
  on its own hosted infrastructure with zero data retention by default
