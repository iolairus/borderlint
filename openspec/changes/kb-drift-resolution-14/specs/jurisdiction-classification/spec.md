# jurisdiction-classification Delta

## ADDED Requirements

### Requirement: Wave-14 providers resolve documented destinations

The bundled provider and sovereignty KBs SHALL classify Lyceum as `inference` with
`api.lyceum.technology`, residency `eu`, and sovereignty `eu`; Seltz as `service` with Python and
npm SDK key `seltz`, `api.seltz.ai`, residency `unknown`, and sovereignty `us`; and Zoom AI Services
as `speech` with `api.zoom.us`, residency `unknown`, and sovereignty `us`. Corporate domicile SHALL
NOT substitute for undisclosed hosted residency. No provider-specific Zoom SDK coordinates SHALL be
inferred from Zoom's broader platform packages.

#### Scenario: Lyceum resolves to documented European hosting

- **WHEN** a flow references `api.lyceum.technology/openai/v1`
- **THEN** it resolves to provider `lyceum`, category `inference`, residency `eu`, and sovereignty
  `eu`

#### Scenario: Seltz endpoint and SDKs resolve without invented residency

- **WHEN** flows reference `api.seltz.ai/v1/search`, Python package `seltz`, or npm package `seltz`
- **THEN** they resolve to provider `seltz`, category `service`, jurisdiction `unknown`, and
  sovereignty `us`

#### Scenario: Zoom AI Services host resolves without importing AI Companion residency

- **WHEN** a flow references `api.zoom.us/v2/aiservices/scribe/transcribe`
- **THEN** it resolves to provider `zoom_ai`, category `speech`, jurisdiction `unknown`, and
  sovereignty `us`
