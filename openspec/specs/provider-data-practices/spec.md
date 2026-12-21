# provider-data-practices Specification

## Purpose
Curated, cited provider retention and training practices for advisory review.
## Requirements
### Requirement: Bundled curated data-practice facts

Hand-curated provider entries SHALL record training default (`yes`, `no`, or `opt-out`),
documented retention, available subprocessor links, enterprise differences, and an ISO-8601
`YYYY-MM-DD` review date.

#### Scenario: A fully curated provider entry
- **WHEN** the data-practice knowledge base is loaded for a provider with all four facts curated
- **THEN** the entry exposes the training default, the retention window, the subprocessor link, and the enterprise-tier note alongside its last-reviewed date

#### Scenario: A partially curated provider entry
- **WHEN** the data-practice knowledge base is loaded for a provider where only some facts are publicly documented
- **THEN** the undocumented facts are recorded as explicitly unknown rather than omitted or guessed

### Requirement: Source citation per fact
Each data-practice fact SHALL carry a source citation consisting of a URL and a locator
note identifying where in the source the statement is made, together with the date the
fact was retrieved from that source.

#### Scenario: A fact renders with its citation
- **WHEN** a data-practice fact is surfaced anywhere by borderlint
- **THEN** it is presented with its source URL, locator note, and retrieval date

### Requirement: Human curation only
The data-practice knowledge base SHALL be populated exclusively by human curation via pull
request; the system SHALL NOT auto-fill any fact from upstream feeds, and the scheduled
coverage check SHALL NOT propose values for missing facts.

#### Scenario: Drift output proposes no facts
- **WHEN** the scheduled check reports a provider missing from the data-practice knowledge base
- **THEN** the gap record carries no training default, retention window, or subprocessor link

### Requirement: Explicit absence handling
borderlint SHALL state that data practices are not curated for a provider detected in a
scan but absent from the data-practice knowledge base, rather than rendering empty values,
and SHALL NOT fail the scan on that absence.

#### Scenario: An uncurated provider in a scan
- **WHEN** a scan detects a provider absent from the data-practice knowledge base
- **THEN** the scan exits normally and surfaces the provider as not curated for data practices

### Requirement: Advisory framing
All rendered data-practice facts SHALL be framed as advisory statements about providers'
documented practices as of their retrieval dates, with a visible disclaimer that they are
not legal advice; facts SHALL never influence verdicts, policy evaluation, or exit codes.

#### Scenario: Facts never change a verdict
- **WHEN** a scan produces findings for a provider whose curated facts are present
- **THEN** the verdicts and exit code are identical to a run without the data-practice knowledge base

### Requirement: Xiaomi MiMo curated facts
The bundled data-practice knowledge base SHALL carry a curated entry for `xiaomi_mimo` stating
the training default (`no`), the retention posture, and the storage-region note, each fact
carrying its source citation; undocumented facts (subprocessors) SHALL be recorded as null.

#### Scenario: Facts render with citations
- **WHEN** the evidence pack or KB website renders data practices for `xiaomi_mimo`
- **THEN** the training default cites the privacy policy statement that submitted content will
  not be used for model training, and the storage note cites the service agreement's EU +
  Singapore storage disclosure

### Requirement: Curated facts for the top CN token-volume providers

`deepseek`, `tencent_hunyuan`, and `zhipu` SHALL retain the cited training, retention, residency,
tier, and subprocessor scopes in these scenarios. DeepSeek SHALL remain policy-level opt-out;
TokenHub SHALL distinguish ZDR regions from general 30-day retention; Zhipu SHALL separate domestic
BigModel from international Z.ai and their subprocessors.

#### Scenario: DeepSeek entry retains the policy-level opt-out posture
- **WHEN** the evidence pack or KB website renders data practices for `deepseek`
- **THEN** the training default reads opt-out with a citation noting no self-serve API opt-out is
  documented, and the retention fact cites PRC processing and storage

#### Scenario: TokenHub states training and ZDR scope
- **WHEN** data practices render for `tencent_hunyuan`
- **THEN** training default is `no`, and retention identifies both the three-region ZDR behavior
  and the otherwise-general 30-day content window

#### Scenario: Zhipu separates domestic and international processing
- **WHEN** data practices render for `zhipu`
- **THEN** domestic BigModel's training exceptions and China retention are not applied to Z.ai,
  whose real-time API content and Singapore Customer Data posture are stated separately

### Requirement: Cited entries without stale unavailability notes
Every curated data-practice entry SHALL cite each non-null fact with a source URL, locator,
and retrieval date, and SHALL NOT retain explanatory notes claiming sources were unreachable
once facts have been curated; facts that remain undocumented SHALL stay null without notes
implying future availability.

#### Scenario: Citations complete, no stale unavailability claims
- **WHEN** any curated entry is loaded
- **THEN** every non-null fact has a complete citation, no note claims sources were unreachable, and remaining nulls carry no misleading explanation

### Requirement: Curated facts for FAANG first-party AI platforms

`meta_llama`, `vertex_ai`, `azure_foundry`, and `github_copilot` SHALL carry cited scoped training,
retention, and tier facts. Meta Standard Services and volume-licensed GitHub commercial services
SHALL retain training `no`; Vertex SHALL retain `no` without universal ZDR; Azure SHALL retain `no`
and the 2026-11-01 Modified Abuse Monitoring cutoff. Undocumented facts SHALL remain null.

#### Scenario: Meta Llama entry discloses its current service-tier split
- **WHEN** data practices render for `meta_llama`
- **THEN** the training default reflects Standard Services, and the tier fact identifies
  Contributor Services, Coding Harness defaults, and the separate Hosted Platform relationship

#### Scenario: Vertex entry cites training restriction and scoped retention paths
- **WHEN** data practices render for `vertex_ai`
- **THEN** the training default cites the no-training restriction, and retention covers the
  grounding, caching, Interactions, partner-model, and feature-specific windows without presenting
  ZDR as universally available

#### Scenario: Azure Foundry states current MAM limits
- **WHEN** data practices render for `azure_foundry`
- **THEN** it states customer data is not used to train foundation models and explains that MAM
  continues for pre-cutoff approvals but will become unavailable for later models on a future
  announced date with at least 30 days' notice

#### Scenario: GitHub Copilot distinguishes commercial and individual plans
- **WHEN** data practices render for `github_copilot`
- **THEN** the primary training default is scoped to commercial customers, individual opt-out
  behavior is visible, and retention cites current product/feature documentation

### Requirement: Complete citations without stale notes
Each of the four new entries SHALL cite every non-null fact with a source URL, locator, and
retrieval date, and SHALL NOT claim sources were unreachable; undocumented facts SHALL remain
null.

#### Scenario: Citations complete across the four entries
- **WHEN** the four entries are loaded
- **THEN** every non-null fact has a complete citation and no entry claims unavailability

### Requirement: Curated facts for high-traffic inference hosts

The ten enumerated inference hosts SHALL carry cited training, retention, subprocessor, and tier
facts. Cohere/Mistral SHALL disclose tier splits; DeepInfra/OpenRouter SHALL disclose downstream
dependence; undocumented facts SHALL remain null; Cerebras/SambaNova license-based training
conclusions SHALL quote their actual clauses.

#### Scenario: Zero-retention-by-default hosts state their exceptions
- **WHEN** data practices render for `fireworks_ai`, `perplexity`, or `deepinfra`
- **THEN** the training default reads `no` and the retention fact records zero retention as
  the default, disclosing the documented exceptions — Fireworks' Response API `store=true`
  30-day retention, and DeepInfra's partner-model caveat for Google/Anthropic models

#### Scenario: Groq cites its contractual no-training clause
- **WHEN** data practices render for `groq`
- **THEN** the training default reads `no` citing the Services Agreement's Inputs/Outputs
  clause, and the retention fact notes the up-to-30-day reliability/abuse logs and the
  self-serve zero-retention setting available to all customers

#### Scenario: Tier-dependent training defaults disclose the split
- **WHEN** data practices render for `cohere` and `mistral`
- **THEN** the Cohere training default reads `opt-out` with the tier fact disclosing that
  trial keys train with no documented opt-out and ZDR requires enterprise approval, and the
  Mistral training default reads `opt-out` (free-tier Studio trains unless opted out) with
  the tier fact disclosing that the paid API is excluded from training by default

#### Scenario: Together records the stored-by-default posture and secondary use
- **WHEN** data practices render for `together_ai`
- **THEN** the training default reads `no` (opt-in only), and the retention fact records
  that prompts/responses are stored until the user deletes them with no fixed window, that
  stored content may be used for product improvements, and that self-serve ZDR exists

#### Scenario: OpenRouter records both layers of the routing relationship
- **WHEN** data practices render for `openrouter`
- **THEN** the training default reads `no` for OpenRouter itself with zero retention as its
  own default, and the entry discloses that downstream model providers may train unless the
  user restricts routing (provider-training opt-out or ZDR-only routing)

#### Scenario: Inference-from-license entries quote the actual clause
- **WHEN** data practices render for `cerebras` and `sambanova`
- **THEN** both training defaults read `no` with locators quoting the purpose-limited
  license clauses they rest on, SambaNova's retention fact is null (undocumented for the
  hosted API), and Cerebras' retention fact discloses that log retention carries no
  documented bounded window

### Requirement: Complete citations for the inference-host entries
Each of the ten new entries SHALL cite every non-null fact with a source URL, locator, and
retrieval date from the provider's own governing documents (terms of service, DPA, privacy
documentation, or official docs). Where a subprocessor list is published only as a
JS-rendered trust-center page, the citation SHALL reference the contract or document that
names the list URL as canonical, and SHALL NOT claim the source was unreachable.

#### Scenario: Citations complete across the ten entries
- **WHEN** the ten entries are loaded
- **THEN** every non-null fact has a complete citation keyed to a provider-authored document,
  no entry claims unavailability, and each entry key exists in the bundled provider
  knowledge base

### Requirement: Wave-12 data-practice entries reflect current scoped facts

The nine stale entries SHALL follow design D4's provider-authored scopes: DashScope, Anthropic,
Azure OpenAI, Gemini, Moonshot, NVIDIA NIM, OpenAI, and Xiaomi corrections enumerated in these
scenarios. DeepSeek SHALL remain covered by the CN requirement and be the wave's only date-only
review.

#### Scenario: Provider-specific policy corrections retain their exact scopes
- **WHEN** the refreshed DashScope, Anthropic, Azure OpenAI, and Gemini entries are loaded
- **THEN** DashScope retains training `no` without its unsupported deletion promise; Anthropic
  cites its DPA-identified subprocessor URL; Azure OpenAI records the Modified Abuse Monitoring
  cutoff; and Gemini retains Paid Service training `no` while correcting unpaid/paid retention
  and subprocessors

#### Scenario: Endpoint, deployment, and regional distinctions remain explicit
- **WHEN** the refreshed Moonshot, NVIDIA NIM, OpenAI, and Xiaomi MiMo entries are loaded
- **THEN** Moonshot retains its enterprise exclusions alongside ZDR; NVIDIA NIM records
  session/fine-tuning retention and the production/self-hosted boundary; OpenAI corrects
  endpoint-specific retention and its subprocessor locator; and Xiaomi retains international
  training `no` while adding Team and regional-service facts

#### Scenario: Null training values change only with direct evidence
- **WHEN** the refreshed AWS Bedrock and NVIDIA NIM entries are loaded
- **THEN** their training defaults are respectively `no` and hosted-trial `yes`, each citing the
  scoped current source rather than an inferred practice

#### Scenario: Enterprise exceptions do not overwrite general defaults
- **WHEN** Moonshot facts are rendered
- **THEN** the entry still reports general `opt-out` alongside enterprise no-training/ZDR terms

#### Scenario: Undocumented facts remain explicit nulls
- **WHEN** a refreshed source does not publish a suitable fact or provider-specific subprocessor
  list
- **THEN** the corresponding field remains null and does not claim that the practice or
  subprocessors do not exist

