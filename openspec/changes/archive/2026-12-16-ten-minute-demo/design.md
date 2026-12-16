# Design: ten-minute-demo

## Context

The product already provides the underlying scanner, Action, explanations, HKMA/MAS profiles, SARIF, Claude Code integration, MCP detection, and evidence/HTML reports. The missing value is an end-to-end demonstration that combines them and leaves the user with artifacts to share.

The Action currently writes only to standard output, so a consuming workflow cannot directly pass its SARIF to GitHub's upload action. The bundled regulator profiles cover only HKMA and MAS. No concise control map or committed set of risk-review reports exists.

## Goals / Non-Goals

**Goals:**

- Demonstrate real findings, remediation, policy enforcement, MCP detection, and report generation with one command.
- Let users select HKMA, MAS, PCPD, or OAIC starter policies.
- Provide copyable SARIF pull-request annotations without weakening CI failure behaviour.
- Produce credible reports and a short, sourced control map for risk review.
- Reuse existing interfaces and sample code wherever possible.

**Non-Goals:**

- No new scanner or policy-engine behaviour, compliance certification, or runtime legal updates.
- No new demo subcommand in the CLI, Python package, or service.
- No fabricated findings or screenshots in place of executable output.

## Decisions

- **D1 — Reuse and slightly extend the GBA sample.** Use `examples/gba-resident-app/` for model-provider, regional-endpoint, policy, and legal-context findings. Add a `.mcp.json` containing the known GitHub stdio MCP package, with no credential, so the same scan demonstrates an external MCP destination. Alternative: create another sample application; rejected because it would duplicate fixtures and policies.

- **D2 — Add a small shell runner, not a product command.** Add `examples/ten-minute-demo/run.sh <output-dir>`. It calls `python3 -m borderlint` (configurable with `PYTHON`) and performs:
  1. An inventory scan with `--explain`.
  2. Non-interactive `init` with a selected profile, creating a starter policy in the output directory.
  3. A policy-enforcement scan with `--explain`, using the sample's reviewed Hong Kong policy to show a violation and remediation.
  4. SARIF, evidence, and HTML generation from the same sample and policy.

  `PROFILE` and `DEMO_HOME` select `hkma`/`hk` (default), `mas`/`sg`, `pcpd`/`hk`, or `oaic`/`au`. The runner creates the output directory but never clears it. It expects exit 1 from policy-enforcement text and SARIF scans, requires zero from inventory, init, evidence, and HTML, and exits non-zero on any unexpected result. `SOURCE_DATE_EPOCH=0` keeps timestamps stable. Alternative: add `borderlint demo`; rejected because adoption tooling does not belong in the small CLI.

- **D3 — Make Action file output generic and backwards-compatible.** Add optional `output` to `action.yml`. When set, pipe the existing report through `tee` under `set -o pipefail`, preserving console output, the exact report bytes, and the scanner's exit status. When omitted, retain the current command path. The workflow supplies the parent directory. Alternative: add a SARIF-only input or GitHub API annotation logic; rejected because generic output also supports evidence/HTML and SARIF already has a standard consumer.

- **D4 — Upload SARIF in a separate, always-run workflow step.** Add `examples/ten-minute-demo/github-actions-sarif.yml` with `contents: read` and `security-events: write`, the borderlint Action using `format: sarif` and `output: borderlint.sarif`, then `github/codeql-action/upload-sarif@v3` under `if: always()`. The original failed step still fails the job after a successful upload. Document that forked pull requests may lack SARIF-upload permission and must not silently disable policy enforcement. Add an Action smoke check that runs the local Action, checks the SARIF file, and exercises console/output behaviour without uploading this repository's demo alerts. Alternative: use `continue-on-error` on the scan; rejected because it removes CI enforcement.

- **D5 — Curate two additional APAC profiles from primary sources.** Add `pcpd` with seat `hk` and `oaic` with seat `au`. Use the PCPD's official cross-border/model-contractual-clauses guidance and the OAIC's current APP 8 chapter. Start all three built-in classes with only the home jurisdiction; notes must say these are conservative product choices, not onshore mandates. Record retrieval/review dates and advance the profile file's `updated` date. No runtime fetch or automatic defaults. Alternative: add more profiles at once; rejected until each has equivalent primary-source review.

- **D6 — Commit real, shareable reports and a reading guide.** Generate `inventory.txt`, `starter-policy.json`, `policy-report.txt`, `report.sarif`, `evidence.md`, and `report.html` under `examples/ten-minute-demo/reports/` by running the demo runner. The demo README explains what engineers and risk reviewers should inspect and links to the full HTML/evidence files. Tests check regenerated output structure and key findings rather than exact audit metadata. Alternative: hand-write sample reports; rejected because they would drift from actual output.

- **D7 — Keep the control map short and evidentiary.** Add `docs/control-mapping.md` with rows for flow inventory, residency policy, sovereignty/provenance review, remediation and waivers, CI enforcement, provider practices, and audit evidence. Map each to specific sections or themes in the cited HKMA, MAS, PCPD, and OAIC guidance. State what static analysis cannot establish and that the map supports review rather than proving compliance. Include retrieval dates and primary links. Alternative: map to many frameworks or use generic control names; rejected because unverified breadth would reduce credibility.

- **D8 — Make the demo discoverable without bloating the README.** Add one prominent README link and integrate the demo, profile choices, PR annotations, Claude Code setup, and control map into `docs/user-guide.md` and `CAPABILITIES.md`. Keep the README within its 180-line contract. Verify local links and all four profile workflows.

- **D9 — Coordinate the Action input with a minor release.** Set package metadata and current examples to `v1.20.0`, including the SARIF recipe, and regenerate example reports with that version. Publish the tag before directing consumers to the new workflow. Alternative: pin the old `v1.19.7` or use an unpinned branch; rejected because the former lacks `output` and the latter is not a stable, reviewed release reference.

## Risks / Trade-offs

- [A demo could hide a real failure while expecting a violation] → accept exit 1 only for the two enforcement commands and fail immediately for every other unexpected status.
- [`tee` could mask the scanner's exit code] → enable `pipefail` and test both clean and violating Action scans.
- [SARIF upload could turn a failed scan into a successful job] → keep the scan step unignored, use `if: always()` only on upload, and test the workflow logic.
- [Example reports could drift or expose real data] → use only the bundled synthetic fixture, generate reports through the CLI, and check content on regeneration.
- [Policy packs or control mappings could imply legal approval] → use primary citations, conservative editable defaults, retrieval dates, and explicit non-compliance/non-localisation language.
- [An MCP fixture could look like a usable credential-bearing configuration] → include only the package command and no tokens or environment secrets.

## Migration Plan

Existing CLI and Action callers need no changes; omitting `output` preserves current behaviour. Users opt into the demo, new profiles, and SARIF workflow. Rollback removes the demo and profiles and restores the previous Action wrapper without affecting stored policies or report formats.

## Open Questions

None. The demo uses the existing GBA fixture, two additional profiles are PCPD and OAIC, and PR annotations use GitHub's standard SARIF upload action rather than a custom API integration.
