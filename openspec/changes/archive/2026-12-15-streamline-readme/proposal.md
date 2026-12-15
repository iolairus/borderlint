# Proposal: streamline-readme

## Why

The README says support is strongest for Hong Kong and the GBA, which no longer describes the product: residency policies accept country codes worldwide, while legal context has a separate, narrower home-location list. At 550 lines, the README also hides the quick start among detailed reference and maintainer material.

## What Changes

- Replace the stale positioning in the README and `CAPABILITIES.md` with the current distinction: worldwide residency policies are supported; listed home locations add legal context, and other home locations receive no derived legal context.
- Reduce the README to at most 180 lines: product overview, quick start, a concise three-check explanation, a minimal policy and CI example, capability summary, scope and limits, documentation links, and licence.
- Move detailed scan options, policy rules, legal references, MCP and agent tools, observability, output formats, and internal endpoints into a new `docs/user-guide.md`, preserving technical detail and adding direct section links.
- Consolidate knowledge-base maintenance and development material in `CONTRIBUTING.md`; retain the AI-assistance record there without duplicating it in the README.
- Update the current project context in `openspec/config.yaml` so future changes do not inherit the stale scope claim.
- Add documentation regression checks for the scope wording, README length, quick-start order, and local links. Change no runtime behaviour.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `documentation-accuracy`: distinguish general residency-policy support from legal-context coverage, keep the README concise, and preserve discoverability when reference material moves.

## Impact

- Rewrite `README.md` and correct current scope statements in `CAPABILITIES.md` and `openspec/config.yaml`.
- Add `docs/user-guide.md`; consolidate maintainer material in `CONTRIBUTING.md`.
- Add focused documentation checks to the existing test suite.
- No scanner, policy, knowledge-base, report, CLI, dependency, or release-version changes.

## Non-goals

- No expansion of home-location legal coverage or change to jurisdiction resolution.
- No rewrite of historical OpenSpec changes or backlog records.
- No documentation website, new prose-linting dependency, or removal of material limitations and safeguards.
- No feature work or release as part of this change.
