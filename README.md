# borderlint

[![PyPI](https://img.shields.io/pypi/v/borderlint)](https://pypi.org/project/borderlint/)
[![GitHub Marketplace](https://img.shields.io/badge/Marketplace-borderlint-2188ff?logo=githubactions&logoColor=white)](https://github.com/marketplace/actions/borderlint-ai-data-residency-lint)

**Map where your AI data goes, check who can compel its disclosure, and identify whose model weights you use.**

borderlint scans code without running it. It checks three separate facts about each AI data flow:

- **Residency:** where the data goes.
- **Sovereignty:** which government's laws may compel the provider to disclose the data.
- **Provenance:** who developed the model weights.

It supports Python, TypeScript/JavaScript, Java/Kotlin, C#, configuration files, and Model Context
Protocol (MCP) server configurations. It has no runtime dependencies. Western and Chinese providers
receive the same checks.

You can declare any well-formed country code as your home location and use country codes in
residency allow-lists. Curated legal context is available for Hong Kong, Macao, Mainland China and
the Mainland GBA cities, Japan, Korea, Singapore, Australia, the UK, the EU, and Malaysia. Other
home locations still work but add no derived legal context.

## Quick start

Install borderlint, list the AI data flows in your repository, create a policy, then check your code
against that policy:

```bash
pip install borderlint

borderlint scan .        # List flows and jurisdictions; no policy needed.
borderlint init .        # Answer a short interview to create residency.json.
borderlint scan . --policy residency.json --classification customer-pii
```

Try the [ten-minute demo](examples/ten-minute-demo/README.md) to generate real findings, remediation,
and reports for your risk team with one command.

A policy violation looks like this. Add `--explain` to include the arrow lines:

```text
borderlint — AI data-flow & residency report
==============================================
[FAIL] DeepSeek -> Mainland China | sovereignty: Mainland China | weights: Mainland China
        app.py:2 (endpoint_reference: api.deepseek.com)
           ! jurisdiction outside the allow-list for this data class
             → DeepSeek resolves to Mainland China, which is not allowed for this data class.
               Update the policy allow-list or change the provider/endpoint.

Regimes implicated: PIPL
Reference: PIPL cross-border transfer — Mainland China cross-border PI: CAC security assessment, …
Summary: 1 fail, 0 warn, 0 waived, 0 ok
```

Without `--policy`, borderlint runs in inventory mode and exits zero. With a policy, it exits
non-zero when it finds a violation in text, JSON, Mermaid, or SARIF format. Your CI system then
fails the job. [Export formats](docs/user-guide.md#output-formats) always exit zero so you can save
evidence even after a violation.

## Understand the three checks

A flow can have a different answer for each check:

- **Residency — where the data rests.** A destination outside your data class's allow-list violates
  the policy.
- **Sovereignty — which government may compel disclosure.** A US-headquartered provider remains
  under US law, including the CLOUD Act, even when you choose an endpoint outside the US.
- **Provenance — whose model weights run.** borderlint maps the model to its developer's bloc.

For example, AWS Bedrock in `ap-east-1` serving DeepSeek-R1 has residency `hk`, sovereignty `us`,
and provenance `cn`. Self-hosted Qwen has residency `local`, sovereignty `local`, and provenance
`cn`. See the [policy guide](docs/user-guide.md#residency-sovereignty-and-provenance-policies) for
all three rule sets and their activation conditions.

Browse the [knowledge-base website](https://iolairus.github.io/borderlint/) for 147 providers,
model developers, curated data practices, and legal references.

## Write a policy

`residency.json` maps each data class to the jurisdictions you allow:

```json
{
  "home_location": "hk",
  "classifications": {
    "customer-pii": ["hk", "CN-GBA", "sg"],
    "employee-pii": ["hk", "CN-GBA"],
    "non-pii": ["hk", "CN-GBA", "cn", "mo", "sg", "us", "gb"]
  }
}
```

Residency denies unlisted jurisdictions by default. `local` is exempt from the residency allow-list;
`unknown` warns by default or fails with `on_unknown: fail`. Optional sovereignty and provenance
blocks, provider and model denies, configurable failures, and justified inline waivers are described
in the [policy guide](docs/user-guide.md#residency-sovereignty-and-provenance-policies).

Declare a home location to add relevant legal context. Reports name relevant data-protection regimes
and link to cross-border references. These details never change the verdict. See
[Home locations and legal references](docs/user-guide.md#home-locations-and-legal-references).

## Run borderlint in CI

Use the same scan command in any pipeline. With GitHub Actions, use the composite action:

```yaml
- uses: iolairus/borderlint@v1.20.0
  with: { path: ., policy: residency.json, classification: customer-pii }
```

A non-zero scan exit fails the job. See the [integration guide](docs/user-guide.md#ci-pre-commit-and-coding-agent-integrations)
for GitLab CI, Jenkins, pre-commit, Claude Code, and Cursor.

## Capability summary

| Area | Support |
|---|---|
| Languages | Python AST; TypeScript/JavaScript imports and `require`; Java/Kotlin imports; C# `using` directives; source and configuration endpoint references |
| SDK ecosystems | Official OpenAI, Anthropic, Bedrock, Vertex, Azure, LangChain4j, Spring AI, Semantic Kernel, Microsoft.Extensions.AI, and Vercel AI SDK packages |
| Flow types | Model providers, managed vector stores, aggregators and routers, image/video/speech services, observability endpoints, MCP servers, and agent tools |
| Providers | 147 bundled providers across Western, Chinese, and other blocs, with regional endpoint handling for AWS, Azure, GCP Vertex, Aliyun, and Huawei |
| Jurisdictions | Country codes, `CN-GBA`, `GBA`, `local`, and `unknown`; `uk` as an alias for `gb` |
| Policy | Data-class allow-lists, provider allow/deny rules, configurable failures, unknown handling, inline waivers, and optional sovereignty and provenance blocks |
| Legal context | Regime tags and transfer references for supported home locations, plus cited HKMA, MAS, PCPD, and OAIC starter profiles |
| Data practices | Cited training-default, retention, subprocessor, and enterprise-tier facts in evidence packs and provider pages; never part of a verdict |
| Reports | Text, JSON, Mermaid, SARIF, AI data-flow software bill of materials (SBOM), evidence, HTML, badge, and Suricata |
| Workflows | Desktop CLI, GitHub Actions, GitLab CI, Jenkins, pre-commit, Claude Code, and Cursor |

Unknown jurisdictions remain visible rather than guessed. Set `on_unknown: fail` when your data
class requires a known destination. Region-selectable clouds and runtime-routed aggregators often
resolve to `unknown` until you provide more specific evidence.

## Scope and limits

borderlint provides static evidence about configured or potential AI data flows. It does not
inspect payloads, observe runtime traffic, or prove that a transmission occurred. It is not a
runtime proxy, a secret scanner, a data-loss-prevention product, or a source of legal advice.

Regime and transfer-reference support for the UAE, India, and Indonesia remains deferred until
their cross-border instruments become operational. CycloneDX and SPDX export, optional LLM
enrichment, payload classification, and supply-chain or container scanning remain future work. See
[CAPABILITIES.md](CAPABILITIES.md) for the status of every planned capability.

## Documentation

- [User guide](docs/user-guide.md), including [scan commands and options](docs/user-guide.md#scan-commands-and-options),
  policies, integrations, detection, and outputs.
- [Example reports](examples/ten-minute-demo/reports/) and the
  [SARIF pull-request workflow](examples/ten-minute-demo/github-actions-sarif.yml).
- [Control mapping](docs/control-mapping.md) for engineering, privacy, and risk review.
- [MCP servers and agent tools](docs/user-guide.md#model-context-protocol-servers-and-agent-tools).
- [Langfuse and LangSmith detection](docs/user-guide.md#ai-observability-langfuse-and-langsmith).
- [Output formats](docs/user-guide.md#output-formats), including evidence packs and Suricata rules.
- [Internal endpoints](docs/user-guide.md#internal-endpoints) and the runnable GBA example.
- [Capability map](CAPABILITIES.md): shipped and planned capabilities.
- [Contributing](CONTRIBUTING.md): knowledge-base curation and project development.

## License

MIT © 2026 Iolaire McKinnon. Vendor-neutral by design.
