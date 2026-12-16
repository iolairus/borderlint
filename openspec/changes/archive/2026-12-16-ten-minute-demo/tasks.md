# Tasks: ten-minute-demo

## 1. Curate the APAC starter profiles

- [x] 1.1 Read the current primary PCPD cross-border/model-clause guidance and OAIC APP 8 guidance; record exact citations, retrieval dates, and the limits relevant to conservative defaults and the control map (design D5, D7; specs: APAC profiles, control mapping)
- [x] 1.2 Add `pcpd` and `oaic` to `regulator_profiles.json` with home-only defaults, non-localisation notes, and current review metadata; add schema, provenance, and init regression tests for both profiles (design D5; spec: APAC profiles)

## 2. Build the runnable demo

- [x] 2.1 Add a credential-free GitHub MCP stdio configuration to the existing GBA sample and verify its `mcp_server` finding without changing unrelated fixture behaviour (design D1; spec: adoption workflow)
- [x] 2.2 Add `examples/ten-minute-demo/run.sh` to execute real inventory, profile-seeded init, policy enforcement with explanations, SARIF, evidence, and HTML commands into a caller-selected directory; support all four profile/home pairs and accept only the documented violation statuses (design D2; specs: runnable demo, adoption workflow)
- [x] 2.3 Write the demo README with an ordered ten-minute path, profile choices, expected findings, Claude Code setup, MCP interpretation, and an engineer/risk-reviewer reading guide (design D2, D6; specs: adoption workflow, shareable reports, discoverability)

## 3. Add Action output and pull-request annotations

- [x] 3.1 Add optional `output` to `action.yml` using exit-safe console/file handling, preserving existing callers and supporting every report format (design D3; spec: Action report-file output)
- [x] 3.2 Add the SARIF pull-request workflow with least permissions and an always-run standard upload step; document fork restrictions without weakening the failed scan result (design D4; spec: pull-request SARIF annotations)
- [x] 3.3 Add Action smoke and regression coverage for clean/violating scans, console output, report files, exit codes, and workflow enforcement/permission safeguards (design D3, D4; specs: Action output, SARIF annotations)

## 4. Produce risk-review artifacts

- [x] 4.1 Run the demo to generate the committed text, starter-policy, SARIF, evidence, and HTML examples; validate their formats and demonstrated findings without hand-editing report content (design D6; spec: shareable reports)
- [x] 4.2 Write `docs/control-mapping.md` with concise, primary-cited HKMA, MAS, PCPD, and OAIC mappings, explicit static-evidence limits, and no compliance claim (design D7; spec: control mapping)
- [x] 4.3 Link the demo, reports, SARIF workflow, profiles, Claude Code integration, and control map from the README, user guide, and capability map while keeping the README within 180 lines (design D8; spec: discoverability)

## 5. Verify the complete experience

- [x] 5.1 Run the demo end to end for all four profile choices; validate every generated report, MCP finding, remediation message, policy provenance, expected violation, and unexpected-error handling (design D1–D6; specs: runnable demo, adoption workflow, profiles)
- [x] 5.2 Verify local Action output and exit behaviour and inspect the pull-request recipe for SARIF upload, permissions, always-run upload, job failure, and fork guidance; check all documentation links (design D3, D4, D8)
- [x] 5.3 Run the full pytest suite, build the package, run `git diff --check`, run `openspec validate ten-minute-demo --strict`, and review the final diff for scope and generated-artifact fidelity (design D2–D8)

## 6. Correct independent-review findings

- [x] 6.1 Return non-zero when an expected violation scan exits zero; add a regression test where inventory and init succeed before the unexpected enforcement result (design D2; spec: unexpected demo errors)
- [x] 6.2 Coordinate the SARIF recipe and current examples with the `v1.20.0` package/Action version, regenerate reports, and record the release requirement (design D9; spec: Action output and SARIF annotations)
- [x] 6.3 Re-run the review reproductions, full pytest suite, package build, report regeneration comparison, strict OpenSpec validation, and `git diff --check` (design D2, D9)
