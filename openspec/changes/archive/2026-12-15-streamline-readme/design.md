# Design: streamline-readme

## Context

The README grew to 550 lines as features were added. It now contains the complete user manual, CI recipes, integration instructions, capability status, maintainer procedures, and project history. This makes the quick start harder to find and duplicates material that belongs in focused guides.

The opening scope claim is also stale. `policy.py` accepts any well-formed two-letter `home_location`; `report.py` adds legal context only when that location exists in the bundled regime map. The existing `br` test confirms that an unmapped home location works without home-derived context. Residency allow-lists likewise accept country codes beyond the curated legal-context locations.

`CAPABILITIES.md` and `openspec/config.yaml` repeat the older Hong Kong/GBA-only positioning. Historical archives remain unchanged.

## Goals / Non-Goals

**Goals:**

- Describe worldwide policy support separately from curated legal-context coverage.
- Make the README a concise entry point of at most 180 lines.
- Preserve detailed user guidance in one discoverable guide and maintainer material in the contributor guide.
- Remove duplication and prevent the corrected scope claim from regressing.

**Non-Goals:**

- No product behaviour, legal coverage, knowledge-base, CLI, or dependency changes.
- No historical rewrite, documentation site, or arbitrary readability score.
- No loss of material commands, limitations, citations, or safeguards.

## Decisions

- **D1 — Replace the claim with the actual two-layer model.** Use this meaning in the README introduction and capability guide:
  > You can declare any well-formed country code as your home location and use country codes in residency allow-lists. Curated legal context is available for Hong Kong, Macao, Mainland China and the Mainland GBA cities, Japan, Korea, Singapore, Australia, the UK, the EU, and Malaysia. Other home locations still work but add no derived legal context.

  Keep `CN-GBA`, `GBA`, and the `uk`/`gb` alias in the detailed guide. Update the capability guide's purpose, non-goals, and primary users so they no longer call arbitrary home jurisdictions out of scope. Alternative: say only that support is “global”; rejected because legal context and evidence annexes are not global.

- **D2 — Make the README an entry point, not a second manual.** Limit it to 180 lines with this order: badges and overview; quick start and violation example; concise three-check explanation; minimal policy example; GitHub Actions example; capability summary; scope and limits; documentation links; licence. Keep the four-command quick-start order and exit-code explanation required by the current specification. Link to detailed sections instead of repeating their content. Alternative: impose only a subjective “shorter” goal; rejected because it would not verify the user's request.

- **D3 — Create one canonical user guide.** Add `docs/user-guide.md` with a linked table of contents and these sections:
  1. Scan commands and options.
  2. Residency, sovereignty, and provenance policies.
  3. Home locations and legal references.
  4. CI, pre-commit, and coding-agent integrations.
  5. MCP servers and explicit agent-tool endpoints.
  6. Langfuse and LangSmith observability detection.
  7. Output formats, evidence packs, badges, and Suricata rules.
  8. Internal endpoints and the runnable GBA example.

  Move the README's detailed material there, updating relative links and commands for the new directory. Preserve all current defaults, activation conditions, deny and waiver behaviour, host mappings, output exit codes, limitations, and citations. Alternative: split each topic into a separate file; rejected because it would add navigation overhead without reducing the total documentation.

- **D4 — Put maintainer material with contribution instructions.** Merge knowledge-base freshness details into `CONTRIBUTING.md`'s existing drift-check section. Move the OpenSpec development note, `opsx-init.sh` usage, and AI-assistance table there under a clearly labelled project-development section. The README links to `CONTRIBUTING.md`; it does not duplicate these sections. Alternative: create another maintainer guide; rejected because `CONTRIBUTING.md` already owns these workflows.

- **D5 — Keep each detail in one canonical place.** The README retains summaries and direct links, `docs/user-guide.md` owns user-facing reference detail, `CAPABILITIES.md` owns capability IDs/status and jurisdiction-model detail, and `CONTRIBUTING.md` owns curation and development procedures. Where two guides need the same rule, use a short summary plus a link rather than maintaining two full explanations. Alternative: copy sections into the new guide while leaving them in the README; rejected because that would not shorten the README and would create drift.

- **D6 — Verify claims and navigation with focused checks.** Add tests to the existing suite for the corrected scope wording, the 180-line README limit, quick-start command order, and local Markdown link targets. Check moved content against a preservation inventory covering every README section. Run the full test suite, package build, strict OpenSpec validation, and `git diff --check`. Alternative: test exact full-document text; rejected because it would make harmless editorial changes fail.

### Preservation inventory

- **Quick start and reports:** installation, inventory, `init`, policy scan, violation example, policy exit codes, export exit-zero behaviour, and all nine formats.
- **Policy:** deny by default, `local`, `unknown`, aliases, provider/model denies, `fail_on`, waivers, sovereignty and provenance activation, `deny_models`, and the provenance URL limitation.
- **Legal context:** every supported curated home location, unmapped-home behaviour, legal references, advisory status, and static-analysis limits.
- **Detection and integrations:** languages, MCP config paths, agent-tool keys and evidence redaction, observability SDKs/keys/hosts, CI recipes, pre-commit scope, plugin installation, and independent SBOM comparison.
- **Reference material:** 145-provider count and KB website, internal-endpoint precedence and examples, capability table, future work, curation rules, release pins, development commands, AI-assistance attributions, and licence.

## Risks / Trade-offs

- [Moving detail could strand readers or break links] → link from each relevant README summary to a specific guide heading and test local targets.
- [A shorter README could omit a material limitation] → retain the core limits in the README and check the full preservation inventory before implementation is accepted.
- [The guide could become a second duplicated manual] → move rather than copy detailed sections and assign each topic one canonical owner.
- [A line limit could encourage dense prose] → treat 180 lines as a maximum, not a target; keep short sentences and remove repetition rather than compressing paragraphs.

## Migration Plan

This is documentation-only. No user migration is needed. Move sections in reviewable groups, verify links and preservation after each group, and revert individual edits if a claim becomes inaccurate. Historical documents and released behaviour remain untouched.

## Open Questions

None. The implementation will use one new user guide and the existing contributor guide rather than adding a documentation site or several small topic files.
