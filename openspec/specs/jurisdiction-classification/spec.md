# jurisdiction-classification Specification

## Purpose
Resolution of detected providers and endpoints to data-residency jurisdictions using bundled and
user knowledge bases.
## Requirements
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
- **THEN** it resolves to provider `kyma` with jurisdiction `us`, sovereignty bloc `us`,
  and category `aggregator`, and the entry's note records the provider's own disclosure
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
- **THEN** it resolves to provider `clf_ai_gateway` with jurisdiction `vn`, sovereignty
  bloc `vn`, and category `aggregator`, and the entry's note records that the gateway is
  not affiliated with Cloudflare, that its inference upstream is Cloudflare Workers AI
  (disclosed in its own data policy), and that its terms are governed by the laws of
  Vietnam

#### Scenario: ZeroGPU resolves to us and is not the Hugging Face feature
- **WHEN** a detection matches `api.zerogpu.ai`
- **THEN** it resolves to provider `zerogpu` with jurisdiction `us` and sovereignty bloc
  `us`, and the entry's note records that ZeroGPU, Inc. (Texas governing law) is an edge
  inference cloud unrelated to Hugging Face's ZeroGPU Spaces hardware tier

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
- **THEN** it resolves to provider `hostinger_router` with jurisdiction `eu`,
  sovereignty bloc `eu`, and category `aggregator`, and the entry's note records that
  the contracting entities are Hostinger International Ltd (Cyprus) and Hostinger
  Global S.à r.l (Luxembourg governing law) with the group HQ in Kaunas, and that the
  gateway resells OpenAI/Anthropic/Google/xAI models whose upstream inference locations
  are not disclosed

#### Scenario: Wally resolves to us hosting cn-origin weights
- **WHEN** a detection matches `inference.runanywhere.ai`
- **THEN** it resolves to provider `wally` with jurisdiction `us` and sovereignty bloc
  `us`, and the entry's note records that RunAnywhere, Inc. (Delaware C-corp, Redwood
  City) serves a fixed catalog of open-weight models (DeepSeek, GLM — cn-origin
  weights) on its own hosted infrastructure with zero data retention by default

### Requirement: Jurisdiction codes and special tokens
The system SHALL express jurisdictions as lowercase ccTLD/ISO-3166 country codes, plus the special
tokens `CN-GBA` (the nine Mainland GBA cities), `GBA` (an alias for `hk` plus `CN-GBA`), and `local`
(a loopback / on-host inference endpoint, which is not a cross-border transfer).

#### Scenario: GBA alias expands
- **WHEN** the `GBA` token is evaluated
- **THEN** it is treated as the set containing `hk` and `CN-GBA`

#### Scenario: local is a recognised token
- **WHEN** a flow resolves to `local`
- **THEN** it is a valid jurisdiction value, distinct from a country code and from `unknown`

### Requirement: Region-specific endpoint resolution
Where a provider exposes region-specific endpoints, the system SHALL resolve the jurisdiction from
the specific endpoint that was detected.

#### Scenario: International versus mainland endpoint
- **WHEN** a detection matches `dashscope-intl.aliyuncs.com` and another matches `dashscope.aliyuncs.com`
- **THEN** the first resolves to `sg` and the second to `cn`

#### Scenario: Aliyun mainland and Hong Kong regional hosts
- **WHEN** a detection matches a PAI-EAS host carrying an Aliyun region token (for example `svc.cn-hangzhou.pai-eas.aliyuncs.com` or `svc.cn-hongkong.pai-eas.aliyuncs.com`)
- **THEN** the first resolves to `cn` and the second to `hk`

#### Scenario: Aliyun international regional host
- **WHEN** a detection matches a PAI-EAS host in an Aliyun international region (for example `svc.ap-southeast-1.pai-eas.aliyuncs.com`)
- **THEN** it resolves to that region's jurisdiction (`sg`)

#### Scenario: Unmapped Aliyun region token degrades to unknown
- **WHEN** a detection matches a PAI-EAS host whose region token is not in the Aliyun map
- **THEN** the jurisdiction resolves to `unknown`, never to a guessed jurisdiction

#### Scenario: Same token text, different cloud, different jurisdiction
- **WHEN** a detection matches the Huawei MaaS host `api-ap-southeast-1.modelarts-maas.com`
- **THEN** it resolves to `hk` (Huawei's ap-southeast-1 is CN-Hong Kong), even though the identical token resolves `sg` on an AWS or Aliyun host — schemes are dispatched per provider

#### Scenario: Huawei mainland MaaS host carries no region token
- **WHEN** a detection matches `api.modelarts-maas.com`
- **THEN** it resolves to the provider default `cn`

#### Scenario: Unmapped Huawei region token degrades to unknown
- **WHEN** a detection matches a Huawei MaaS host whose region token is not in the Huawei map (for example a newly launched region)
- **THEN** the jurisdiction resolves to `unknown`, never to the provider default `cn` and never to a guessed jurisdiction

### Requirement: Undetermined jurisdiction is unknown
The system SHALL mark a flow's jurisdiction as unknown when it cannot be determined from the
provider or endpoint alone, for example for region-in-endpoint providers such as Azure OpenAI or
Bedrock.

#### Scenario: Region-in-endpoint provider
- **WHEN** a detection identifies a provider whose region is not determinable from the evidence
- **THEN** the resolved jurisdiction is unknown

### Requirement: User-supplied knowledge base
The system SHALL merge a user-supplied knowledge base with the bundled one: user entries add to the
bundled providers and, on a host, SDK, or package conflict, take precedence. A user-supplied host
SHALL be resolved in preference to any bundled host. The user-supplied knowledge base does not
replace the bundled one.

#### Scenario: Custom provider added alongside bundled
- **WHEN** the user supplies a knowledge base defining an additional provider
- **THEN** detections for that provider resolve using the supplied definition, and bundled providers still resolve

#### Scenario: User entry overrides a bundled host
- **WHEN** a user entry defines a host that also exists in the bundled knowledge base
- **THEN** the user entry's jurisdiction takes precedence over the bundled host

#### Scenario: User overrides a bundled provider
- **WHEN** a user entry defines a provider whose id, SDK, or package name also exists in the bundled knowledge base
- **THEN** the user definition takes precedence for that provider

### Requirement: Resolve region-coded endpoint host
The system SHALL resolve a region-coded endpoint host to a jurisdiction when the region is present
in the matched text, before falling back to unknown.

#### Scenario: Bedrock host carries a Hong Kong region
- **WHEN** a detected endpoint contains `bedrock-runtime.ap-east-1.amazonaws.com`
- **THEN** the resolved jurisdiction is `hk`

#### Scenario: Bedrock host carries a Mainland China region
- **WHEN** a detected endpoint contains `bedrock-runtime.cn-north-1.amazonaws.com.cn`
- **THEN** the resolved jurisdiction is `cn`

#### Scenario: Region is not present in the host
- **WHEN** a detected endpoint is a standard `<resource>.openai.azure.com` host with no region token
- **THEN** the resolved jurisdiction is unknown

### Requirement: Knowledge base covers TypeScript and JavaScript packages
The knowledge base SHALL map providers to their TypeScript/JavaScript package names in addition to
their Python SDK names.

#### Scenario: A JavaScript package resolves to a provider
- **WHEN** the package `@anthropic-ai/sdk` is detected
- **THEN** it resolves to the Anthropic provider with jurisdiction `us`

#### Scenario: A non-US JavaScript package resolves
- **WHEN** the package `@mistralai/mistralai` is detected
- **THEN** it resolves to the Mistral provider with jurisdiction `eu`

### Requirement: Aggregator libraries resolve to unknown jurisdiction
A multi-provider aggregator or router library SHALL resolve to an unknown jurisdiction, because the
destination provider is selected at runtime.

#### Scenario: Aggregator jurisdiction is unknown
- **WHEN** a flow is detected for a known aggregator library (for example litellm)
- **THEN** its jurisdiction is unknown

### Requirement: Unrecognised configured host resolves to unknown
The system SHALL resolve an endpoint detected via a configuration key or client override to an
unknown jurisdiction when its host is not in the knowledge base and is not a loopback host, so that
the policy governs it.

#### Scenario: Custom OpenAI-compatible host
- **WHEN** a configured endpoint host (for example `llm.acme.cn`) is not in the knowledge base
- **THEN** its jurisdiction is unknown

### Requirement: Loopback endpoints are local
A loopback or localhost endpoint SHALL resolve to the `local` jurisdiction.

#### Scenario: Local inference server
- **WHEN** a configured endpoint points at `http://localhost:8080` or `http://127.0.0.1`
- **THEN** its jurisdiction is `local` (a loopback host takes precedence over the unknown-host rule)

### Requirement: Endpoint-to-jurisdiction registry
The system SHALL accept a simple endpoints map (host to jurisdiction code) in a user-supplied file
and resolve those hosts to the given jurisdiction, merged additively with the bundled knowledge base.
Each mapped jurisdiction MUST be a recognised token — a ccTLD/ISO country code, or one of `CN-GBA`,
`GBA`, `local`, `unknown`; an unrecognised token SHALL be rejected with an error.

#### Scenario: Internal regional endpoints resolve
- **WHEN** a user file maps `llm-cn.acme.com` to `cn`, `llm-sg.acme.com` to `sg`, and `llm-hk.acme.com` to `hk`
- **THEN** a flow to each host resolves to its mapped jurisdiction (`cn`, `sg`, and `hk` respectively)

#### Scenario: Invalid jurisdiction token is rejected
- **WHEN** a user file maps a host to an unrecognised token (for example `overseas`)
- **THEN** the system rejects it with an error

### Requirement: Resolve GCP (Vertex AI) region-coded endpoint host

borderlint SHALL resolve a Google Vertex AI endpoint host that carries a GCP region
(`<region>-aiplatform.googleapis.com`, or the `aiplatform.<us|eu>.rep.googleapis.com` multi-region
form) to the corresponding jurisdiction. When the host carries no region (the global
`aiplatform.googleapis.com` endpoint), the jurisdiction SHALL be `unknown`.

#### Scenario: Regional Vertex host resolves
- **WHEN** an endpoint reference contains `asia-east2-aiplatform.googleapis.com`
- **THEN** the flow resolves to jurisdiction `hk`

#### Scenario: A European Vertex region resolves
- **WHEN** an endpoint reference contains `europe-west4-aiplatform.googleapis.com`
- **THEN** the flow resolves to jurisdiction `nl`

#### Scenario: The global Vertex endpoint is unknown
- **WHEN** an endpoint reference contains the regionless `aiplatform.googleapis.com`
- **THEN** the flow resolves to jurisdiction `unknown`

### Requirement: United Kingdom token alias
The system SHALL treat the jurisdiction token `uk` as an alias for `gb` (ISO-3166 `GB`) wherever a
jurisdiction token is compared — in a classification allow-list and in a declared `home_location` — so
that a policy written with `uk` behaves identically to one written with `gb`.

#### Scenario: uk in an allow-list permits a gb flow
- **WHEN** a classification allow-list contains `uk` and a flow resolves to `gb`
- **THEN** the flow passes the residency check

#### Scenario: uk as a home location is treated as gb
- **WHEN** a policy declares `home_location` `uk`
- **THEN** it is treated identically to `home_location` `gb`

### Requirement: Each resolved flow carries a sovereignty bloc
In addition to a jurisdiction (residency), each resolved flow SHALL carry a sovereignty bloc
resolved from the provider knowledge base. The sovereignty bloc SHALL be one of the values defined
by the sovereignty vocabulary. A provider KB entry MAY declare an optional `sovereignty` field; a
host-level `sovereignty` override on a KB entry SHALL take precedence over the provider-level value.

#### Scenario: A provider KB entry declares its sovereignty
- **WHEN** a provider KB entry declares `sovereignty: us`
- **THEN** a flow to that provider resolves to sovereignty `us` regardless of the endpoint region

#### Scenario: A host-level sovereignty override takes precedence
- **WHEN** a provider KB entry declares a host with a `sovereignty` override distinct from the provider-level value
- **THEN** a flow to that host resolves to the host-level sovereignty

### Requirement: Region-in-endpoint providers inherit provider sovereignty
For a region-in-endpoint provider (AWS Bedrock, Azure OpenAI, Vertex AI), the resolved sovereignty SHALL be the provider's sovereignty, independent of the region resolved for residency. The endpoint region determines residency only; it SHALL NOT determine sovereignty. This requirement MUST hold for every region-in-endpoint provider in the knowledge base.

#### Scenario: Bedrock sovereignty is the provider's, not the region's
- **WHEN** a flow is detected to AWS Bedrock in `ap-east-1` (residency `hk`)
- **THEN** the flow's sovereignty is `us` (AWS's home sovereign), not `hk`

### Requirement: Observability destination jurisdiction resolution

Hosts SHALL map: `cloud.langfuse.com` →`ie`; `us.cloud.langfuse.com`/`hipaa.cloud.langfuse.com`
→`us`; `jp.cloud.langfuse.com` →`jp`; `api.smith.langchain.com`/`aws.api.smith.langchain.com`
/`azure.api.smith.langchain.com`/`us-central1.p.api.smith.langchain.com`→`us`;
`eu.api.smith.langchain.com`/`europe-west4.p.api.smith.langchain.com` →`nl`;
`apac.api.smith.langchain.com`/`australia-southeast1.p.api.smith.langchain.com` →`au`. SDK/uncurated
SHALL be `unknown`; primary trace data only.

#### Scenario: Residency does not locate auxiliary service data
- **WHEN** a hosted observability destination resolves to a curated jurisdiction
- **THEN** that value describes only primary trace/application-data residency and asserts no
  location for backups, authentication, billing, support, or subprocessed copies

#### Scenario: Langfuse EU cloud resolves to Ireland
- **WHEN** a flow references `cloud.langfuse.com`
- **THEN** its residency is `ie`, not the broader sovereignty token `eu`

#### Scenario: Langfuse US and Japan regions resolve independently
- **WHEN** flows reference `us.cloud.langfuse.com`, `hipaa.cloud.langfuse.com`, and `jp.cloud.langfuse.com`
- **THEN** their residencies are respectively `us`, `us`, and `jp`

#### Scenario: LangSmith EU and APAC resolve to exact countries
- **WHEN** flows reference `eu.api.smith.langchain.com` and `apac.api.smith.langchain.com`
- **THEN** their residencies are respectively `nl` and `au`

#### Scenario: LangSmith US infrastructure variants resolve to US
- **WHEN** flows reference the default, AWS, or Azure LangSmith SaaS host
- **THEN** each resolves to residency `us`

#### Scenario: Private Service Connect hosts retain their regional mapping
- **WHEN** flows reference the three documented LangSmith Private Service Connect hosts
- **THEN** they resolve respectively to `us`, `nl`, and `au` rather than falling back to a shorter host mapping

#### Scenario: SDK or custom deployment has no inferred country
- **WHEN** only an observability SDK import or unmapped custom destination is present
- **THEN** residency is `unknown`

### Requirement: Microsoft Web IQ service classification

The bundled provider KB SHALL identify Microsoft Web IQ through its documented SDK coordinates
and `api.microsoft.ai` host as category `service`. It SHALL resolve residency to `unknown` because
Microsoft documents no regional residency commitment, and sovereignty to `us`. It SHALL NOT carry
a model-provenance default or be aliased to the distinct Grounding with Bing product.

#### Scenario: Web IQ endpoint resolves without invented residency
- **WHEN** a detection matches `api.microsoft.ai/v3/search/web`
- **THEN** it resolves to provider `webiq`, category `service`, jurisdiction `unknown`, and
  sovereignty `us`

#### Scenario: Web IQ SDKs resolve
- **WHEN** imports or package references use `webiq`, `@microsoft/webiq`, `com.microsoft.webiq`,
  or `Microsoft.WebIQ`
- **THEN** they resolve to the same `webiq` provider entry

### Requirement: Wave-12 providers resolve documented destinations

Gnani and Gradium SHALL be `speech`; ResetData and Vispark `inference`. Gnani uses `api.vachana.ai`,
unknown/`in`; Gradium has global unknown/`eu` and regional EU/US mappings; ResetData uses
`api.resetdata.ai`, `au`/`au`; Vispark uses `api.lab.vispark.in` and `api.vispark.in`, `in`/`in`.
Only documented SDKs apply; domicile SHALL NOT imply residency.

#### Scenario: Gnani public API does not inherit Indian residency
- **WHEN** a flow references `api.vachana.ai`
- **THEN** it resolves to Gnani with jurisdiction `unknown` and sovereignty `in`

#### Scenario: Gradium regional and global hosts remain distinct
- **WHEN** flows reference `api.gradium.ai`, `eu.api.gradium.ai`, and `us.api.gradium.ai`
- **THEN** their jurisdictions resolve respectively to `unknown`, `eu`, and `us`, all with
  sovereignty `eu`

#### Scenario: ResetData and Vispark resolve documented hosting
- **WHEN** flows reference `api.resetdata.ai` and `api.lab.vispark.in`
- **THEN** they resolve respectively to `au`/`au` and `in`/`in` residency/sovereignty

### Requirement: Wave-12 adjacent endpoint facts remain platform-specific

The Xiaomi MiMo KB SHALL recognize `token-plan-sgp.xiaomimimo.com` as `sg` and
`token-plan-ams.xiaomimimo.com` as `eu` while retaining the CN host as `cn`. The Zhipu KB SHALL
resolve `api.z.ai` to Singapore residency and distinguish Z.ai's Singapore-law/SIAC terms from the
domestic BigModel terms; this legal-forum correction SHALL NOT by itself change Zhipu's provider
sovereignty.

#### Scenario: Token Plan hosts resolve their documented regions
- **WHEN** flows reference the CN, SGP, and AMS Token Plan hosts
- **THEN** their jurisdictions resolve respectively to `cn`, `sg`, and `eu`

#### Scenario: International Z.ai processing is not described as China-resident
- **WHEN** a flow references `api.z.ai`
- **THEN** its jurisdiction resolves to `sg` and its provider note does not claim that Z.ai's cloud
  API is governed by Chinese law



### Requirement: Wave-14 providers resolve documented destinations

Lyceum SHALL use `api.lyceum.technology` as `inference`/`eu`; Seltz SHALL use `api.seltz.ai` and
Python/npm `seltz` as `service` with unknown residency and US sovereignty; Zoom AI SHALL use
`api.zoom.us` as `speech` with unknown residency and US sovereignty. Domicile SHALL NOT imply
residency, and Zoom's broader platform packages SHALL NOT become provider-specific Zoom SDKs.

#### Scenario: Lyceum resolves to documented European hosting

- **WHEN** a flow references `api.lyceum.technology/openai/v1`
- **THEN** it resolves to provider `lyceum`, category `inference`, residency `eu`, and sovereignty
  `eu`

#### Scenario: Seltz endpoint and SDKs resolve without invented residency

- **WHEN** flows reference `api.seltz.ai/v1/search`, Python package `seltz`, or npm package `seltz`
- **THEN** they resolve to provider `seltz`, category `service`, jurisdiction `unknown`, and
  sovereignty `us`

#### Scenario: Zoom AI Services host resolves without importing AI Companion residency

- **WHEN** a flow references `api.zoom.us/v2/aiservices/scribe/transcribe`
- **THEN** it resolves to provider `zoom_ai`, category `speech`, jurisdiction `unknown`, and
  sovereignty `us`


### Requirement: Anthropic-managed Claude on Google Cloud resolves as a distinct provider

The bundled KB SHALL classify `claude.googleapis.com` as `anthropic_google_cloud`, with residency
`unknown` and sovereignty `us`. It SHALL remain distinct from Vertex AI and SHALL NOT duplicate
Anthropic's shared SDK coordinates.

#### Scenario: Anthropic-managed global host does not claim US inference

- **WHEN** a flow references `https://claude.googleapis.com/v1/projects/example/locations/global/workspaces/example/invoke/v1/messages`
- **THEN** it resolves to `anthropic_google_cloud`, residency `unknown`, and sovereignty `us`

#### Scenario: Anthropic-managed Claude remains distinct from Vertex AI

- **WHEN** the `anthropic_google_cloud` and `vertex_ai` entries are compared
- **THEN** only the former contains `claude.googleapis.com`, only the latter contains
  `aiplatform.googleapis.com`, and the shared `anthropic` SDK remains mapped only to `anthropic`

### Requirement: Bivia resolves through its documented host and SDKs

The bundled KB SHALL classify Bivia as `bivia` with `api.articul8.ai`, Python key `bivia`, npm key
`@articul8/bivia`, residency `unknown`, and sovereignty `us`. No JVM/.NET key SHALL be invented.

#### Scenario: Bivia host resolves without inferred hosting residency

- **WHEN** a flow references `https://api.articul8.ai/bivia/decide`
- **THEN** it resolves to `bivia`, residency `unknown`, and sovereignty `us`

#### Scenario: Documented Bivia packages resolve

- **WHEN** Python `bivia` or npm `@articul8/bivia` is detected
- **THEN** either resolves to provider `bivia`, while the drift SDK check accepts the documented
  absence of official JVM/.NET SDKs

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
