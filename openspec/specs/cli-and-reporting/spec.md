# cli-and-reporting Specification

## Purpose
Command-line scan workflows and the text, JSON, diagram, SBOM, evidence, HTML, and related report
formats.
## Requirements
### Requirement: Scan command
The CLI SHALL provide a `scan` command that takes a path to scan, an optional policy, an optional
active classification, and an output format (human-readable, JSON, Mermaid, SARIF, SBOM, evidence, HTML, shields.io badge endpoint, or Suricata ruleset).

#### Scenario: Scan a path against a policy
- **WHEN** the user runs the scan command with a path, a policy, and a classification
- **THEN** the path is scanned and detected flows are evaluated against the policy for that classification

#### Scenario: Suricata format is accepted
- **WHEN** the user runs `borderlint scan . --policy p.json --classification c --format suricata`
- **THEN** a Suricata ruleset is emitted to stdout

### Requirement: CI exit code
The CLI SHALL exit with a non-zero status when any violation is found and a zero status otherwise,
except when an artifact-export format (`--format sbom`, `--format evidence`, `--format html`, `--format badge`, or `--format suricata`) is requested — an
export is not a gate and SHALL exit zero regardless of violations.

#### Scenario: Violation fails the build
- **WHEN** a scan finds at least one violation under a gating format
- **THEN** the CLI exits with a non-zero status

#### Scenario: Clean scan passes the build
- **WHEN** a scan finds no violations
- **THEN** the CLI exits with a zero status

#### Scenario: SBOM export does not gate
- **WHEN** `--format sbom` is requested and a scan finds a violation
- **THEN** the CLI exits with a zero status

#### Scenario: A failing state can still be filed as evidence
- **WHEN** the scan produces failing findings and the format is `evidence`
- **THEN** the document records the failures and the exit code is 0

#### Scenario: HTML export does not gate
- **WHEN** `--format html` is requested and a scan finds a violation
- **THEN** the CLI exits with a zero status

#### Scenario: Badge export does not gate
- **WHEN** `--format badge` is requested and a scan finds a violation
- **THEN** the CLI exits with a zero status

#### Scenario: Suricata export does not gate
- **WHEN** `--format suricata` is requested and a scan finds a violation
- **THEN** the CLI exits with a zero status

### Requirement: Output formats

The CLI SHALL produce a human-readable report, a machine-readable JSON report, and a Mermaid flow
map of detected flows. Every Mermaid node and subgraph label SHALL be emitted as a double-quoted
string in which Mermaid's escape prefix `#` is replaced by `#35;` and an embedded double quote by
`#quot;` — so that labels containing parentheses or slashes are carried inside the quotes rather
than breaking the flow map.

#### Scenario: Output formats details

- **WHEN** the detailed conditions for this requirement apply
- **THEN** the following rules apply: In the Mermaid flow map, each jurisdiction subgraph SHALL be
  titled by its jurisdiction code, and a provider that resolves to more than one jurisdiction SHALL
  render as a distinct node under each of those jurisdictions, each with an edge from the
  application node. The text report SHALL include a sovereignty column per flow, the JSON report
  SHALL include a `sovereignty` field per finding, and the Mermaid node label SHALL append the
  sovereignty bloc alongside the jurisdiction. Sovereignty SHALL be surfaced as additional
  information and SHALL NOT replace the residency jurisdiction in any output.

#### Scenario: JSON output requested
- **WHEN** the user requests JSON output
- **THEN** the CLI emits machine-readable findings, each carrying a `sovereignty` field

#### Scenario: Mermaid output requested
- **WHEN** the user requests Mermaid output
- **THEN** the CLI emits a flow map grouping each provider under its jurisdiction, each subgraph titled by the jurisdiction code, with each node label appending the sovereignty bloc

#### Scenario: A multi-jurisdiction provider appears under each jurisdiction
- **WHEN** a provider resolves to more than one jurisdiction (for example AWS Bedrock to `us` and `de`)
- **THEN** the Mermaid flow map renders a distinct node for that provider under each jurisdiction's subgraph, each with an edge from the application node

#### Scenario: A label with metacharacters is double-quoted
- **WHEN** a jurisdiction or provider label contains parentheses or a slash (for example `Unknown (region-dependent)` or `Custom / OpenAI-compatible endpoint`)
- **THEN** the Mermaid output emits it as a double-quoted label with the parentheses or slash inside the quotes

#### Scenario: Mermaid escape characters are entity-escaped
- **WHEN** a label contains a `#` or a double quote
- **THEN** they are emitted as `#35;` and `#quot;` respectively

#### Scenario: Sovereignty appears alongside residency in the text report
- **WHEN** a flow is reported in the human-readable text output
- **THEN** the row includes both the residency jurisdiction and the sovereignty bloc

### Requirement: Sovereignty reason in findings
The CLI SHALL surface a `sovereignty` finding reason, distinct from `residency`,
`denied_provider`, and `unknown`, whenever a flow's sovereignty is outside the declared
allow-list for the active classification. The reason SHALL appear in the text and JSON reports
and SHALL contribute to the exit code only when `sovereignty` is in `fail_on`.

#### Scenario: A sovereignty mismatch is reported as a reason
- **WHEN** a flow's sovereignty is outside the active classification's sovereignty allow-list
- **THEN** the finding's reasons include `sovereignty`

#### Scenario: Sovereignty reason does not fail by default
- **WHEN** a finding's only reason is `sovereignty` and `fail_on` does not include `sovereignty`
- **THEN** the finding is a warning and the run's exit code is unchanged on its account

### Requirement: Inventory mode without a policy
When no policy is provided, the CLI SHALL report detected flows and their jurisdictions and SHALL
exit zero.

#### Scenario: Scan with no policy
- **WHEN** the user runs a scan without providing a policy
- **THEN** the CLI reports detected flows and their jurisdictions and exits zero

### Requirement: Arrangement reference links

For a flagged cross-border flow, the report SHALL surface reference link(s) to the relevant cross-
border arrangement(s), drawn from a bundled arrangements list — each with a name, a URL, and a one-
line summary — selected by the flow's jurisdictions and the declared home location or home regime,
as context only and without adjudicating whether any applies.

#### Scenario: Arrangement reference links details

- **WHEN** the detailed conditions for this requirement apply
- **THEN** the following rules apply: When a `home_location` is declared, the report SHALL surface
  the cross-border arrangement reference(s) mapped to that home location in the bundled regime map;
  a home location that maps to no arrangement SHALL surface no home-derived reference. The Greater
  Bay Area facilitation is one such mapping: the report SHALL surface the GBA Standard Contract
  variant matching the Special Administrative Region in the flow — the (Mainland, Hong Kong)
  contract for a flow spanning `hk` and `CN-GBA`, and the (Mainland, Macao) contract for a flow
  spanning `mo` and `CN-GBA` (a flow spanning both SARs surfaces both), where a flow "spans" the
  jurisdictions appearing among the home location and the flagged destinations. A plain `cn`
  destination SHALL NOT surface any GBA Standard Contract. A flagged flow to an EU/EEA jurisdiction
  SHALL surface the GDPR transfers reference. When no `home_location` is declared, a declared
  `home_regime` SHALL surface the existing GBA Standard Contract reference exactly as before.

#### Scenario: A Hong Kong–GBA flow surfaces the GBA Standard Contract
- **WHEN** a flagged flow crosses between `hk` and `CN-GBA` under a declared home regime
- **THEN** the report surfaces the GBA Standard Contract reference, and not for a plain `cn` destination

#### Scenario: A Macao–GBA flow surfaces the (Mainland, Macao) Standard Contract
- **WHEN** the home location is `mo` and a flagged flow resolves to `CN-GBA` (or the home location is `CN-GBA` and a flagged flow resolves to `mo`)
- **THEN** the report surfaces the (Mainland, Macao) GBA Standard Contract

#### Scenario: A flow spanning both SARs surfaces both contracts
- **WHEN** the home location is `CN-GBA` and flagged flows resolve to both `hk` and `mo`
- **THEN** the report surfaces both the (Mainland, Hong Kong) and the (Mainland, Macao) GBA Standard Contracts

#### Scenario: A Mainland China flow surfaces the PIPL reference
- **WHEN** a flagged flow resolves to `cn` (Mainland China, outside the GBA)
- **THEN** the report surfaces the PIPL cross-border transfer reference

#### Scenario: An EU/EEA flow surfaces the GDPR reference
- **WHEN** a flagged flow resolves to an EU/EEA jurisdiction (the `eu` token or an EU/EEA member country code)
- **THEN** the report surfaces the GDPR transfers reference

#### Scenario: A home location with no mapped arrangement surfaces none
- **WHEN** the declared `home_location` maps to no cross-border arrangement in the bundled regime map and a flagged flow resolves to a non-EU/EEA destination
- **THEN** no home-derived arrangement reference is surfaced and the flow is still reported

### Requirement: SARIF output
The CLI SHALL emit findings as SARIF 2.1.0 when SARIF output is requested: a top-level object with
`version` set to `2.1.0`, a `$schema`, and a `runs` array whose entry has `tool.driver.name` set to
`borderlint` and one `results` entry per finding, each carrying a `ruleId`, a `level`, a `message`,
and a physical `file:line` location.

#### Scenario: SARIF requested
- **WHEN** the user requests SARIF output
- **THEN** the CLI emits a SARIF 2.1.0 document whose run has `tool.driver.name` `borderlint` and one result per finding, each with a `ruleId`, a `level`, a `message`, and a `file:line` location

### Requirement: Waived findings are reported
A waived finding SHALL appear in the output marked as waived with its justification, distinct from a
violation, and SHALL NOT contribute to the failure exit code. In SARIF, a waived result SHALL carry
`level` `note` and a `suppressions` entry so that a code-scanning consumer does not treat it as failing.

#### Scenario: A waived flow in the report
- **WHEN** a flow has been waived
- **THEN** it appears marked as waived with its justification and does not cause a non-zero exit

#### Scenario: A waived flow is suppressed in SARIF
- **WHEN** SARIF output is requested and a finding is waived
- **THEN** its SARIF result has `level` `note` and a `suppressions` entry

### Requirement: Regime tags

The report SHALL tag a flagged flow with the data-protection regime(s) implicated, drawn from the
bundled regime map, as informational context. When a `home_location` is declared, the tags SHALL be
derived from the regime mapped to the home location and the regime mapped to each flagged
destination; a jurisdiction with no mapped regime SHALL contribute no tag. The bundled map includes
`hk` → PDPO, `mo` → Macao PDPA, and `cn`/`CN-GBA` → PIPL.

#### Scenario: Regime tags details

- **WHEN** the detailed conditions for this requirement apply
- **THEN** the following rules apply: When no `home_location` is declared, the tags SHALL be derived
  from the declared `home_regime` and `cn`/`CN-GBA` destinations exactly as before (`pdpo` → PDPO,
  `pipl` or a `cn`/`CN-GBA` destination → PIPL). GDPR is surfaced as an arrangement reference only,
  never as a regime tag.

#### Scenario: HK entity sending to Mainland China
- **WHEN** the declared home regime is `pdpo` and a flagged flow resolves to `cn` or `CN-GBA`
- **THEN** the flow is tagged with PDPO and PIPL

#### Scenario: Macao entity sending to the Mainland GBA
- **WHEN** the declared home location is `mo` and a flagged flow resolves to `CN-GBA`
- **THEN** the flow is tagged with Macao PDPA and PIPL

#### Scenario: A Macao destination implies the Macao regime
- **WHEN** the declared home location is `hk` and a flagged flow resolves to `mo`
- **THEN** the flow is tagged with PDPO and Macao PDPA

#### Scenario: An unmapped jurisdiction contributes no regime tag
- **WHEN** the declared home location maps to no regime and a flagged flow resolves to a destination that maps to no regime
- **THEN** no regime tag is surfaced for that flow

### Requirement: Context does not change the verdict
Regime tags and arrangement references SHALL NOT change a finding's severity or the exit code, and
SHALL NOT appear as SARIF results or alter any SARIF result's level.

#### Scenario: Tags and references do not affect pass/fail
- **WHEN** a flagged flow is tagged and an arrangement reference is surfaced
- **THEN** its severity and the process exit code are identical to the same flow without tags or references

#### Scenario: SARIF is unaffected
- **WHEN** SARIF output is requested
- **THEN** regime tags and arrangement references add no results and change no result's level

### Requirement: AI data-flow SBOM export

The CLI SHALL provide a `--format sbom` export that emits a policy-independent JSON inventory of
every detected AI flow, under an envelope carrying a schema identifier (`borderlint.ai-dataflow-
sbom/1`), the borderlint version, and the KB review date. Each component SHALL list a provider's id,
name, sorted resolved jurisdiction(s), and call sites — each with `file`, `line`, `kind`,
`evidence`, and `jurisdiction`.

#### Scenario: AI data-flow SBOM export details

- **WHEN** the detailed conditions for this requirement apply
- **THEN** the following rules apply: The document SHALL contain no per-flow severity, level, or
  verdict field. The export SHALL be deterministic: every list (components, sites, jurisdictions) is
  totally ordered, object keys are sorted, and no wall-clock timestamp is emitted — so two runs of
  the same version over the same tree produce byte-identical output.

#### Scenario: SBOM lists every detected flow under the envelope
- **WHEN** `--format sbom` runs over a path with AI provider usage
- **THEN** the output is a JSON document whose envelope carries the schema id, the borderlint version, and the KB date, and whose components list each provider with its jurisdiction(s) and call sites

#### Scenario: Inventory mode requires no policy
- **WHEN** `--format sbom` runs without a policy
- **THEN** the document lists every detected flow and the CLI exits zero

#### Scenario: Policy-independent and non-gating
- **WHEN** `--format sbom` runs with a policy under which a detected flow would fail
- **THEN** the document still lists that flow with no severity, level, or verdict field, and the process exits zero

#### Scenario: Deterministic output
- **WHEN** the same path is scanned twice with `--format sbom`
- **THEN** the two outputs are byte-identical, with every list totally ordered, object keys sorted, and no timestamp present

### Requirement: SBOM diff mode

The CLI SHALL provide a `diff` command that takes two AI data-flow SBOM documents — a baseline and a
current one — and reports, in human-readable and JSON form, the data flows added and removed between
them. A flow is the pair (provider id, jurisdiction) for each jurisdiction in a component's
`jurisdictions` list; provider identity is the component id, not its display name.

#### Scenario: SBOM diff mode details

- **WHEN** the detailed conditions for this requirement apply
- **THEN** the following rules apply: The command defines its own exit status, independent of the
  policy-violation gate of `scan`: it SHALL exit 1 when the current SBOM introduces a flow to a
  non-`local` jurisdiction (including `unknown`) that is absent from the baseline, SHALL exit 0
  otherwise (removed-only or `local`-only changes do not gate), and SHALL exit 2 when an input is
  not a valid `borderlint.ai-dataflow-sbom/1` document. Removed flows SHALL be reported but SHALL
  NOT affect the exit status.

#### Scenario: A new cross-border flow gates the build
- **WHEN** the current SBOM contains a (provider, jurisdiction) flow to a non-`local` jurisdiction absent from the baseline
- **THEN** the command reports it as added and exits 1

#### Scenario: A new unknown-jurisdiction flow gates the build
- **WHEN** the only added flow is to the `unknown` jurisdiction
- **THEN** the command reports it as added and exits 1

#### Scenario: A new local-only flow does not gate
- **WHEN** the only added flow is to the `local` jurisdiction
- **THEN** the command reports it as added and exits 0

#### Scenario: Removed flows do not gate
- **WHEN** a flow present in the baseline is absent from the current SBOM and no non-`local` flow was added
- **THEN** the command reports it as removed and exits 0

#### Scenario: Swapping the inputs inverts added and removed
- **WHEN** the baseline and current documents are exchanged
- **THEN** a flow previously reported as added is reported as removed

#### Scenario: Non-SBOM input is rejected
- **WHEN** an input file is not a `borderlint.ai-dataflow-sbom/1` document
- **THEN** the command exits 2

### Requirement: Mermaid root node identifies the scanned codebase

The Mermaid flow map's application (root) node SHALL be labelled with the scanned codebase's name
and, when determinable, its version. The name SHALL be read from a PEP 621 `pyproject.toml`
`[project]` table or a `package.json` at the scan root, falling back to the scan directory's name;
the version SHALL be a git tag when one is available, else the version from the **same manifest that
supplied the name**.

#### Scenario: Mermaid root node identifies the scanned codebase details

- **WHEN** the detailed conditions for this requirement apply
- **THEN** the following rules apply: When no name is determinable the node SHALL use a generic
  label. Resolution is best-effort: it reads only the scan root's manifests and a local `git`
  invocation, accesses no network, and SHALL NOT fail the scan if git is absent or returns no tag.
  The label SHALL be a single line, escaped like any other Mermaid label. Only the Mermaid root node
  is affected; other output formats are unchanged.

#### Scenario: package.json names the root node
- **WHEN** the scan root contains a `package.json` with name `acme-bot` and version `1.2.3` and is not a git repository
- **THEN** the Mermaid application node is labelled `acme-bot@1.2.3`

#### Scenario: pyproject [project] names the root node
- **WHEN** the scan root contains a `pyproject.toml` `[project]` table with name `acme` and version `0.4.0` and is not a git repository
- **THEN** the Mermaid application node is labelled `acme@0.4.0`

#### Scenario: a git tag supplies the version when git is available
- **WHEN** the scan root is a git repository whose latest tag is `v2.0.0` and git is available
- **THEN** the Mermaid application node's version is `v2.0.0`

#### Scenario: a manifest name without a version
- **WHEN** the scan root's manifest supplies a name but no version and no git tag is available
- **THEN** the Mermaid application node is labelled with the bare name and no `@`

#### Scenario: fallback to the directory name
- **WHEN** the scan root has no manifest name and no determinable version
- **THEN** the Mermaid application node is labelled with the scan directory's name

#### Scenario: a label with metacharacters stays single-line and escaped
- **WHEN** a resolved name contains a double quote, a `#`, or a newline
- **THEN** the Mermaid application node label is escaped (`#`→`#35;`, `"`→`#quot;`) and rendered on a single line

### Requirement: Provider category in output

Reports SHALL surface a provider's category so a data-at-rest sink or observability destination is
distinguishable from an inference API. The category defaults to `inference`, is `vector_store` for managed vector
databases, and is `observability` for Langfuse and LangSmith. The category MUST appear in the text, JSON, and SBOM outputs and MUST NOT change the
pass/fail verdict. Text output SHALL annotate observability providers as `(observability)`.

#### Scenario: Text report marks a vector store
- **WHEN** the text report includes a vector-store provider
- **THEN** its line is annotated as a vector store (e.g. `(vector store)`), distinct from an
  inference provider

#### Scenario: JSON and SBOM carry the category
- **WHEN** output is requested as JSON or SBOM
- **THEN** each finding/component includes a `category` field (`inference`, `vector_store`, or `observability`)

#### Scenario: Category does not affect the verdict
- **WHEN** the same flows are scanned
- **THEN** adding the category changes no severity — pass/fail depends only on jurisdiction and
  provider rules

#### Scenario: Text report marks observability
- **WHEN** a text report includes a Langfuse or LangSmith provider
- **THEN** its provider line is annotated `(observability)`

#### Scenario: JSON and SBOM carry observability category
- **WHEN** a scan with a Langfuse or LangSmith finding renders as JSON or SBOM
- **THEN** the existing category field contains `observability`

#### Scenario: Observability category does not affect the verdict
- **WHEN** an observability flow is evaluated under a residency or unknown-jurisdiction policy
- **THEN** severity and exit status depend on the existing policy rules, not the provider category

### Requirement: Home location

The report SHALL accept an optional `home_location` in the policy, expressed as a lowercase
ccTLD/ISO-3166 country code or a recognised special token, identifying the entity's seat, and SHALL
derive the home data-protection regime tag and cross-border arrangement reference(s) from the
bundled regime map. The Greater Bay Area seats `hk`, `mo`, and `CN-GBA` map respectively to PDPO,
Macao PDPA, and PIPL and select the GBA Standard Contract variant.

#### Scenario: Home location details

- **WHEN** the detailed conditions for this requirement apply
- **THEN** the following rules apply: A `home_location` with no entry in the bundled regime map
  SHALL derive no home regime tag and no home-derived arrangement reference, without failing the
  run. When `home_location` is absent, the report SHALL use a declared `home_regime` (`pdpo` or
  `pipl`) with its existing regime-tag and arrangement behaviour unchanged.

#### Scenario: A Macao home location implies the Macao regime and contract
- **WHEN** the policy declares `home_location` `mo` and a flagged flow resolves to `CN-GBA`
- **THEN** the flow is tagged Macao PDPA (home) and the report surfaces the (Mainland, Macao) Standard Contract

#### Scenario: home_regime pdpo is unchanged
- **WHEN** the policy declares `home_regime` `pdpo` and no `home_location`
- **THEN** regime tags and arrangement references behave as before — PDPO home, the GBA Standard Contract for a `CN-GBA` flow

#### Scenario: home_regime pipl is unchanged
- **WHEN** the policy declares `home_regime` `pipl` and no `home_location`, and a flagged flow resolves to `CN-GBA`
- **THEN** regime tags and arrangement references behave as before — a PIPL tag and the existing GBA Standard Contract reference

#### Scenario: An unmapped home location degrades gracefully
- **WHEN** the policy declares `home_location` `br` (Brazil, which has no entry in the bundled regime map) and a flagged flow resolves to `us`
- **THEN** no home regime tag and no home-derived arrangement reference are surfaced, and the run is not failed on account of the unmapped home location

### Requirement: Home jurisdiction coverage (APAC/EMEA)

The bundled regime map SHALL include the following home jurisdictions, each resolving to the stated
data-protection regime tag (where one applies) and surfacing the stated cross-border arrangement
reference for a flagged cross-border flow, as informational context only (never adjudicated, never
affecting the verdict or exit code): - `jp` → APPI; reference: APPI cross-border transfer (Art. 28)
- `kr` → PIPA; reference: PIPA overseas transfer (Art.

#### Scenario: Home jurisdiction coverage (APAC/EMEA) details

- **WHEN** the detailed conditions for this requirement apply
- **THEN** the following rules apply: 28-8) - `sg` → PDPA (SG); reference: PDPA Transfer Limitation
  Obligation (s.26) - `au` → Privacy Act / APPs; reference: Australian Privacy Principle 8 - `gb`
  (and its `uk` alias) → UK GDPR / DPA 2018; reference: UK international data transfer (IDTA /
  Addendum) - `eu` → no separate regime tag; reference: GDPR transfers (the existing `gdpr`
  arrangement). GDPR remains an arrangement reference, never a regime tag. - `my` → PDPA (MY);
  reference: Malaysia PDPA cross-border transfer (s.129)

#### Scenario: A Japan home location surfaces APPI
- **WHEN** the policy declares `home_location` `jp` and a flagged flow resolves to a non-`jp` destination
- **THEN** the flow is tagged APPI and the report surfaces the APPI cross-border transfer reference

#### Scenario: A UK home location via the uk alias surfaces the IDTA
- **WHEN** the policy declares `home_location` `uk` and a flagged flow resolves to a non-`gb` destination
- **THEN** the home location is treated as `gb`, the flow is tagged UK GDPR / DPA 2018, and the report surfaces the UK international data transfer (IDTA / Addendum) reference

#### Scenario: An EU home location surfaces the GDPR reference, not a tag
- **WHEN** the policy declares `home_location` `eu` and a flagged flow resolves to a non-EU/EEA destination
- **THEN** the report surfaces the existing GDPR transfers reference, and GDPR is not added as a regime tag

#### Scenario: A Malaysia home location surfaces the s.129 reference
- **WHEN** the policy declares `home_location` `my` and a flagged flow resolves to a non-`my` destination
- **THEN** the flow is tagged PDPA (MY) and the report surfaces the Malaysia PDPA cross-border transfer (s.129) reference

#### Scenario: Coverage is context only
- **WHEN** any of these home locations is declared and a flow is flagged
- **THEN** the regime tag and arrangement reference do not change the finding's severity or the process exit code

#### Scenario: Existing GBA home locations are unchanged
- **WHEN** the policy declares `home_location` `hk` and a flagged flow resolves to `CN-GBA`
- **THEN** the flow is tagged PDPO and PIPL and the report surfaces the GBA Standard Contract, exactly as before this change

### Requirement: Provenance in report output

Every report format SHALL surface each flow's provenance bloc alongside residency and sovereignty,
never replacing either: the text report SHALL include a provenance segment per provider line; the
JSON report SHALL include a `provenance` field per finding;

#### Scenario: Provenance in report output details

- **WHEN** the detailed conditions for this requirement apply
- **THEN** the following rules apply: the Mermaid diagram SHALL reflect the provenance in the node
  label when it differs from the flow's sovereignty and is not `unknown` (identical blocs would only
  repeat the label, and `unknown` would add noise); the SARIF output SHALL include the provenance in
  the result message; the SBOM SHALL include a `provenances` list per component. The provenance
  reasons SHALL have human-readable descriptions in report output.

#### Scenario: Text report shows provenance
- **WHEN** the text report renders a flow with provenance `cn`
- **THEN** the provider line includes a provenance segment naming the bloc

#### Scenario: JSON report carries the provenance field
- **WHEN** the JSON report renders a finding
- **THEN** the finding object includes a `provenance` field with the flow's bloc

#### Scenario: SBOM aggregates provenances
- **WHEN** the SBOM renders a component with detections of provenance `us` and `cn`
- **THEN** the component's `provenances` list contains both blocs

### Requirement: No new required CLI flags for provenance
Provenance evaluation SHALL be driven entirely by the policy file; the CLI SHALL NOT require any
new flag to enable, evaluate, or report provenance.

#### Scenario: Existing invocation surfaces provenance
- **WHEN** a scan runs with only the existing flags against a policy without a provenance block
- **THEN** provenance is reported per flow and no provenance verdict is produced

### Requirement: The model's developer organisation is reported
Report output SHALL name the model's developer organisation, when the provenance map knows it,
alongside the model identifier: as a field in the JSON report, beside the model in the text
report, and per site in the SBOM. The `model_denied` reason SHALL have a human-readable
description in report output. Findings whose model resolved without a known organisation SHALL
render exactly as before.

#### Scenario: JSON carries the organisation
- **WHEN** the JSON report renders a finding whose model reference resolved via a map pattern carrying an organisation
- **THEN** the finding object includes a `model_org` field naming it

#### Scenario: Text names the organisation beside the model
- **WHEN** the text report renders a flow with a bound model whose organisation is known
- **THEN** the model annotation names the organisation

#### Scenario: Unknown organisation changes nothing
- **WHEN** a finding's model resolved via a user-KB pattern with no organisation
- **THEN** the report renders as before, with no empty organisation field

### Requirement: Evidence pack output format

The system SHALL provide an `evidence` output format rendering a self-contained transfer- inventory
document containing: an audit envelope; a per-flow inventory carrying the provider and its category,
residency jurisdiction, sovereignty bloc, provenance bloc with the developer organisation and model
identifier when known, applicable cross-border arrangement references, the verdict with its reasons,
and the code locations;

#### Scenario: Evidence pack output format details

- **WHEN** the detailed conditions for this requirement apply
- **THEN** the following rules apply: a register of every active waiver with its location and
  justification; and summary counts by verdict. Without a policy, the document SHALL render in
  inventory framing — flows and axes without verdicts.

#### Scenario: The inventory carries all three axes and the org
- **WHEN** the evidence pack renders a flow with residency `hk`, sovereignty `us`, provenance `cn`, and a bound model with a known developer organisation
- **THEN** the flow's row shows all three axes, the model identifier, and the organisation

#### Scenario: Waivers are registered, not hidden
- **WHEN** a finding was waived with a justification
- **THEN** the waiver register lists its code location and justification, and the summary counts it as waived

#### Scenario: No policy still yields a fileable inventory
- **WHEN** the evidence pack renders from a scan with no policy
- **THEN** the document contains the envelope and the per-flow inventory without verdicts

### Requirement: Evidence audit envelope

The evidence pack SHALL open with an audit envelope stating: the tool version, the last- reviewed
dates of the bundled knowledge bases, the scan timestamp in UTC, the scanned path's resolved git
commit, the policy file's SHA-256 digest, and the declared classification and home location. Each
envelope field that cannot be resolved SHALL render as `unavailable` rather than being omitted.

#### Scenario: Evidence audit envelope details

- **WHEN** the detailed conditions for this requirement apply
- **THEN** the following rules apply: Envelope resolution SHALL perform no network access, and the
  timestamp SHALL honour `SOURCE_DATE_EPOCH` when set.

#### Scenario: The envelope pins the scan to a commit and a policy version
- **WHEN** the scanned path is a git repository and a policy file is supplied
- **THEN** the envelope states the commit hash and the policy digest

#### Scenario: Unresolvable fields are stated, not dropped
- **WHEN** the scanned path is not a git repository
- **THEN** the envelope's commit field reads `unavailable`

#### Scenario: A reproducible-build pipeline gets a deterministic pack
- **WHEN** `SOURCE_DATE_EPOCH` is set and the same tree and policy are scanned twice
- **THEN** the two evidence packs are byte-identical

### Requirement: Regime-aligned evidence annex

The evidence pack SHALL include a regime annex when the declared home location falls under a regime
present in the bundled regime-expectations data, mapping the inventory to that regime's documented
filing expectations with citations. Fields the static scan cannot determine SHALL render as
explicitly marked org-supplied blanks, never fabricated values. Home locations outside the covered
set SHALL receive the generic document with no annex.

#### Scenario: Regime-aligned evidence annex details

- **WHEN** the detailed conditions for this requirement apply
- **THEN** the following rules apply: The expectations data SHALL be bundled, carry a last-reviewed
  date, and remain advisory — references, never adjudication of filing sufficiency.

#### Scenario: A Hong Kong home base gets the PDPO annex
- **WHEN** the policy declares `home_location` `hk` and the format is `evidence`
- **THEN** the pack includes an annex citing the PCPD cross-border guidance, with static fields filled from findings and org-supplied fields rendered as marked blanks

#### Scenario: A Mainland GBA home base gets PIPL and GBA SC framing
- **WHEN** the policy declares a `cn` or `CN-GBA` home location
- **THEN** the annex cites the PIPL PIA and transfer-route expectations and references the GBA Standard Contract where the flows qualify

#### Scenario: A Macao home base gets the Macao PDPA annex
- **WHEN** the policy declares `home_location` `mo`
- **THEN** the annex cites the Macao PDPA transfer expectations and references the (Mainland, Macao) GBA Standard Contract variant where the flows qualify

#### Scenario: A Singapore home base gets the PDPA annex
- **WHEN** the policy declares `home_location` `sg`
- **THEN** the annex cites PDPA s.26 and the PDPC transfer documentation expectations

#### Scenario: An uncovered home base gets no fake annex
- **WHEN** the policy declares a home location with no entry in the expectations data
- **THEN** the pack renders without a regime annex and states no annex is available for that regime

#### Scenario: A legacy home_regime-only policy gets the generic pack
- **WHEN** the policy declares `home_regime` but no `home_location`
- **THEN** the pack renders without a regime annex

### Requirement: HTML report format

The CLI SHALL accept `--format html` on the scan command and emit a single, self-contained HTML
document to stdout. The document SHALL fetch no external resource when opened (no scripts,
stylesheets, fonts, or images loaded from a network), so that it renders fully when opened offline
or in an air-gapped environment.

#### Scenario: HTML report format details

- **WHEN** the detailed conditions for this requirement apply
- **THEN** the following rules apply: All content derived from the scanned repository (file paths,
  evidence strings, model identifiers, waiver reasons) SHALL be HTML-escaped so that scanned source
  text cannot inject markup or script into the report.

#### Scenario: HTML output requested
- **WHEN** the user runs a scan with `--format html`
- **THEN** the CLI emits one HTML document containing every reported flow

#### Scenario: The document is self-contained
- **WHEN** the HTML report is generated
- **THEN** it contains no element that fetches a remote resource — no external script, stylesheet, font, or image; reference hyperlinks (`<a href>`, e.g. arrangement links) are permitted because a browser does not fetch them on open

#### Scenario: Scanned content cannot inject markup
- **WHEN** a detected evidence string or file path contains HTML-significant characters (for example `<script>`)
- **THEN** the report renders them as escaped text, not as markup

### Requirement: HTML report content

The HTML report SHALL include: a metadata header stating the scanned path, the git commit of the
scanned repository ("unavailable" when it cannot be resolved), the knowledge base's last-reviewed
dates, and — when a policy is supplied — the policy file's SHA-256 digest and the declared
classification;

#### Scenario: HTML report content details

- **WHEN** the detailed conditions for this requirement apply
- **THEN** the following rules apply: the findings grouped by residency jurisdiction, each flow
  showing its residency jurisdiction, sovereignty bloc, and provenance bloc together with its
  severity; and, when at least one waiver is present, a waiver register listing each waived flow
  with its recorded justification. In inventory mode (no policy) the report SHALL list flows and
  jurisdictions without verdict severities. Applicable regime tags and arrangement references SHALL
  be surfaced as in other report formats.

#### Scenario: Findings are grouped by jurisdiction with all three axes
- **WHEN** the HTML report is generated for a scan with findings in more than one jurisdiction
- **THEN** flows appear grouped under their residency jurisdiction, and each flow row shows residency, sovereignty, and provenance

#### Scenario: Policy metadata appears in the header
- **WHEN** a policy file and classification are supplied
- **THEN** the header includes the policy SHA-256 digest and the classification alongside the scanned path and KB review dates

#### Scenario: Waiver register is present when waivers exist
- **WHEN** at least one finding is waived via an inline waiver
- **THEN** the report contains a waiver register listing the waived flow and its justification

#### Scenario: Inventory mode renders without severities
- **WHEN** `--format html` is used without `--policy`
- **THEN** the report lists detected flows and their jurisdictions and contains no pass/fail verdicts

#### Scenario: A flagged cross-border flow surfaces its arrangement reference
- **WHEN** a flagged flow implicates a cross-border arrangement (for example an `hk` home with a `CN-GBA` destination)
- **THEN** the report surfaces the applicable regime tags and renders the arrangement reference as a hyperlink

### Requirement: Init command
The CLI SHALL provide an `init` command, as a third subcommand alongside `scan` and `diff`, that scaffolds a `residency.json` policy. The command SHALL accept `--home <seat>`, `--classes <csv>`, `--output <path>` (default `./residency.json`), and `--force` options.

#### Scenario: Init subcommand is listed
- **WHEN** the user runs `borderlint --help`
- **THEN** `init` appears as an available subcommand alongside `scan` and `diff`

#### Scenario: Init accepts its options
- **WHEN** the user runs `borderlint init --home hk --classes customer-pii --output out.json --force`
- **THEN** the command parses without error and uses those values

### Requirement: CLI explain flag
The CLI SHALL accept an `--explain` flag on the `scan` command.

#### Scenario: Flag parsing
- **WHEN** user runs `borderlint scan . --policy p.json --classification c --explain`
- **THEN** the system SHALL parse the flag and enable explanations in output

### Requirement: Explain field in JSON output
The JSON output SHALL include an `explanation` field per finding when `--explain` is set, and SHALL omit the field when it is not set.

#### Scenario: JSON with explain
- **WHEN** scan runs with `--format json --explain`
- **THEN** each finding object SHALL contain `explanation` string

#### Scenario: JSON without explain
- **WHEN** scan runs with `--format json` and no `--explain`
- **THEN** finding objects SHALL NOT contain an `explanation` key

### Requirement: Explain field in text output
The text output SHALL include explanation lines per finding when `--explain` is set.

#### Scenario: Text with explain
- **WHEN** scan runs with `--format text --explain`
- **THEN** each finding block SHALL include an explanation line

### Requirement: Evidence pack data-practices register
The evidence pack SHALL include a data-practices register listing, for every provider in
the flow inventory that has a curated entry, its training default, retention window,
subprocessor link, and enterprise-tier note, each with source citation and retrieval date.
Providers in the inventory without a curated entry SHALL appear in the register marked as
not curated. The register SHALL carry the advisory disclaimer and SHALL NOT affect verdicts
or summary counts.

#### Scenario: Curated providers are registered with citations
- **WHEN** the evidence pack renders a flow whose provider has a curated data-practices entry
- **THEN** the register lists that provider's facts with citations and retrieval dates

#### Scenario: Uncurated providers stay visible
- **WHEN** the evidence pack renders a flow whose provider has no curated entry
- **THEN** the register marks that provider as not curated rather than omitting it

#### Scenario: The register leaves verdicts untouched
- **WHEN** the same tree and policy are scanned with and without the data-practices knowledge base present
- **THEN** both runs produce identical verdicts, summary counts, and exit codes


### Requirement: Invalid input files fail with a clean error
The CLI SHALL reject an input file that is missing, unreadable, malformed, or contains
invalid values by printing a single `error: …` line to stderr and exiting with status 2 —
never an unhandled traceback. This applies to every user-supplied file the CLI loads:
the custom provider knowledge base (`--providers`), the residency policy (`--policy`),
and both SBOM documents in `diff` mode.

#### Scenario: A missing policy file fails cleanly
- **WHEN** `borderlint scan <path> --policy /nonexistent.json --classification x` is run
- **THEN** the CLI prints an `error:` line naming the problem and exits 2, with no
  traceback on stderr

#### Scenario: A malformed policy file fails cleanly
- **WHEN** the policy file is not valid JSON
- **THEN** the CLI prints an `error:` line and exits 2, with no traceback on stderr

#### Scenario: An invalid policy value fails cleanly
- **WHEN** the policy file is valid JSON but contains an invalid token (for example an
  unknown sovereignty bloc in a classification allow-list)
- **THEN** the CLI prints an `error:` line describing the invalid value and exits 2,
  with no traceback on stderr

### Requirement: Git invocations on scanned repos are config-neutralized
The CLI SHALL neutralize a scanned (potentially untrusted) repository's configuration on
every `git` subprocess it runs against that repository: `-c core.fsmonitor=false`,
`-c core.hooksPath=/dev/null`, and `GIT_OPTIONAL_LOCKS=0`. This covers both the tag
lookup for the Mermaid project label and the commit lookup for the evidence/HTML audit
envelope, so a scanned repo cannot influence or be mutated by the scan's own git calls.

#### Scenario: Evidence envelope uses the same hardened git posture as the tag lookup
- **WHEN** the CLI collects the audit envelope's `git rev-parse HEAD` for an
  `evidence` or `html` scan of a repository
- **THEN** the invocation carries `-c core.fsmonitor=false`,
  `-c core.hooksPath=/dev/null`, and `GIT_OPTIONAL_LOCKS=0`, matching the flags used
  for the Mermaid project-label tag lookup
