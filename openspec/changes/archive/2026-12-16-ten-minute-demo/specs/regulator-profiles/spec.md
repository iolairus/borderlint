## ADDED Requirements

### Requirement: PCPD and OAIC APAC starter profiles

The bundled profiles SHALL include `pcpd` for Hong Kong and `oaic` for Australia. Each profile SHALL cite current primary regulator guidance, carry retrieval and review dates, and start `non-pii`, `employee-pii`, and `customer-pii` with only its respective home jurisdiction (`hk` or `au`). Notes SHALL describe these as conservative, operator-editable product-policy choices and MUST NOT claim that the cited guidance imposes an onshore-only requirement.

The PCPD profile SHALL cite the Hong Kong Privacy Commissioner's official cross-border transfer or recommended model contractual clauses guidance. The OAIC profile SHALL cite the current official Australian Privacy Principle 8 cross-border disclosure guidance. Both profiles SHALL use the existing profile schema, validation, provenance output, and disclaimer behaviour without runtime fetching.

#### Scenario: Additional profiles load with valid provenance
- **WHEN** the bundled regulator profiles are loaded
- **THEN** `pcpd` and `oaic` expose the correct seats, primary citations, home-only defaults, and valid retrieval/review dates

#### Scenario: User creates an OAIC-seeded policy
- **WHEN** init uses the `oaic` profile with home location `au`
- **THEN** each built-in data class starts with only `au`, the emitted policy records the OAIC citation, and the wizard retains its advisory disclaimer

#### Scenario: Reader interprets PCPD defaults
- **WHEN** the PCPD profile is rendered during init
- **THEN** its notes identify `hk` as a conservative starting choice rather than a regulatory localisation mandate
