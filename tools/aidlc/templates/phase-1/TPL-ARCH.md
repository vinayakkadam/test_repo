<!-- AIDLC-TEMPLATE: TPL-ARCH v2.4 | Do not edit this line -->
<!-- Fully specified at Phase 1 Stage 3; nothing is deferred. Legacy projects: describe the system as it is first (every existing component, integration, path and convention, taken from the code and CODEBASE-BASELINE.md), then add what the approved SRs need. Written so an LLM can implement any SR inside this architecture without inventing structure, libraries or conventions. Each fact lives in one place: SR links to components and integrations only in section 14, technologies only in section 8, decisions only in their own ADR files. -->
# Software and System Architecture: {{PROJECT_NAME}}

## 1. Document Control
| Field | Value |
|-------|-------|
| Project | {{PROJECT_NAME}} ({{CODE}}) |
| Version | {{X.Y}} |
| Status | {{DRAFT / IN REVIEW / APPROVED}} |
| Prepared by | {{NAME (ROLE)}} |
| Date | {{YYYY-MM-DD}} |
| Input SRS version | {{SRS_BASELINE_VERSION}} |

## 2. Architecture Overview
### 2.1 Purpose and Context
{{WHAT_THE_SYSTEM_DOES_AND_ITS_BOUNDARIES}}

### 2.2 Architecture Style
{{STYLE_AND_WHY e.g. modular monolith, microservices, layered}}

## 3. System Context Diagram
```mermaid
{{MERMAID_DIAGRAM: users, the system, external systems}}
```

## 4. Components
<!-- Component ID: <CODE>-CMP-## . Technology must be listed in section 8. Which SRs each component implements is recorded only in section 14. Origin: NEW (to be built) / EXISTING (already in the code; legacy projects, one or more modules from CODEBASE-BASELINE.md section 4). -->
| Component ID | Name | Responsibility | Technology | Origin |
|--------------|------|----------------|------------|--------|
| {{CODE}}-CMP-{{##}} | {{NAME}} | {{RESPONSIBILITY}} | {{TECHNOLOGY_FROM_SECTION_8}} | {{NEW / EXISTING}} |

## 5. Component Diagram
```mermaid
{{MERMAID_DIAGRAM: components and their interactions, labelled with CMP IDs}}
```

## 6. Key Flows
<!-- One block per important use case whose behaviour spans several components. Flow ID: <CODE>-FLW-## . Zero blocks allowed: then write "N/A - no multi-component flows" here. -->
<!-- repeat min=0 -->
### {{FLOW_ID}}: {{FLOW_NAME}}
| Field | Value |
|-------|-------|
| Use case | {{UC_ID}} |
| Components involved | {{CMP_IDS}} |

```mermaid
{{MERMAID_SEQUENCE_DIAGRAM: participants labelled with CMP / INT IDs, messages in order}}
```
<!-- /repeat -->

## 7. Deployment View
| Environment | Hosting | Components deployed | Notes |
|-------------|---------|---------------------|-------|
| {{DEV / TEST / STAGING / PRODUCTION}} | {{HOSTING}} | {{CMP_IDS}} | {{NOTES or N/A}} |

## 8. Technology Stack
<!-- The single approved list of platforms, frameworks and libraries. Anything not listed here may not be used without updating this section. Licence: prefer open source. Support status: e.g. LTS until <date>, Active, Deprecated. -->
| Layer | Technology | Version | Licence | Support status | Justification |
|-------|------------|---------|---------|----------------|---------------|
| {{LAYER}} | {{TECHNOLOGY}} | {{PINNED_VERSION}} | {{LICENCE}} | {{SUPPORT_STATUS}} | {{JUSTIFICATION}} |

## 9. External Integrations
<!-- Integration ID: <CODE>-INT-## . Which SRs use each integration is recorded only in section 14. Origin: NEW / EXISTING (already in the code; legacy projects). -->
| Integration ID | External system | Direction | Protocol | Data exchanged | Origin |
|----------------|-----------------|-----------|----------|----------------|--------|
| {{CODE}}-INT-{{## or N/A - none}} | {{SYSTEM or N/A}} | {{INBOUND / OUTBOUND / BOTH or N/A}} | {{PROTOCOL or N/A}} | {{DATA or N/A}} | {{NEW / EXISTING or N/A}} |

## 10. Quality Attribute Approach
<!-- One row per non-functional SR and per quality expectation it covers: how the architecture meets it and how that will be verified. -->
| Reference | Quality attribute | Design tactic | Components | Verification |
|-----------|-------------------|---------------|------------|--------------|
| {{NFR SR_ID / QE_ID}} | {{SECURITY / PERFORMANCE / RELIABILITY / USABILITY / COMPLIANCE / SCALABILITY}} | {{TACTIC}} | {{CMP_IDS}} | {{TEST_OR_MEASUREMENT}} |

## 11. Implementation Guardrails
<!-- Binding rules for every SR implementation. An LLM must follow these and must not introduce structure, libraries or patterns not listed here. -->
### 11.1 Module Structure
| Component ID | Repository path | Internal layout |
|--------------|-----------------|-----------------|
| {{CMP_ID}} | {{PATH e.g. src/chat-api/}} | {{LAYOUT e.g. controllers/, services/, repositories/, models/}} |

### 11.2 Dependency Rules
<!-- What may call or import what. Example: "Controllers call services only; services call repositories; repositories are the only code that accesses the database." -->
| # | Rule |
|---|------|
| 1 | {{RULE}} |

### 11.3 Conventions
| Area | Convention |
|------|------------|
| Naming | {{FILES, CLASSES, FUNCTIONS, VARIABLES, DB OBJECTS, API PATHS}} |
| Error handling | {{STANDARD_PATTERN e.g. typed errors mapped to the API error format}} |
| Logging | {{FORMAT, LEVELS, WHAT MUST AND MUST NOT BE LOGGED}} |
| Configuration and secrets | {{WHERE_CONFIG_LIVES, HOW SECRETS ARE INJECTED}} |
| Unit testing | {{FRAMEWORK, FILE LOCATION, COVERAGE REPORT FORMAT (LCOV or Cobertura with methods); NEW/CHANGED CODE: LINE >= 80%, BRANCH >= 70%, FUNCTION >= 80%}} |
| Coding standard | {{REFERENCE_TO_STANDARD_OR_LINTER_CONFIG}} |

### 11.4 Prohibited Practices
| # | Prohibited practice | Reason |
|---|---------------------|--------|
| 1 | {{PRACTICE e.g. secrets in code or config files}} | {{REASON}} |

## 12. Architecture Decisions
<!-- Do not record decisions here. This fixed text stays as is. -->
Architecture decisions are recorded one per file in `docs/specs/design/adr/`
using template TPL-ADR. List them with `python3 scripts/id_registry.py adrs`.
Only ACCEPTED decisions bind implementation; their links to SRs, components and
integrations are recorded in each ADR file.

## 13. Risks and Technical Debt
| # | Risk or debt | Impact | Mitigation |
|---|--------------|--------|------------|
| 1 | {{RISK or N/A - none}} | {{HIGH / MEDIUM / LOW or N/A}} | {{MITIGATION or N/A}} |

## 14. SR Coverage
<!-- The only place SRs are linked to components and integrations (decision links live in the ADR files). One row per approved SR; every approved SR must appear. -->
| SR ID | Component IDs | Integration IDs |
|-------|---------------|-----------------|
| {{SR_ID}} | {{CMP_IDS}} | {{INT_IDS or N/A - none}} |

## 15. Change History
| Version | Date | Change | Author | CR ID |
|---------|------|--------|--------|-------|
| {{X.Y}} | {{YYYY-MM-DD}} | {{CHANGE}} | {{NAME (ROLE)}} | {{CR_ID or N/A - initial}} |
