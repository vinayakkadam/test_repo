<!-- AIDLC-TEMPLATE: TPL-CRS v1.5 | Do not edit this line -->
# TEST-CRS-06: VOP-05: Provide Self-Service Supplier Profile Management and Status Visibility

## 1. CRS Summary
| Field | Value |
|-------|-------|
| CRS ID | TEST-CRS-06 |
| Title | VOP-05: Provide Self-Service Supplier Profile Management and Status Visibility |
| Version | 0.1 |
| Status | DRAFT |
| Priority | {{MUST / SHOULD / COULD / WON'T}} |
| Business owner | {{NAME (ROLE)}} |
| Source | {{CLIENT DOCUMENT / MEETING / PERSON, with date}} |

## 2. Business Objective
<!-- The business outcome this CRS delivers, in the client's terms. Must be measurable through section 7. -->
{{ONE_OR_TWO_SENTENCES_ON_THE_BUSINESS_OUTCOME}}

## 3. Business Context and Problem Statement
{{BACKGROUND, CURRENT_PROBLEM AND WHO_IT_AFFECTS}}

## 4. Target Users
| Persona | Description | Need |
|---------|-------------|------|
| {{PERSONA}} | {{DESCRIPTION}} | {{NEED}} |

## 5. Scope
<!-- In-scope work is described ONLY as use cases (5.1) plus non-interactive items (5.2). Do not repeat a use case as a capability list, and do not restate business rules: cite their numbers from section 7. A use case spanning several CRSs is owned by one CRS; the others reference its UC ID under Dependencies. -->
### 5.1 Use Cases
<!-- Repeat the block below once per use case. A CRS may have zero use cases ONLY if section 5.2 has at least one item; then write "N/A - no use cases; scope covered by 5.2 Other In-Scope Items" here and omit the block. UC ID: <CRS ID>-UC## . Actor may be a user role, an external system or a scheduler. Main flow: at most 7 high-level steps; detailed behaviour belongs in SR acceptance criteria. -->
<!-- repeat min=0 -->
#### {{UC_ID}}: {{UC_NAME}}
| Field | Value |
|-------|-------|
| Actor | {{USER ROLE / EXTERNAL SYSTEM / SCHEDULER}} |
| Goal | {{WHAT_THE_ACTOR_WANTS_TO_ACHIEVE}} |
| Trigger | {{WHAT_STARTS_IT}} |
| Outcome | {{END_STATE_ON_SUCCESS}} |
| Business rules applied | {{RULE NUMBERS FROM SECTION 7 or N/A - none}} |

| Step | Action |
|------|--------|
| S1 | {{ACTOR_OR_SYSTEM_ACTION}} |

| Flow ID | Branches from step | Condition | Result |
|---------|--------------------|-----------|--------|
| {{A1 (alternate) / E1 (exception) or N/A - none}} | {{STEP_ID or N/A}} | {{CONDITION or N/A}} | {{RESULT or N/A}} |
<!-- /repeat -->

### 5.2 Other In-Scope Items
<!-- Only work that is not an actor-driven use case: data migration, batch jobs, reports, housekeeping. Item ID: <CRS ID>-IS## -->
| Item ID | Item | Type |
|---------|------|------|
| TEST-CRS-06-IS{{## or N/A - none}} | {{ITEM or N/A}} | {{MIGRATION / BATCH / REPORT / HOUSEKEEPING / OTHER or N/A}} |

### 5.3 Out of Scope
| # | Item | Reason |
|---|------|--------|
| 1 | {{ITEM or N/A - none}} | {{REASON or N/A}} |

## 6. Success Criteria
<!-- At least one criterion must measure the Business Objective in section 2, with a target value and date. -->
| # | Criterion | Measure | Target |
|---|-----------|---------|--------|
| 1 | {{CRITERION}} | {{MEASURE}} | {{TARGET}} |

## 7. Business Rules
| # | Rule |
|---|------|
| 1 | {{RULE or N/A - none}} |

## 8. Quality and Compliance Expectations
<!-- Business-level quality needs, in the client's terms. ID: <CRS ID>-QE## . Each one must be covered by at least one non-functional SR in Stage 2. Category: Performance / Security / Privacy and compliance / Availability / Usability and accessibility / Scalability / Other -->
| QE ID | Category | Expectation | Measure or reference |
|-------|----------|-------------|----------------------|
| TEST-CRS-06-QE{{## or N/A - none}} | {{CATEGORY or N/A}} | {{EXPECTATION or N/A}} | {{MEASURE, STANDARD OR REGULATION or N/A}} |

## 9. Dependencies
| Depends on | Type | Description |
|------------|------|-------------|
| {{ID_OR_NAME or N/A - none}} | {{CRS / EXTERNAL SYSTEM / DATA / TEAM or N/A}} | {{DESCRIPTION or N/A}} |

## 10. Assumptions and Constraints
| Type | Description |
|------|-------------|
| {{ASSUMPTION / CONSTRAINT or N/A}} | {{DESCRIPTION or N/A - none}} |

## 11. Risks
| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| {{RISK or N/A - none}} | {{HIGH / MEDIUM / LOW or N/A}} | {{HIGH / MEDIUM / LOW or N/A}} | {{MITIGATION or N/A}} |

## 12. Open Questions
| Question ID | Question | Raised to | Status | Answer |
|-------------|----------|-----------|--------|--------|
| TEST-CRS-06-Q{{##}} | {{QUESTION or N/A - none}} | {{NAME (ROLE) or N/A}} | {{OPEN / ANSWERED or N/A}} | {{ANSWER or N/A}} |

## 13. Change History
| Version | Date | Change | Author | CR ID |
|---------|------|--------|--------|-------|
| {{X.Y}} | {{YYYY-MM-DD}} | {{CHANGE}} | {{NAME (ROLE)}} | {{CR_ID or N/A - initial}} |
