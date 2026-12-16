# Ten-minute borderlint demo

Run a real AI data-flow review and leave with findings, a starter policy, and reports for your risk
team. The sample is synthetic. Its policy violations are intentional.

## 1. Install and run

1. Install Python 3.10 or later.
2. Clone and install borderlint:

   ```bash
   git clone https://github.com/iolairus/borderlint.git
   cd borderlint
   python3 -m pip install .
   ```

3. Run the demo:

   ```bash
   examples/ten-minute-demo/run.sh /tmp/borderlint-demo
   ```

The runner calls the real CLI. It succeeds only when the inventory, policy creation, report exports,
and intended policy-violation scans all behave as documented.

## 2. Review the findings

The inventory includes OpenAI, DeepSeek, a Shenzhen internal endpoint mapped to `CN-GBA`, local
inference, and a GitHub Model Context Protocol (MCP) server. The reviewed Hong Kong customer-PII
policy allows only `hk` and fails unknown jurisdictions. The policy report therefore shows failures
with a reason and a remediation hint for each flow.

Open these files in `/tmp/borderlint-demo`:

| File | What to review |
|---|---|
| `inventory.txt` | Providers, endpoints, residency, sovereignty, and model-weight provenance |
| `starter-policy.json` | The generated policy and its regulator-guidance provenance |
| `policy-report.txt` | Intentional violations and specific remediation guidance |
| `report.sarif` | SARIF 2.1.0 results for GitHub code scanning and pull-request annotations |
| `evidence.md` | Audit metadata, transfer inventory, waivers, provider practices, and legal references |
| `report.html` | A self-contained report that you can forward to privacy or risk reviewers |

Start with `policy-report.txt` if you are an engineer. Risk reviewers can start with `evidence.md` or
`report.html`, then check the policy digest, knowledge-base review dates, and unmapped values. A
report describes configured or potential flows; it does not prove that data was transmitted.

## 3. Try an APAC starter profile

The default is `hkma` with home location `hk`. Select another pair with `PROFILE` and `DEMO_HOME`:

| Profile | Home | Guidance source |
|---|---|---|
| `hkma` | `hk` | Hong Kong Monetary Authority ART supervisory guidance |
| `mas` | `sg` | Monetary Authority of Singapore AI model-risk-management guidance |
| `pcpd` | `hk` | Hong Kong PCPD cross-border transfer and model-clause guidance |
| `oaic` | `au` | Australian OAIC APP 8 cross-border disclosure guidance |

For example:

```bash
PROFILE=oaic DEMO_HOME=au examples/ten-minute-demo/run.sh /tmp/borderlint-demo-au
```

Every profile is a conservative, editable starting point. Home-only defaults are product choices,
not claims of an onshore regulatory mandate. The demo always uses the reviewed Hong Kong policy for
its intentional enforcement example; your selected profile changes the generated starter policy.

## 4. Add CI enforcement and pull-request annotations

1. Copy [`github-actions-sarif.yml`](github-actions-sarif.yml) to
   `.github/workflows/borderlint.yml` in your repository.
2. Replace `residency.json` and `customer-pii` with your policy path and data class.
3. Keep the workflow's `contents: read` and `security-events: write` permissions.
4. Use borderlint `v1.20.0` or later; earlier Action releases do not support `output`.
5. Review the SARIF annotations on the pull request. The borderlint step still fails the job when it
   finds a violation; the upload step runs afterwards so the evidence remains available.

GitHub may not grant `security-events: write` to workflows for pull requests from forks. In that
case, the SARIF upload can fail even though the scan is valid. Do not hide the scan failure or mark
it `continue-on-error`; use a trusted same-repository workflow for annotations.

## 5. Use Claude Code and understand MCP results

Install the Claude Code plugin:

```text
/plugin marketplace add iolairus/borderlint
/plugin install borderlint@borderlint
```

The plugin asks the agent to scan before adding an AI dependency, endpoint, model, or MCP server,
then scan again after the edit. This demo uses the same commands directly. See the
[full integration guidance](../../docs/user-guide.md#ci-pre-commit-and-coding-agent-integrations).

The sample's `.mcp.json` names `@modelcontextprotocol/server-github` without a token or other secret.
borderlint reports its configured GitHub destination as `us`. This is static evidence, not proof that
the server ran or transmitted data.

## 6. Share and regenerate

Use the [control-mapping guide](../../docs/control-mapping.md) to discuss the evidence with risk
teams. It maps borderlint controls to primary HKMA, MAS, PCPD, and OAIC guidance without claiming
compliance.

Committed examples are in [`reports/`](reports/). Regenerate them from the repository root:

```bash
examples/ten-minute-demo/run.sh examples/ten-minute-demo/reports
```

The reports come from the CLI; do not edit their findings by hand.
