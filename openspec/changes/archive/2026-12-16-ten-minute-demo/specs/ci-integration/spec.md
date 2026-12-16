## ADDED Requirements

### Requirement: GitHub Action report-file output

The GitHub Action SHALL accept an optional output-file path. When supplied, the Action SHALL write the selected report format to that file while preserving console output and the borderlint scan's exit status. When omitted, the Action SHALL retain its existing console-only behaviour. The feature SHALL work with every existing Action format and SHALL NOT change scan results.

#### Scenario: SARIF is written for a later step
- **GIVEN** a workflow sets the Action format to `sarif` and supplies an output path
- **WHEN** the Action runs
- **THEN** the file contains the same valid SARIF report printed to the console

#### Scenario: Violating scan writes output and still fails
- **GIVEN** an Action scan with an output file finds a policy violation
- **WHEN** borderlint exits non-zero
- **THEN** the Action preserves that failure and leaves the generated report available to later always-run steps

#### Scenario: Existing caller omits output
- **WHEN** an existing workflow uses the Action without an output path
- **THEN** its inputs, console report, and exit behaviour remain unchanged

### Requirement: Pull-request SARIF annotation recipe

The project SHALL provide a GitHub Actions pull-request recipe that generates SARIF through the borderlint Action and uploads it with GitHub's supported SARIF upload action. The upload step SHALL run even when the scan finds a violation, and the recipe MUST preserve the scan's job-failing behaviour. The recipe SHALL declare the minimum required permissions and document restrictions for forked pull requests without recommending that users disable enforcement.

#### Scenario: Violating pull request receives annotations
- **GIVEN** a same-repository pull request with the required code-scanning permission
- **WHEN** the policy scan finds a violation and writes SARIF
- **THEN** the always-run upload step submits the findings for pull-request annotation and the job remains failed

#### Scenario: Fork lacks upload permission
- **WHEN** a forked pull request cannot upload SARIF with the available token
- **THEN** the documentation identifies this platform restriction and retains the policy scan's enforcement result
