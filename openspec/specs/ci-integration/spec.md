# ci-integration Specification

## Purpose
Ready-made integration surfaces that run borderlint inside a developer or CI workflow (e.g. the
pre-commit hook), wrapping the existing CLI without adding scan behaviour.
## Requirements
### Requirement: Pre-commit hook

The project SHALL provide a pre-commit hook definition that runs `borderlint scan` and gates
the commit on the scan's exit code. The hook MUST wrap the existing CLI without introducing new
flags or per-file behaviour.

#### Scenario: Hook blocks a commit on a violation
- **WHEN** a repository configures the borderlint pre-commit hook and a developer commits
- **THEN** pre-commit runs `borderlint scan` and the commit is blocked because the scan exits non-zero

#### Scenario: Hook passes a clean commit
- **WHEN** the configured scan reports no failing flow
- **THEN** the scan exits zero and the commit proceeds

#### Scenario: Consumer supplies policy arguments
- **WHEN** the consumer's `.pre-commit-config.yaml` passes args such as `--policy` and `--classification`
- **THEN** the hook forwards them to `borderlint scan` unchanged

#### Scenario: Hook scans the path, not the staged file list
- **WHEN** the hook runs
- **THEN** it scans the configured path (the repository root by default), not pre-commit's per-file
  list, so directory-level detection and de-duplication behave as in a normal scan

### Requirement: GitLab CI recipe

The project SHALL provide a ready-made GitLab CI recipe that installs the released borderlint
package from PyPI and runs the existing CLI against the repository root with a caller-selected
policy and classification. The recipe MUST preserve the scan's exit status and MUST NOT require
GitHub-specific services or credentials.

#### Scenario: Merge request is checked
- **GIVEN** a consuming repository uses the recipe with its policy and classification
- **WHEN** GitLab creates a merge-request pipeline
- **THEN** the job installs borderlint from PyPI and scans the repository root with those inputs

#### Scenario: Policy violation fails the job
- **GIVEN** the configured scan detects a policy violation
- **WHEN** borderlint exits non-zero
- **THEN** the GitLab job fails without an allow-failure setting or a swallowed command status

#### Scenario: Clean scan passes the job
- **GIVEN** the configured scan detects no failing flow
- **WHEN** borderlint exits zero
- **THEN** the GitLab job succeeds

### Requirement: GitLab pipeline trigger scope

The GitLab CI recipe SHALL run its borderlint job for merge-request pipelines and pushes to the
repository's default branch. It MUST NOT add a general topic-branch rule that duplicates
merge-request pipeline coverage.

#### Scenario: Default-branch push is checked
- **WHEN** a pipeline runs for a push to the default branch
- **THEN** the recipe includes the borderlint job

#### Scenario: Unrelated topic-branch push is skipped
- **GIVEN** a push is neither a merge-request event nor a push to the default branch
- **WHEN** GitLab evaluates the recipe rules
- **THEN** the borderlint job is not added for that branch push

### Requirement: GitLab recipe discovery

The project documentation SHALL identify the GitLab CI recipe and explain where consumers must
substitute their policy path and data classification. The E5 capability status MUST be updated
when the recipe and its validation are complete.

#### Scenario: Consumer finds a copyable example
- **WHEN** a GitLab user reads the CI documentation
- **THEN** they can locate the complete recipe and identify the policy and classification values
  to replace for their repository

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

