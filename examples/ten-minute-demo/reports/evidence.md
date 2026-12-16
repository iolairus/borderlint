# AI data-flow evidence pack

## Audit envelope

- Tool: borderlint 1.20.0
- KB last reviewed: providers 2026-12-06 / sovereignty 2026-12-06 / provenance 2026-12-14
- Scan timestamp (UTC): 1970-01-01T00:00:00Z
- Scanned path: examples/gba-resident-app
- Git commit: 1e09c214ecb79392933c0d328b0f0b07d33ed244
- Policy SHA-256: 73ec8cba0d88fe2146e260189ab4c0f0408a03435c7f22e5133020e8f48f215e
- Classification: customer-pii
- Home location: hk

## Transfer inventory

| # | Provider (category) | Residency | Sovereignty | Weights | Model | Verdict |
|---|---|---|---|---|---|---|
| 1 | GitHub (service) | United States | United States | Unknown | — | fail |
| 2 | Internal endpoint (inference) | Mainland GBA | Unknown | Unknown | — | fail |
| 3 | Internal endpoint (inference) | Mainland GBA | Unknown | Unknown | — | fail |
| 4 | DeepSeek (inference) | Mainland China | Mainland China | Mainland China | — | fail |
| 5 | Internal endpoint (inference) | Mainland GBA | Unknown | Unknown | — | fail |
| 6 | DeepSeek (inference) | Mainland China | Mainland China | Mainland China | — | fail |
| 7 | Local inference (inference) | Local | Local | Unknown | — | ok |
| 8 | OpenAI (inference) | United States | United States | Mainland China | qwen3 (Alibaba) | fail |
| 9 | Internal endpoint (inference) | Mainland GBA | Unknown | Mainland China | qwen3 (Alibaba) | fail |
| 10 | Custom / OpenAI-compatible endpoint (inference) | Unknown (region-dependent) | Unknown | Mainland China | qwen3 (Alibaba) | fail |

### Code locations

1. `examples/gba-resident-app/.mcp.json:3` (mcp_server: github -> @modelcontextprotocol/server-github) — jurisdiction outside the allow-list for this data class
2. `examples/gba-resident-app/internal-endpoints.json:3` (endpoint_reference: llm-sz.acme.cn) — jurisdiction outside the allow-list for this data class
3. `examples/gba-resident-app/config/app.yaml:4` (endpoint_reference: llm-sz.acme.cn) — jurisdiction outside the allow-list for this data class
4. `examples/gba-resident-app/config/app.yaml:6` (endpoint_reference: api.deepseek.com) — jurisdiction outside the allow-list for this data class
5. `examples/gba-resident-app/config/app.yaml:4` (config_endpoint: llm-sz.acme.cn) — jurisdiction outside the allow-list for this data class
6. `examples/gba-resident-app/config/app.yaml:6` (config_endpoint: api.deepseek.com) — jurisdiction outside the allow-list for this data class
7. `examples/gba-resident-app/config/app.yaml:8` (config_endpoint: localhost)
8. `examples/gba-resident-app/src/llm.ts:1` (sdk_import: openai) — jurisdiction outside the allow-list for this data class
9. `examples/gba-resident-app/src/llm.ts:4` (endpoint_reference: llm-sz.acme.cn) — jurisdiction outside the allow-list for this data class
10. `examples/gba-resident-app/src/llm.ts:7` (api_call: /v1/chat/completions) — jurisdiction could not be determined

## Waiver register

No active waivers.

## Data practices (advisory)

_Statements about providers' documented practices as of each fact's retrieval date — not legal advice._

- **GitHub** — not curated (no verified data-practice facts).
- **Internal endpoint** — not curated (no verified data-practice facts).
- **DeepSeek** (reviewed 2026-11-23)
  - Trains on customer API data by default: **opt-out** — [source](https://cdn.deepseek.com/policies/en-US/deepseek-privacy-policy.html); Privacy Policy (updated 2026-02-10), purposes section: personal data processed 'to improve and develop the Services and to train and improve our technology, such as our machine learning models and algorithms', with a described right to opt out of such use; no API-specific carve-out, retrieved 2026-11-23
  - Retention: Personal data is collected, processed and stored in the People's Republic of China (controller: Hangzhou DeepSeek Artificial Intelligence Co., Ltd.). No fixed retention window is published: data is retained 'for as long as necessary to provide our Services and for the other purposes set out in this Privacy Policy', then destroyed, deleted or anonymised when no longer required. No zero-data-retention tier or enterprise no-train arrangement is documented. — [source](https://cdn.deepseek.com/policies/en-US/deepseek-privacy-policy.html); 'To provide you with our services, we directly collect, process and store your Personal Data in People's Republic of China'; retention 'for as long as necessary to provide our Services', destroyed/deleted/anonymised when no longer required, retrieved 2026-11-23
  - Enterprise tier: No self-serve API opt-out mechanism or enterprise training carve-out is documented; the privacy policy describes a right to opt out of model-training use of your personal data at policy level. The Open Platform Terms of Service defer personal-data handling back to the privacy policy rather than exempting paid API traffic. — [source](https://cdn.deepseek.com/policies/en-US/deepseek-open-platform-terms-of-service.html); Open Platform Terms of Service (effective 2026-04-29): personal-data handling defers to the Privacy Policy; no separate exemption for developer API inputs, retrieved 2026-11-23
- **Local inference** — not curated (no verified data-practice facts).
- **OpenAI** (reviewed 2026-11-23)
  - Trains on customer API data by default: **no** — [source](https://developers.openai.com/api/docs/guides/your-data); 'As of March 1, 2023, data sent to the OpenAI API is not used to train or improve OpenAI models (unless you explicitly opt in)'; per-endpoint table shows 'Data used for training: No', retrieved 2026-11-23
  - Retention: Abuse-monitoring logs are generally retained for up to 30 days, with endpoint-dependent exceptions. Responses API application state is retained for at least 30 days by default and when store=true. Zero Data Retention and Modified Abuse Monitoring do not apply to CSAM-related image/file content or where OpenAI notifies the customer of Private Retention or Safety Retention requirements. — [source](https://developers.openai.com/api/docs/guides/your-data); Abuse-monitoring retention is generally up to 30 days but endpoint-dependent; Responses API retains application state for at least 30 days by default/store=true; ZDR and MAM exceptions cover CSAM image/file content and notified Private Retention or Safety Retention, retrieved 2026-11-23
  - Subprocessor list: <https://openai.com/policies/data-processing-addendum/> (retrieved 2026-11-23; Data Processing Addendum: the two current subprocessor tables)
  - Enterprise tier: Zero Data Retention and Modified Abuse Monitoring are subject to prior approval by OpenAI and acceptance of additional requirements (contact sales); Enterprise Key Management (BYOK) is available for application state. — [source](https://developers.openai.com/api/docs/guides/your-data); 'Currently, these controls are subject to prior approval by OpenAI and acceptance of additional requirements'; Enterprise Key Management (EKM) section, retrieved 2026-11-23
- **Custom / OpenAI-compatible endpoint** — not curated (no verified data-practice facts).

## Summary

1 ok / 0 warn / 9 fail / 0 waived

## Cross-border context (references only)

- Regimes in play: PDPO, PIPL
- GBA Standard Contract (Mainland, Hong Kong) — Facilitated personal-information transfer between Hong Kong and the nine Mainland GBA cities. https://www.digitalpolicy.gov.hk/en/our_work/digital_infrastructure/mainland/gbacbdf/cross-boundary_data_flow/index.html
- PIPL cross-border transfer — Mainland China cross-border PI: CAC security assessment, standard contract, or certification (Provisions on Promoting and Regulating Cross-Border Data Flows, 2024). https://www.cac.gov.cn/2024-03/22/c_1712776611775634.htm

## Regime annex — PDPO (Hong Kong) — cross-border transfer documentation

_Expectations data last reviewed 2026-10-08. References only; this annex never adjudicates filing sufficiency._

**Citations**

- PDPO (Cap. 486) s.33 — cross-border transfer restriction (not yet in operation; PCPD recommends contractual safeguards meanwhile)
- PCPD Guidance on Personal Data Protection in Cross-border Data Transfer, incl. the Recommended Model Contractual Clauses
- PCPD Artificial Intelligence: Model Personal Data Protection Framework (2024), as supplemented by the PCPD Model Personal Data Protection Framework on the Use of Agentic AI (Aug 2026) — third-party AI supply-chain expectations

**Filled from this scan (static)**

- destination jurisdictions: Mainland GBA, Mainland China, Local, Unknown (region-dependent), United States
- compelled-disclosure (sovereignty) blocs: Mainland China, Local, Unknown, United States
- model provenance blocs and developer organisations: Mainland China, Unknown — orgs: Alibaba
- transfer mechanism references: see Cross-border context above
- data classification (as class of personal data): customer-pii
- code locations: see Transfer inventory above

**To be completed by the organisation**

- [ ] purpose of each transfer: ________
- [ ] classes of data subjects: ________
- [ ] recipient identity and contact: ________
- [ ] contractual safeguards adopted (e.g. RMCCs): ________
- [ ] retention period at recipient: ________
