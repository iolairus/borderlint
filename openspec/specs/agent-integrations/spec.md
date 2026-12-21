# agent-integrations Specification

## Purpose
Guidance for installing and using Borderlint from AI coding agents, including pre-edit and post-edit
scans and the enforcement backstop.
## Requirements
### Requirement: Agent snippets instruct a pre-addition scan

The project SHALL ship Claude Code and Cursor snippets requiring a baseline scan before adding AI
SDK imports, endpoints, or model identifiers, using the project policy or inventory mode; a
post-edit scan before committing; and reporting of new non-`local` or `unknown` flows.

#### Scenario: Claude Code snippet content

- **WHEN** the Claude Code rules fragment is installed in a project
- **THEN** it instructs the agent to run a baseline scan against the project policy or in inventory
  mode, scan again after the AI change before committing, and report new non-local or unknown flows

#### Scenario: Cursor snippet content

- **WHEN** the Cursor rules file is installed in a project
- **THEN** it instructs the agent with the same baseline and post-edit scan content as the Claude
  Code fragment, adapted to the tool's format

### Requirement: Snippets reference the enforcement backstop

Each shipped snippet SHALL distinguish the pre-commit hook's configured policy scan from the
independent SBOM `diff` check. It SHALL explain that justified inline waivers apply to policy
findings, while SBOM `diff` exits 1 for every added non-`local` provider/jurisdiction pair without
consulting policy allow-lists or waivers. Accepting such a pair SHALL require review and update of
the SBOM baseline.

#### Scenario: Backstop referenced

- **WHEN** any shipped snippet is read
- **THEN** it names the configured pre-commit policy scan, the justified inline waiver syntax, the
  independent SBOM `diff` behavior, and baseline review and update as the acceptance path for an
  added non-`local` pair

### Requirement: Documented installation

The README SHALL document each snippet installation. Claude Code's primary path SHALL be
`/plugin marketplace add iolairus/borderlint` then `/plugin install borderlint@borderlint`, with
canonical SKILL.md placement and the `claude-code.md` fragment for `CLAUDE.md`/`AGENTS.md` as
fallbacks. Cursor installation SHALL remain manual rules-file placement.

#### Scenario: Installation documented
- **WHEN** a user reads the README's agentic-coding section
- **THEN** it states the plugin marketplace commands as the primary Claude Code install, the manual SKILL.md placement and the CLAUDE.md/AGENTS.md rules-fragment append as fallbacks, and where the Cursor rules file goes

