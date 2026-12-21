# kb-freshness Specification

## Purpose
Scheduled upstream drift checks, coverage reporting, suppression, and knowledge-base review
freshness.
## Requirements
### Requirement: Scheduled coverage check

A scheduled report SHALL cover unsuppressed new providers, actionable and residue model IDs,
sovereignty gaps, and stale KBs. Empty sections SHALL be omitted; an empty report SHALL raise no
item; an existing open review item SHALL be updated rather than duplicated.

#### Scenario: A new upstream provider is surfaced
- **WHEN** the scheduled check runs and the upstream list contains a provider absent from the bundled knowledge base and not suppressed by the alias/ignore list
- **THEN** that provider is reported for review, with a prompt to assign endpoint host(s), a jurisdiction, and a sovereignty bloc by hand — or to record it as an alias or out-of-scope entry

#### Scenario: An uncovered model family is surfaced
- **WHEN** the scheduled check runs and an upstream model identifier is uncovered per the model provenance coverage check and not acknowledged as structural residue
- **THEN** its family is reported for review in the actionable provenance section

#### Scenario: No drift
- **WHEN** the scheduled check runs and every section of the freshness report is empty
- **THEN** no review item is raised

#### Scenario: A persistent condition does not duplicate the review item
- **WHEN** the scheduled check runs with a non-empty report and a review item from a previous run is still open
- **THEN** the open item is updated with the current report and no duplicate is raised

#### Scenario: An exact-key acknowledgment does not cover future variants
- **WHEN** the residue list acknowledges an identifier as an exact key and a new variant of it later appears uncovered
- **THEN** the new variant appears in the actionable family section

### Requirement: Deterministic coverage diff
Every freshness computation SHALL be a pure, offline function of the bundled knowledge bases,
supplied upstream data, a supplied curated suppression list, and a supplied reference date,
returning exactly the uncovered, incomplete, or stale items, with no network access.

#### Scenario: Uncovered providers computed from a fixture
- **WHEN** the provider diff runs against a fixed upstream list, the bundled knowledge base, and a fixed suppression list
- **THEN** it returns exactly the upstream providers absent from the bundled knowledge base and not suppressed, with no network access

#### Scenario: Provenance and sovereignty checks computed from fixtures
- **WHEN** the model coverage, sovereignty completeness, and staleness checks run against fixed inputs
- **THEN** each returns exactly the uncovered families, incomplete entries, or stale knowledge bases, with no network access

### Requirement: Human-assigned jurisdictions
The coverage check SHALL NOT auto-assign a jurisdiction, endpoint host, sovereignty bloc, or
provenance bloc to any discovered item; each emitted gap record carries none of these, leaving
every assignment for human curation.

#### Scenario: Emitted gap record has no jurisdiction or endpoint
- **WHEN** the check surfaces a new provider
- **THEN** the emitted gap record carries no jurisdiction, no endpoint host, and no sovereignty bloc

#### Scenario: Uncovered model families carry no bloc
- **WHEN** the check surfaces an uncovered model family
- **THEN** the emitted record carries no provenance bloc

### Requirement: Knowledge base provenance
The bundled knowledge base SHALL carry a last-reviewed date as an ISO-8601 (`YYYY-MM-DD`) value in a
top-level metadata field, exposed when the knowledge base is loaded.

#### Scenario: KB carries an ISO date
- **WHEN** the bundled knowledge base is loaded
- **THEN** its last-reviewed date is available as an ISO-8601 `YYYY-MM-DD` value

### Requirement: Refresh does not affect scans
The coverage check SHALL be dev/CI-only; the scanner and knowledge-base load path SHALL perform no
network access.

#### Scenario: The scan path makes no network request
- **WHEN** the knowledge base is loaded and a scan runs
- **THEN** no network request is made

### Requirement: Community contribution workflow

The project SHALL document how to contribute a provider to the bundled knowledge base, covering
the KB entry schema and the rule that jurisdictions are human-assigned via pull request. The
documentation MUST stay consistent with the existing "Human-assigned jurisdictions" requirement
(no auto-merge from an upstream feed).

#### Scenario: KB entry schema is documented
- **WHEN** a contributor consults the contribution guide
- **THEN** it documents each KB entry field (`id`, `name`, `category`, `sdks`, `npm`, `jvm`,
  `dotnet`, `endpoints`, `jurisdiction`, `region_scheme`, `endpoint_jurisdictions`), marks which
  are required versus optional, and lists the valid jurisdiction tokens (ccTLD/ISO codes plus
  `CN-GBA`, `GBA`, `local`, `unknown`)

#### Scenario: Jurisdictions stay human-assigned
- **WHEN** a new provider is contributed via pull request
- **THEN** the guide requires its jurisdiction to be assigned by a human reviewer, never
  auto-merged from the drift check's output

### Requirement: Model provenance coverage check

The check SHALL use scanner-equivalent suffix resolution, exclude ignored providers, and cover
speech providers with first-party defaults. Unresolved inference IDs SHALL remain actionable or
acknowledged residue. Actionable IDs SHALL aggregate by family with a count and example; the bounded
report SHALL disclose omitted family counts.

#### Scenario: A provider-qualified identifier counts as covered
- **WHEN** an upstream model identifier carries a provider-qualifying prefix and its remainder resolves via the provenance map
- **THEN** the identifier is not reported as uncovered

#### Scenario: An out-of-scope provider's identifiers are excluded
- **WHEN** an upstream model identifier belongs to a provider marked out-of-scope in the suppression list
- **THEN** the identifier does not appear in the model-coverage comparison at all

#### Scenario: A speech provider's tier identifiers count as covered
- **WHEN** an upstream model identifier belongs to a provider that resolves to a bundled speech-category provider with a first-party provenance default
- **THEN** the identifier is not reported as uncovered

#### Scenario: A first-party inference provider's novel family still surfaces
- **WHEN** an upstream model identifier belongs to a first-party inference provider and no pattern resolves it
- **THEN** the identifier is reported as uncovered, so the family reaches pattern curation

#### Scenario: A multi-model host's identifiers still face matching
- **WHEN** an upstream model identifier belongs to a multi-model host with no first-party default and no pattern resolves it
- **THEN** the identifier is reported as uncovered

#### Scenario: An uncovered family is aggregated
- **WHEN** several upstream model identifiers of one family resolve to no provenance entry
- **THEN** the report lists that family once, with the number of identifiers and one example

#### Scenario: The section bound is disclosed
- **WHEN** the number of uncovered families exceeds the section bound
- **THEN** the section states how many further families were omitted

### Requirement: Sovereignty completeness check
The scheduled check SHALL report every bundled provider entry whose sovereignty bloc is missing
or outside the sovereignty bloc vocabulary, identifying the provider and the offending value.

#### Scenario: A provider without a sovereignty bloc is reported
- **WHEN** a bundled provider entry carries no sovereignty bloc
- **THEN** the report names that provider in the sovereignty section

#### Scenario: Complete entries raise nothing
- **WHEN** every bundled provider entry carries a bloc from the sovereignty vocabulary
- **THEN** the sovereignty section is empty

### Requirement: SDK coverage check

The check SHALL name bundled providers with Python/npm keys but missing JVM/.NET keys, except
reasoned exemptions. It SHALL NOT suggest packages and SHALL reject reasonless or unknown-provider
exemptions. Only the check, never the scanner, SHALL consume exemptions.

#### Scenario: A provider with SDK-key gaps is surfaced
- **WHEN** the scheduled check runs and a bundled provider carries an `npm` or `sdks` key but no `jvm` or `dotnet` key and is not SDK-exempt
- **THEN** the report names that provider and which package keys are missing, for manual curation

#### Scenario: A reasoned exemption is suppressed
- **WHEN** a bundled provider with SDK-key gaps is recorded in the exemption list with a stated reason
- **THEN** it does not appear in the SDK coverage section

#### Scenario: An exemption without a reason fails loudly
- **WHEN** the exemption list records a provider with an empty reason
- **THEN** the check fails with an error naming the entry

#### Scenario: An exemption for an unknown provider fails loudly
- **WHEN** the exemption list names a provider id absent from the bundled knowledge base
- **THEN** the check fails with an error naming the id

#### Scenario: The SDK section is omitted when empty
- **WHEN** every bundled provider with package keys also carries `jvm` and `dotnet` keys or is SDK-exempt
- **THEN** the SDK coverage section is omitted from the report

#### Scenario: The scanner never reads the exemption list
- **WHEN** the knowledge base is loaded and a scan runs
- **THEN** the exemption list is not consulted and detection behavior is unchanged

### Requirement: Knowledge base staleness warning
The scheduled check SHALL warn about each bundled knowledge base whose last-reviewed date is
older than the review interval, naming the knowledge base, its last-reviewed date, and its age.

#### Scenario: A stale knowledge base is flagged
- **WHEN** a bundled knowledge base's last-reviewed date is older than the review interval
- **THEN** the report includes a staleness warning naming it, its date, and its age

#### Scenario: A recently reviewed knowledge base is not flagged
- **WHEN** a bundled knowledge base's last-reviewed date is within the review interval
- **THEN** no staleness warning is raised for it

### Requirement: Upstream provider aliases and out-of-scope names are suppressed

A check-only suppression list SHALL exclude aliased or reasoned out-of-scope provider names and
supply model-check context and residue classification. Unknown alias targets and reasonless ignores
SHALL fail loudly; other names SHALL remain visible. The scanner SHALL NOT consume this list.

#### Scenario: A route alias of a covered provider is suppressed
- **WHEN** the upstream list contains a name mapped as an alias of a provider present in the bundled knowledge base
- **THEN** the name does not appear in the new-provider section

#### Scenario: An out-of-scope tool is suppressed with a reason
- **WHEN** the upstream list contains a name marked out-of-scope with a stated reason
- **THEN** the name does not appear in the new-provider section

#### Scenario: An alias to a missing provider fails loudly
- **WHEN** the suppression list maps an upstream name to a provider id absent from the bundled knowledge base
- **THEN** the check fails with an error naming the alias and the missing id

#### Scenario: An ignore without a reason fails loudly
- **WHEN** the suppression list marks an upstream name out-of-scope with an empty reason
- **THEN** the check fails with an error naming the entry

#### Scenario: An unlisted upstream name still surfaces
- **WHEN** the upstream list contains a name that is neither covered, aliased, nor ignored
- **THEN** the name appears in the new-provider section as before

#### Scenario: The scanner never reads the suppression list
- **WHEN** the knowledge base is loaded and a scan runs
- **THEN** the suppression list is not consulted and detection behavior is unchanged

### Requirement: Acknowledged structural residue is separated from actionable items

Reasoned exact or prefix residue entries SHALL classify only already-unresolved IDs into collapsed
per-reason counts, never actionable families or raw ID lists. Reasonless entries SHALL fail loudly.
Residue SHALL NOT affect coverage, and unmatched IDs SHALL remain actionable.

#### Scenario: A pricing-bucket id is acknowledged, not actionable
- **WHEN** an uncovered identifier matches a residue prefix with a stated reason
- **THEN** it is counted in the residue section under that reason and absent from the actionable families

#### Scenario: Residue never affects coverage
- **WHEN** an identifier matching a residue prefix also resolves via the provenance map
- **THEN** it is covered, and the residue entry plays no part

#### Scenario: A residue entry without a reason fails loudly
- **WHEN** the residue list contains a prefix with an empty reason
- **THEN** the check fails with an error naming the entry

#### Scenario: Unacknowledged identifiers stay actionable
- **WHEN** an uncovered identifier matches no residue prefix
- **THEN** it appears in the actionable family section as before

### Requirement: The report leads with an actionable summary
The freshness report SHALL open with a one-line summary stating the count of actionable
providers, actionable model families, providers with SDK-key gaps, and acknowledged residue
identifiers, so a reader can tell whether anything requires a decision without reading the
sections. The summary line SHALL also state the run's reference date as `checked YYYY-MM-DD`,
so two runs with identical findings produce different report bodies and the review item's
in-place update is never a no-op.

#### Scenario: The summary line reflects the sections
- **WHEN** the report renders with two actionable providers, three actionable families, one provider with SDK-key gaps, and ten acknowledged residue identifiers
- **THEN** the leading line states those four counts

#### Scenario: Nothing actionable is visible at a glance
- **WHEN** every section except the residue section is empty
- **THEN** the summary line states zero actionable items

#### Scenario: The summary line states the run date
- **WHEN** the report renders with non-empty findings and reference date 2026-07-20
- **THEN** the summary line states `checked 2026-07-20`

#### Scenario: Identical findings on different dates still update the review item
- **WHEN** two runs on different reference dates produce identical findings
- **THEN** the two report bodies differ in the run date, so updating the open review item is not a content no-op

### Requirement: Data-practices staleness coverage
The scheduled coverage check SHALL include the data-practice knowledge base in its
staleness review: entries whose last-reviewed date exceeds the review interval SHALL be
reported for re-review, and providers present in the bundled provider knowledge base but
absent from the data-practice knowledge base SHALL be reported as curation gaps unless
suppressed by the curated suppression list. Gap records SHALL carry no fact values.

#### Scenario: A stale data-practices entry is reported
- **WHEN** the scheduled check runs and a data-practices entry's last-reviewed date exceeds the review interval
- **THEN** that entry is reported for re-review

#### Scenario: A provider without data-practices coverage is a gap
- **WHEN** the scheduled check runs and a bundled provider has no data-practices entry and is not suppressed
- **THEN** the provider is reported as a data-practices curation gap carrying no fact values

