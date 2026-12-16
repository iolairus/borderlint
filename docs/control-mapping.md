# Control mapping for AI data-flow review

This document helps engineering, privacy, and risk teams discuss the evidence borderlint produces.
It maps product controls to relevant regulatory guidance. It does not show that an organisation or
system complies with a law, regulation, or supervisory expectation. It does not decide whether an
obligation applies.

## Primary sources

All four sources were retrieved on **2026-12-16**:

- **HKMA:** [Supervisory Guidance for Responsible Adoption of Artificial Intelligence, Annex A](https://brdr.hkma.gov.hk/eng/doc-ldg/docId/getPdf/20261015-2-EN/20261015-2-EN.pdf),
  15 October 2026. References below use Accountability (A), Resilience (R), and Trust (T) principle
  numbers.
- **MAS:** [Artificial Intelligence Model Risk Management — Observations from a Thematic Review](https://www.mas.gov.sg/-/media/mas-media-library/publications/monographs-or-information-paper/imd/2024/information-paper-on-ai-risk-management-final.pdf),
  5 December 2024. References below use section and paragraph numbers. The later 2026 Guidelines have
  future effective dates; this map uses the 2024 paper.
- **PCPD:** [Guidance on Recommended Model Contractual Clauses for Cross-border Transfer of Personal Data](https://www.pcpd.org.hk/english/resources_centre/publications/files/guidance_model_contractual_clauses.pdf),
  May 2022. References below use the Data User to Data User clauses unless stated otherwise.
- **OAIC:** [APP Guidelines, Chapter 8: APP 8 — Cross-border disclosure of personal information](https://www.oaic.gov.au/privacy/australian-privacy-principles/australian-privacy-principles-guidelines/chapter-8-app-8-cross-border-disclosure-of-personal-information),
  current version 1.3, 3 October 2025. References below use paragraph numbers.

## Control map

| borderlint control and evidence | Relevant guidance for human review |
|---|---|
| **AI flow inventory.** Text, JSON, evidence, and HTML reports identify providers, models, endpoints, code locations, residency, sovereignty, and provenance. | HKMA A3 calls for an up-to-date inventory including provider, model, risk classification, and controls. MAS 5.1–5.2 covers AI identification and inventories, including jurisdiction, provider, model version, and endpoints. PCPD's Data Transfer Schedule records data categories, purposes, and permitted jurisdictions. OAIC 8.5–8.15 explains overseas recipients and disclosure/use distinctions. |
| **Residency policy.** Per-class allow-lists deny unlisted destinations by default, keep local flows distinct, and make unknown handling explicit. | HKMA A3 and R4 connect approved scope, materiality, and controls. MAS 5.2.1 says approved use in one jurisdiction should not automatically extend to another. PCPD's Data Transfer Schedule and clauses 4.11 / 3.10 address permitted jurisdictions and onward transfers. OAIC APP 8.1 and 8.2 require review of reasonable steps and exceptions. borderlint records the organisation's choices; it does not choose them. |
| **Sovereignty and provenance review.** Reports separate the provider's legal bloc from physical residency and identify the model-weight developer where evidence allows. | HKMA R5 covers data governance and third-party risk. MAS 5.2.4 includes provider, model, and endpoint attributes. OAIC 8.34 discusses telling individuals about possible foreign-law compelled disclosure when relying on informed consent; 8.64–8.68 addresses acts required by foreign law. PCPD clauses 4.9–4.11 address onward-transfer recipients and jurisdictions. These mappings support investigation, not a legal conclusion. |
| **Remediation and justified waivers.** `--explain` gives reasons and remediation hints. Waivers require a reason and remain visible; explicit provider and model denies cannot be waived inline. | HKMA R4 calls for material findings to receive remediation or approved mitigating controls, with residual risk documented and accepted. MAS 5.2.4 includes waiver or dispensation details in inventory attributes; 6.1 covers monitoring and change management. A borderlint waiver is evidence for review, not an organisational approval by itself. |
| **CI enforcement and pull-request evidence.** Policy violations return non-zero and can fail a build. SARIF output supports code-scanning annotations on pull requests. | HKMA R4 calls for testing and review before deployment and material changes. MAS 6 describes pre-deployment checks, monitoring, and change-management standards. A failed borderlint job covers only the configured static checks; it is not a complete deployment approval. |
| **Provider data practices.** Evidence reports cite documented training defaults, retention, subprocessors, and enterprise-tier differences where curated; uncurated facts stay marked. | HKMA R5 calls for data safeguards, restrictions on unauthorised reuse for training, and third-party due diligence. MAS 6.2 covers data management, lineage, approvals, remediation, and auditability. PCPD clauses 4.3–4.5 and 4.9–4.11 address security, retention, erasure, and onward transfers. OAIC 8.16–8.18 discusses contractual arrangements and monitoring. borderlint supplies dated references, not an assessment of actual provider behaviour. |
| **Audit evidence.** The evidence pack records tool version, UTC scan time, git commit, policy SHA-256, knowledge-base review dates, classifications, findings, and waivers. Organisation-supplied fields remain marked blanks. | HKMA R4 calls for auditable lifecycle records covering risk assessment, testing, approvals, deployment, and material changes. MAS 6.1.2(d) and 6.2.1(e) cover documentation for reproducibility and auditability. The evidence pack contributes to those records but does not replace approvals, testing, contracts, or operational logs. |

## Review boundaries

borderlint scans source and configuration without running them. It does not inspect payloads, observe
network traffic, prove that a transmission occurred, or determine whether an exception applies.
Unknown values remain visible. Regime tags, legal references, profiles, and this control map provide
context only.

Use the [ten-minute demo](../examples/ten-minute-demo/README.md) to generate a real example, then
review its [evidence pack](../examples/ten-minute-demo/reports/evidence.md) alongside your own legal,
risk, procurement, and engineering records.
