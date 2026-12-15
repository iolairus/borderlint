## MODIFIED Requirements

### Requirement: Product documentation describes current capabilities

README and other current product documentation SHALL provide accurate commands and feature claims
for the shipped detection languages, flow categories, policy dimensions, output formats, and CI
integrations. Documentation MUST NOT present an unsupported command or omit a limitation whose
absence would materially mislead a user.

Documentation SHALL distinguish residency-policy coverage from legal-context coverage. It SHALL
state that any well-formed country code can be declared as a home location and used in residency
allow-lists. It SHALL list the home locations with curated legal context and SHALL state that other
well-formed home locations add no derived legal context. It MUST NOT describe residency policies as
limited to Hong Kong, the GBA, APAC, or EMEA.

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

### Requirement: Documentation is structured around reader tasks

The README SHALL place its quick start before detailed capability and reference sections. The quick
start SHALL show, in order, installation, an inventory scan, policy creation, and a policy-enforcement
scan, and SHALL explain the resulting CI behavior. Ordered installation and contribution procedures
SHALL use numbered steps with imperative verbs. Each current document SHALL explain residency,
sovereignty, provenance, software bill of materials (SBOM), and Model Context Protocol (MCP) at its
first use of those concepts, or link directly to that explanation in the same document.

The README SHALL contain no more than 180 lines and SHALL act as an entry point to detailed user,
capability, and contributor documentation. Detailed reference material removed from the README
SHALL remain available through direct links to the relevant destination section.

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
