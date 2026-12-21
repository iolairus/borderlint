# regulator-profiles Specification

## Purpose
Cited regulator-aligned starter policy profiles and home-location defaults.
## Requirements
### Requirement: Bundled cited profiles

Each bundled profile SHALL record supported seats, regulator, cited guidance, classification
allow-lists, optional notes, and ISO `reviewed` date. Tokens SHALL be validated at load time, and
top-level `updated` SHALL support staleness checks.

#### Scenario: A complete profile loads
- **WHEN** the bundled profiles are loaded and one carries seat, regulator, citation, defaults, and review date
- **THEN** the profile is exposed by id with all fields intact

#### Scenario: An invalid profile fails loudly
- **WHEN** a profile references a jurisdiction token outside the recognised vocabulary or lacks a citation or review date
- **THEN** loading raises an error naming the profile id and the offending field

### Requirement: Profile-seeded init walk
When `--profile <id>` is supplied to `init`, the wizard SHALL pre-seed each handled
classification's allow-list with that profile's defaults: seeded jurisdictions are offered
in the walk with keep as the default answer, so each is present unless the operator
explicitly drops it; jurisdictions observed in the scan but absent from the profile SHALL
still be offered with the usual drop-by-default prompt. Supplying an unknown profile id
SHALL exit non-zero with an error listing the available ids.

#### Scenario: Seeded jurisdiction offered with keep as default
- **WHEN** init runs with a profile whose customer-pii defaults include `sg` and no `sg` flow is observed
- **THEN** `sg` is offered for customer-pii with keep as the default and lands in the allow-list unless dropped

#### Scenario: Observed jurisdiction still offered
- **WHEN** init runs with a profile and the scan observes a jurisdiction absent from the profile defaults
- **THEN** that jurisdiction is offered in the walk for each handled class

#### Scenario: Unknown profile rejected
- **WHEN** init runs with `--profile mas` and no such profile is bundled
- **THEN** borderlint exits non-zero and lists the available profile ids

### Requirement: Profile provenance rendering
The wizard SHALL state the profile's regulator, guidance citation, and retrieval date when a
profile is active, and the emitted policy file SHALL carry that provenance as comment lines;
the JSON keys of the emitted policy SHALL remain exactly those of the unprofiled path so the
file loads via the existing policy loader.

#### Scenario: Provenance shown during init
- **WHEN** init runs with the hkma profile
- **THEN** the output names the regulator and cites its guidance with retrieval date

#### Scenario: Emitted file stays loadable
- **WHEN** init writes a policy under a profile
- **THEN** the file loads via the existing policy loader and its JSON keys match the unprofiled shape

### Requirement: Human-curated profiles only
Profiles SHALL be populated exclusively by human curation via pull request; each profile's
defaults MUST cite the regulator guidance it derives from, and the system SHALL NOT fetch or
update profiles from regulator websites at runtime.

#### Scenario: No runtime fetching
- **WHEN** any borderlint command runs
- **THEN** no network request is made to resolve or refresh profiles

### Requirement: Advisory framing of profiles
Profile-seeded policies SHALL be presented as conservative starting points derived from the
cited guidance as of its retrieval date — not legal advice and not a determination of filing
sufficiency; the disclaimer SHALL appear in the wizard output whenever a profile is active.

#### Scenario: Disclaimer accompanies seeded walk
- **WHEN** init runs with any profile
- **THEN** the output states the seed is a starting point from the cited guidance, not legal advice

### Requirement: HKMA profile follows current superseding guidance

HKMA SHALL cite the 15 October 2026 responsible-AI guidance, not the superseded 2019 High-level
Principles, and start every class with only `hk`. It SHALL remove the former GBA seed and rationale.
Notes SHALL describe conservative editable policy, not localisation mandates, obsolete Sandbox
reasoning, or Korean PIPC naming.

#### Scenario: HKMA seeds only Hong Kong after review
- **WHEN** init uses the `hkma` profile for non-PII, employee-PII, or customer-PII data
- **THEN** each class starts with only `hk` unless the operator deliberately adds destinations

#### Scenario: Current guidance and limits are visible
- **WHEN** the HKMA profile is loaded or rendered
- **THEN** it cites the 2026 ART guidance and explains that the guidance does not itself mandate
  onshore processing

### Requirement: MAS profile records guidance transition without changing seeds

The MAS profile SHALL retain its 5 December 2024 information-paper citation and Singapore-only
defaults while noting the final AI Risk Management Guidelines issued 7 October 2026, effective
7 October 2027, with Sections 5–6 to be met by 7 October 2028. Notes SHALL describe the seeds as
product policy and SHALL NOT assert an onshore-only regulatory requirement or imply that the future
Guidelines are already effective.

#### Scenario: MAS defaults remain stable during transition
- **WHEN** init uses the `mas` profile
- **THEN** all handled classes still start with only `sg`, and the provenance note identifies both
  the current 2024 paper and the 2026 Guidelines' future dates

### Requirement: PCPD and OAIC APAC starter profiles

`pcpd` SHALL cite official Hong Kong cross-border or model-contractual-clauses guidance; `oaic`
SHALL cite current APP 8 cross-border disclosure guidance. `non-pii`, `employee-pii`, and
`customer-pii` SHALL start with only `hk` or `au`, respectively. Conservative, operator-editable
notes SHALL avoid onshore-mandate claims; both SHALL reuse existing schema, validation, provenance,
and disclaimers without fetching.

#### Scenario: Additional profiles load with valid provenance
- **WHEN** the bundled regulator profiles are loaded
- **THEN** `pcpd` and `oaic` expose the correct seats, primary citations, home-only defaults, and valid retrieval/review dates

#### Scenario: User creates an OAIC-seeded policy
- **WHEN** init uses the `oaic` profile with home location `au`
- **THEN** each built-in data class starts with only `au`, the emitted policy records the OAIC citation, and the wizard retains its advisory disclaimer

#### Scenario: Reader interprets PCPD defaults
- **WHEN** the PCPD profile is rendered during init
- **THEN** its notes identify `hk` as a conservative starting choice rather than a regulatory localisation mandate

