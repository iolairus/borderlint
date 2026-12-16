# Proposal: ten-minute-demo

## Why

borderlint already has the CLI, Action, explanations, profiles, SARIF, MCP support, and evidence exports, but users must assemble them from several guides. A runnable, opinionated demo would show concrete value in ten minutes and produce evidence that engineers can send to risk teams.

## What Changes

- Add a one-command demo that runs real inventory, profile-seeded policy, policy-enforcement, remediation, MCP, SARIF, evidence, and HTML workflows against a bundled sample application.
- Add selectable HKMA, MAS, Hong Kong PCPD, and Australia OAIC starter profiles to the demo. Curate PCPD and OAIC profiles from primary guidance with conservative, operator-editable home-only defaults and explicit non-localisation notes.
- Add an optional report-file input to the GitHub Action while preserving console output and scan exit codes. Supply a pull-request workflow that uploads SARIF to GitHub code scanning for annotations and still fails on violations.
- Generate example text, SARIF, evidence, and HTML reports from the sample, with a short reading guide for engineers and risk reviewers.
- Add a concise control-mapping document that links existing borderlint controls and evidence to cited HKMA, MAS, PCPD, and OAIC guidance without claiming certification or legal compliance.
- Link the demo, reports, control mapping, Claude Code setup, and MCP results from the README and user guide. Add end-to-end regression checks.

## Capabilities

### New Capabilities

- `ten-minute-demo`: a runnable adoption path, real shareable reports, and a cited control map that demonstrate existing value without fabricated output.

### Modified Capabilities

- `ci-integration`: optional Action report files and a SARIF pull-request annotation workflow that preserves CI enforcement.
- `regulator-profiles`: additional cited PCPD and OAIC starter profiles with conservative, editable defaults.

## Impact

- Add demo runner, documentation, workflow, and generated examples under `examples/ten-minute-demo/`; reuse the existing GBA sample where practical.
- Update `action.yml`, `borderlint/data/regulator_profiles.json`, README/user documentation, capability status, and existing tests.
- Coordinate the new Action input and version-pinned examples with the minor `v1.20.0` package release.
- No scanner, policy-engine, report-schema, or runtime dependency changes.

## Non-goals

- No new AI-provider detection, runtime traffic inspection, or payload classification.
- No claim that a profile, control map, or report proves legal or regulatory compliance.
- No automatic jurisdiction decisions, runtime profile downloads, or new third-party Python dependencies.
- No replacement of the existing quick start, Action defaults, Claude Code plugin, or MCP scanner.
