# Spec Delta: model-provenance

## ADDED Requirements

### Requirement: Wave-17 Eevo decision models resolve provenance

The bare `eevo-` and qualified `eevo/eevo-` families SHALL resolve to Upright/`eu`, covering all
five current IDs and later versions. Unbound flows on first-party provider `eevo` SHALL resolve to
`eu`; incomplete and similar names SHALL remain unassigned.

#### Scenario: Eevo catalog, moving alias, and later versions resolve

- **WHEN** `eevo/eevo-1`, `eevo/eevo-1.1`, `eevo/eevo-1.2`, `eevo/eevo-1.3`,
  `eevo/eevo-1.4`, bare `eevo-1`, or `eevo-1.5` is matched or evaluated by the coverage check
- **THEN** each resolves to Upright/`eu`

#### Scenario: Eevo's first-party default and name boundary apply

- **WHEN** an unbound `eevo` flow is resolved, or `eevo` and `eevolution-1` are matched
- **THEN** the flow has provenance `eu`, while neither incomplete nor similar name gains a
  wave-17 mapping

### Requirement: Wave-17 EmpirioLabs Unlimited models resolve to Baidu

Qualified `empiriolabs/unlimited-` and `baidu/unlimited-` forms, plus the two exact bare API model
IDs, SHALL resolve to Baidu/`cn`. No broad bare `unlimited-` pattern or EmpirioLabs provider default
SHALL be introduced.

#### Scenario: Unlimited OCR and SVG forms resolve to their disclosed author

- **WHEN** `empiriolabs/unlimited-ocr-2`, `empiriolabs/unlimited-svg`, their bare API forms,
  or their `baidu/unlimited-` alternates are matched or evaluated by the coverage check
- **THEN** each resolves to Baidu/`cn`

#### Scenario: Unreviewed Unlimited names and unbound flows stay unknown

- **WHEN** `unlimited-text-1` or an unbound `empiriolabs` flow is evaluated
- **THEN** neither gains Baidu provenance through a wave-17 pattern or provider default

### Requirement: Wave-17 Oathbreaker derivatives retain base-model provenance

Qualified and distinctive bare Oathbreaker DeepSeek, GLM, Kimi, and Qwen families SHALL resolve to
`cn`, naming the base developer and Oathbreaker's abliteration. No Oathbreaker provider default or
generic abliteration mapping SHALL be added.

#### Scenario: All eight current Oathbreaker routes resolve by base family

- **WHEN** `oathbreaker/oathbreaker-deepseek-v4.1-flash`,
  `oathbreaker/oathbreaker-deepseek-v4.1-flash-1214`,
  `oathbreaker/oathbreaker-deepseek-v4.1-flash-fast`, `oathbreaker/oathbreaker-glm-5.3`,
  `oathbreaker/oathbreaker-glm-5.3-flash`, `oathbreaker/oathbreaker-glm-5.4`,
  `oathbreaker/oathbreaker-kimi-k3.1-pro`, or `oathbreaker/oathbreaker-qwen4-35b-a3b`
  is matched or evaluated by the coverage check
- **THEN** DeepSeek routes resolve to DeepSeek/`cn`, GLM routes to Zhipu AI/`cn`, Kimi to
  Moonshot AI/`cn`, and Qwen to Alibaba/`cn`, each naming Oathbreaker's abliteration

#### Scenario: Direct API forms resolve without broad stems

- **WHEN** bare `oathbreaker-deepseek-v4.1-flash`, `oathbreaker-glm-5.4`,
  `oathbreaker-kimi-k3.1-pro`, or `oathbreaker-qwen4-35b-a3b` is matched
- **THEN** each inherits its corresponding base developer and `cn` bloc, while bare
  `oathbreaker-glm` and `oathbreaker/other-model` remain unassigned

### Requirement: Wave-17 OpenCode attributable models resolve provenance

Qualified OpenCode forms and distinctive bare API forms SHALL resolve Amazon Ergo to Amazon/`us`,
BGE-M3 to BAAI/`cn`, Flint 1.1 to Recursive/`us`, and Sonic 3.x to Cartesia/`us`. The Recursive and
BAAI owner forms SHALL resolve too. Documented minor versions and suffixed derivatives SHALL retain
their family assignments; other major versions and generic stems SHALL remain unassigned.

#### Scenario: Current OpenCode routes and direct API forms resolve

- **WHEN** `opencode/amazon-ergo-1.0`, `opencode/bge-m3`,
  `opencode/flint-v1.1-free`, or `opencode/sonic-3` is matched or evaluated by the coverage
  check, or bare `amazon-ergo-1.0`, `bge-m3`, `flint-v1.1-free`, or `sonic-3` is matched
- **THEN** each OpenCode/bare pair resolves respectively to Amazon/`us`, BAAI/`cn`, Recursive/`us`,
  or Cartesia/`us`

#### Scenario: Documented family boundaries include owner and suffixed forms

- **WHEN** `sonic-3.5`, `sonic-3.6`, `opencode/sonic-3.5`, `bge-m3-unsupervised`,
  `baai/bge-m3`, `flint-v1.1-free`, or `recursive/flint-v1.1` is matched
- **THEN** the Sonic forms resolve to Cartesia/`us`, both BGE-M3 forms to BAAI/`cn`, and both Flint
  forms to Recursive/`us`

#### Scenario: Other OpenCode names remain reviewable

- **WHEN** `opencode/ergo-1.0`, `opencode/bge-m4`, `opencode/flint-v1.2-free`,
  `opencode/sonic-4`, or bare `sonic` is matched
- **THEN** none gains provenance through a wave-17 pattern

### Requirement: Wave-17 stealth models remain exact unknown-lineage residue

The full IDs `opencode/big-pickle`, `opencode/iceman-free`, and
`opencode_go/iceman-contributor-free` SHALL remain without fixed provenance and SHALL be
acknowledged individually as stealth models. No Big Pickle, Iceman, or OpenCode residue prefix
SHALL be added.

#### Scenario: Three current stealth routes are acknowledged without lineage

- **WHEN** the drift check evaluates the three exact stealth-model IDs
- **THEN** each has no provenance match and is counted only as exact, dated, source-backed residue

#### Scenario: Future stealth variants remain actionable

- **WHEN** the drift check evaluates `opencode/big-pickle-v2`, `opencode/iceman-pro`, or
  `opencode_go/iceman-contributor-v2-free`
- **THEN** no wave-17 residue entry acknowledges it and it remains actionable

### Requirement: Wave-17 multi-vendor providers retain unknown unbound provenance

Unbound flows on CoreWeave, Cysuo, Oathbreaker, OpenCode Console, and OpenCode Go SHALL retain
`unknown` provenance. Only first-party Eevo SHALL gain a wave-17 provider default.

#### Scenario: Multi-vendor catalogs do not acquire provider defaults

- **WHEN** an unbound flow on `coreweave`, `cysuo`, `oathbreaker`, `opencode`, or
  `opencode_go` is resolved
- **THEN** its provenance remains `unknown` and no provider default is present
