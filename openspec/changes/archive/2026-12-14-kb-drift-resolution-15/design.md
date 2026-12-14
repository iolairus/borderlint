# Design: kb-drift-resolution-15

## Context

Issue #39 carries the 2026-12-07 wave-14 report. A fresh 2026-12-14 run reports two actionable
IDs in two families: `perplexity_orchestrator/amazon/ergo-1.0` and
`opencode_go/subq-savant-1.4-free`. Provider, sovereignty, KB-staleness, SDK, and
data-practice-staleness sections are empty. Acknowledged residue is 829 IDs and the standing
data-practice backlog is 119.

Amazon Ergo was mapped for Bedrock in wave 14 as `amazon.ergo-`, but Perplexity's namespace uses
`amazon/ergo-1.0`. SubQ Savant is a different, first-party Subquadratic family available directly
and through OpenCode's free route. Both need model-developer mappings, not new hosting providers.

Sources checked:

- Perplexity Orchestrator catalog: https://docs.perplexity.ai/docs/orchestrator/models
- Amazon Ergo announcement: https://www.aboutamazon.com/amazon-ergo
- OpenCode model catalog and free-route documentation: https://opencode.ai/docs/console/models
- SubQ Savant announcement: https://subq.ai/introducing-subq-savant
- SubQ model IDs and ownership: https://docs.subq.ai/endpoints/models-api/
- Subquadratic legal entity: https://subq.ai/terms-of-use

## Goals / Non-Goals

**Goals:**

- Clear both actionable model-family items with direct and LiteLLM-qualified coverage.
- Retain the existing Bedrock Ergo result and conservative handling of unrelated models.
- Use source-backed developers and blocs with no runtime behavior or dependency changes.

**Non-Goals:**

- No provider, endpoint, SDK, matcher, data-practice, or residue changes.
- No generic stems, provider defaults, or assignments for other SubQ families.
- No release in this OpenSpec change.

## Decisions

- **D1 — Resolve the Orchestrator Amazon namespace.** Add `amazon/ergo-` → Amazon/`us`. Perplexity
  documents `amazon/ergo-1.0` as its direct Orchestrator model ID, and Amazon identifies Ergo as its
  own open-weights model. The pattern resolves direct references and the full upstream ID through
  the drift check's suffix walk. Keep `amazon.ergo-` unchanged for Bedrock. Do not add bare `ergo-`.

  Alternative: add only `perplexity_orchestrator/amazon/ergo-`; rejected because a direct API literal
  `amazon/ergo-1.0` would remain unknown. Alternative: reuse `amazon.ergo-`; rejected because the
  slash and dot namespaces are distinct and the matcher does not normalize them.

- **D2 — Resolve SubQ Savant as a first-party US family.** Add `subq-savant-` → Subquadratic/`us`.
  Subquadratic introduces Savant as its own model, its Models API reports `owned_by:
  subquadratic`, and its terms identify Subquadratic Inc. as a Delaware corporation. The pattern
  covers direct `subq-savant-1.4`, OpenCode Go's `opencode_go/subq-savant-1.4-free` through the
  suffix walk, and later Savant versions. The `-free` suffix is a hosting/pricing variant, not a
  separate weights family. Add no OpenCode Go provider default.

  Alternative: add `subq-`; rejected because this wave did not review every SubQ family and the
  broader stem is unnecessary. Alternative: acknowledge the free route as residue; rejected because
  primary sources establish the underlying model and developer.

- **D3 — Pin both routes and their boundaries.** Test both current upstream IDs, direct API forms,
  later Savant versions, unchanged Bedrock Ergo profiles, and near-misses `ergo-1.0`, `amazon/ergo`,
  `subq-savant`, and `subq-snap-1.3`. Assert that no bare generic patterns, new provider defaults,
  or residue entries are introduced. Advance only `provenance.updated` to 2026-12-14. Provider count,
  sovereignty, residue count, and the data-practice backlog remain unchanged.

  Run JSON/load checks, focused and full pytest suites, strict change and all-spec validation,
  `git diff --check`, real CLI scans, and a final live drift run. Expect zero actionable providers,
  model families, sovereignty gaps, stale KBs, SDK gaps, and stale data-practice entries; 829
  acknowledged residue IDs and 119 standing data-practice gaps remain.

## Risks / Trade-offs

- [A route-only mapping could leave direct API references unknown] → map the documented
  `amazon/ergo-` API form and test both direct and fully qualified references.
- [A broad SubQ mapping would claim unreviewed families] → anchor to `subq-savant-` and test that
  Snap remains unknown.
- [Upstream may change during implementation] → pin the reviewed IDs and repeat the live check;
  update the spec before reconciling any newly reviewed item.

## Migration Plan

No migration is required. The two model routes gain provenance after upgrading. Roll back by
reverting the change if primary sources establish different facts.

## Open Questions

None. Both developers and their US assignments are supported by the cited primary sources.
