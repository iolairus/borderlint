# Tasks: streamline-readme

## 1. Correct the current scope

- [x] 1.1 Verify home-location acceptance, legal-context mappings, and the preservation inventory against current code, specifications, CLI help, and tests; record any necessary inventory correction in `design.md` (design D1, D6; spec: current capabilities)
- [x] 1.2 Replace the stale Hong Kong/GBA-only positioning in `CAPABILITIES.md` and `openspec/config.yaml`, including the purpose, non-goals, primary users, and project context, while preserving the curated legal-context list and unmapped-home limitation (design D1; spec: current capabilities)

## 2. Move detailed guidance into the user guide

- [x] 2.1 Create `docs/user-guide.md` with navigation and move scan options, the three policy dimensions, policy activation rules, and home-location/legal-reference detail into it (design D3, D5; specs: current capabilities, reader tasks)
- [x] 2.2 Move CI, pre-commit, coding-agent, MCP, agent-tool, and observability instructions into the user guide, preserving installation paths, evidence redaction, independent SBOM comparison, and all detection limits (design D3, D5; spec: reader tasks)
- [x] 2.3 Move output-format details, evidence-pack contents, badge and Suricata guidance, internal-endpoint configuration, and the runnable GBA example into the user guide; update paths and links for the new directory (design D3, D5; spec: reader tasks)

## 3. Rebuild the README and consolidate maintainer material

- [x] 3.1 Rewrite `README.md` to at most 180 lines with the corrected scope, four-command quick start, concise three-check explanation, minimal policy and GitHub Actions examples, capability summary, core limits, and direct guide links (design D1, D2, D5; specs: current capabilities, reader tasks)
- [x] 3.2 Merge KB freshness, OpenSpec development, `opsx-init.sh`, and the AI-assistance record into `CONTRIBUTING.md` without duplicating existing curation instructions or changing maintainer procedures (design D4, D5)
- [x] 3.3 Remove superseded README sections and duplicated detail; check terminology, provider counts, release pins, and every local link across the changed documents (design D2–D5; spec: clarity edits preserve meaning)

## 4. Add regression checks and verify

- [x] 4.1 Add focused tests for current home-location scope wording, the 180-line README limit, quick-start command order, required README links, and local Markdown link targets (design D6; specs: current capabilities, reader tasks)
- [x] 4.2 Compare the final documents with every item in the design preservation inventory; run documented command examples where feasible and confirm no material command, default, limitation, citation, or safeguard was lost (design D6; spec: clarity edits preserve meaning)
- [x] 4.3 Run the full pytest suite, build the package, run `git diff --check`, run `openspec validate streamline-readme --strict`, and review the final diff for documentation-only changes (design D6)
