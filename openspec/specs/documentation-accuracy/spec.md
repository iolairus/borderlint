# documentation-accuracy Specification

## Purpose
Requirements for accurate, task-oriented, reader-focused project documentation.
## Requirements
### Requirement: Capability statuses reflect shipped behavior

The capability map SHALL mark a capability shipped only when its current specification and
implementation are present, and SHALL NOT mark implemented capabilities as pending. In particular,
plain-language explanations and remediation hints (`--explain`) SHALL be listed as shipped.

#### Scenario: Reader checks explanation support
- **WHEN** a reader consults G2 in the capability map
- **THEN** it identifies `--explain` explanations and remediation hints as shipped rather than next

#### Scenario: Reader checks remaining work
- **WHEN** a reader compares the capability map with current specifications
- **THEN** shipped, next, and later statuses do not contradict the implemented behavior

### Requirement: Product documentation describes current capabilities

README and other current product documentation SHALL provide accurate commands and feature claims
for the shipped detection languages, flow categories, policy dimensions, output formats, and CI
integrations. Documentation MUST NOT present an unsupported command or omit a limitation whose
absence would materially mislead a user. Documentation SHALL distinguish residency-policy coverage
from legal-context coverage.

#### Scenario: Product documentation describes current capabilities details

- **WHEN** the detailed conditions for this requirement apply
- **THEN** the following rules apply: It SHALL state that any well-formed country code can be
  declared as a home location and used in residency allow-lists. It SHALL list the home locations
  with curated legal context and SHALL state that other well-formed home locations add no derived
  legal context. It MUST NOT describe residency policies as limited to Hong Kong, the GBA, APAC, or
  EMEA.

#### Scenario: User follows a documented command
- **GIVEN** a command is presented as supported by the current release
- **WHEN** it is compared with the CLI and current specifications
- **THEN** its arguments, formats, and described behavior are supported

#### Scenario: User reviews current integrations
- **WHEN** a reader consults the CI and capability summaries
- **THEN** GitHub Actions, Jenkins, and GitLab CI are represented as available integrations

#### Scenario: User declares an unmapped home location
- **GIVEN** current behaviour accepts `br` as a home location but has no curated legal context for it
- **WHEN** a reader consults the README or capability guide
- **THEN** the documentation says the home location works without derived legal context and does not describe it as outside the residency-policy scope

### Requirement: Installation and CI examples use current distribution

Current installation and CI examples SHALL use the public PyPI package or the current release tag
as appropriate. They MUST NOT describe the public repository as private or require source-access
tokens for ordinary PyPI installation.

#### Scenario: Consumer copies a CI example
- **WHEN** a consumer uses a shipped GitHub Actions, Jenkins, or GitLab CI example
- **THEN** its installation source and release reference are current and its documented scan command
  remains policy-gated

### Requirement: Agent integration documentation is current

Claude Code and Cursor documentation SHALL describe the shipped installation paths and preserve
the specified pre-addition scan, SBOM-diff backstop, and justified-waiver guidance.

#### Scenario: User installs an agent integration
- **WHEN** a user follows the Claude Code or Cursor documentation
- **THEN** the referenced files and installation commands exist and match the current integration
  contract

### Requirement: Documentation uses direct, reader-focused language

Current user, contributor, and integration documentation SHALL use active verbs when the actor is
known and imperative verbs for instructions. Narrative prose MUST NOT use “gate” as a verb,
“surface” as a verb, “seat” for a configured home location, “scaffold” as a verb, “eval-set” for the
policy, or “orthogonal axes” for the three checks.

#### Scenario: Documentation uses direct, reader-focused language details

- **WHEN** the detailed conditions for this requirement apply
- **THEN** the following rules apply: It SHALL use the corresponding direct terms: “fail” or
  “block,” “show,” “report,” or “link to,” “home location,” “create” or “generate,” “policy,” and
  “separate checks.” Exact commands, policy fields, output values, and necessary technical or legal
  terms MUST remain unchanged.

#### Scenario: Reader learns how policy enforcement works

- **WHEN** the reader encounters a description of a policy violation during a policy-enforcement
  scan that uses a gating output format
- **THEN** the documentation says directly that borderlint returns a non-zero exit code or fails
  the build, rather than saying that the command “gates” CI

#### Scenario: Reader chooses an export format

- **WHEN** the reader encounters documentation for SBOM, evidence, HTML, badge, or Suricata exports
- **THEN** the documentation states that these exports return zero rather than implying that every
  policy violation fails the build

#### Scenario: Documentation describes product behavior

- **WHEN** a reviewer searches narrative prose for the unclear terms named in this requirement
- **THEN** each occurrence is replaced with its direct equivalent or is a literal command, policy
  field, output value, or proper name whose spelling must remain unchanged

### Requirement: Documentation is structured around reader tasks

The README SHALL place its quick start before detailed capability and reference sections. The quick
start SHALL show, in order, installation, an inventory scan, policy creation, and a policy-
enforcement scan, and SHALL explain the resulting CI behavior. Ordered installation and contribution
procedures SHALL use numbered steps with imperative verbs.

#### Scenario: Documentation is structured around reader tasks details

- **WHEN** the detailed conditions for this requirement apply
- **THEN** the following rules apply: Each current document SHALL explain residency, sovereignty,
  provenance, software bill of materials (SBOM), and Model Context Protocol (MCP) at its first use
  of those concepts, or link directly to that explanation in the same document. The README SHALL
  contain no more than 180 lines and SHALL act as an entry point to detailed user, capability, and
  contributor documentation. Detailed reference material removed from the README SHALL remain
  available through direct links to the relevant destination section.

#### Scenario: New user follows the README
- **WHEN** a reviewer inspects the README quick start
- **THEN** it presents `pip install borderlint`, `borderlint scan .`, `borderlint init .`, and a
  policy-enforcement scan in that order before the detailed capability sections

#### Scenario: New user needs detailed reference material
- **WHEN** a reviewer follows a README link for policy, output, integration, or detection details
- **THEN** the destination exists, leads to the relevant section, and retains the material information
  that was removed from the README

#### Scenario: Reviewer checks README length
- **WHEN** a reviewer counts the lines in the README
- **THEN** the total is no more than 180 and the quick start, core limits, capability summary, and
  documentation links remain present

#### Scenario: User follows integration instructions
- **WHEN** a reviewer inspects the Claude Code or Cursor instructions
- **THEN** numbered, imperative steps cover installation, the pre-addition scan, the accepted-flow
  waiver, and the SBOM-diff enforcement behavior

#### Scenario: Reader encounters a complex concept
- **WHEN** a reviewer locates the first use of residency, sovereignty, provenance, SBOM, or MCP in
  an included document
- **THEN** the document provides a plain-language explanation at that point or a direct link to an
  explanation in the same document

### Requirement: Clarity edits preserve meaning and consistent terminology

Clarity edits SHALL preserve all material capabilities, defaults, limitations, citations, and
safeguards. Current documentation SHALL use consistent terms for the same action or concept and
MUST NOT remove or weaken a limitation to make prose shorter.

#### Scenario: Reviewer compares old and new technical content

- **WHEN** a reviewer checks an edited file against its preservation checklist and current behavior
- **THEN** commands, defaults, exit codes, policy semantics, static-analysis limits, legal
  disclaimers, citations, and integration safeguards are marked verified with no material omission

#### Scenario: Reader moves between documentation surfaces

- **WHEN** a reviewer compares terminology in the README, capability, contributor, and integration
  documentation
- **THEN** core concepts and actions use the direct terms required by this specification, with no
  contradictory instructions

#### Scenario: Rewrite removes repeated detail

- **WHEN** repeated material is shortened or replaced with a link
- **THEN** the destination retains the material information and the link leads to the relevant
  current documentation

### Requirement: Documentation states activation and enforcement boundaries

Current documentation SHALL describe curated sovereignty overrides alongside provider defaults.
It SHALL state that sovereignty and provenance allow-list and unknown-handling checks require an
allow-list for the active data class, while `deny_models` applies independently. It SHALL
distinguish policy scans and waivers from the independent, severity-free SBOM comparison.

#### Scenario: Reader checks AWS Bedrock sovereignty

- **WHEN** a reader consults the sovereignty explanation
- **THEN** it describes the US-provider default and states that legally separated operations can
  override it, including AWS Bedrock China regions resolving to sovereignty `cn`

#### Scenario: Reader supplies only an optional block's unknown setting

- **WHEN** a policy contains a sovereignty or provenance block without an allow-list for the active
  data class
- **THEN** the documentation makes clear that the corresponding allow-list and unknown-handling
  check is not active

#### Scenario: Reader accepts a flow recorded in an SBOM

- **WHEN** a reader compares inline waivers with SBOM `diff` behavior
- **THEN** the documentation explains that `diff` ignores policy allow-lists and waivers and that
  accepting an added non-`local` pair requires reviewing and updating the baseline

