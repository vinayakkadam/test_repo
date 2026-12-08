<!-- AIDLC-TEMPLATE: TPL-SR v2.4 | Do not edit this line -->
<!-- WRITE FOR AN LLM TO IMPLEMENT AND TEST WITHOUT GUESSING.
- Use concrete values. Never use "fast", "quickly", "user-friendly", "intuitive", "appropriate", "robust", "efficient", "seamless", "easy", "reasonable", "sufficient", "as needed" or "etc." unless the same row gives a number.
- Cite CRS rules, other SRs and design by ID. Never copy their content.
- Every Source ID and every B, ER and VR item must be covered by at least one acceptance criterion (Covers column).
- A functional SR needs at least one NEGATIVE acceptance criterion.
- The SR cannot be approved while any question is OPEN or any assumption is UNCONFIRMED.
- SRs carry no priority: it is set in Phase 2 planning (default: the CRS's priority).
- Change type: NEW for behaviour the system does not have yet; CHANGE (legacy projects only) when the SR changes behaviour the existing code already has. A CHANGE SR states the current behaviour in section 3 and describes only the new behaviour everywhere else.
- Several actors share one SR only if the system behaves identically for all of them (same behaviour, data, permissions and errors); otherwise write one SR per actor. -->
# {{SR_ID}}: {{SR_TITLE}}

## 1. Requirement Summary
| Field | Value |
|-------|-------|
| SR ID | {{CODE}}-SR-{{CRS##}}-{{###}} |
| Title | {{SR_TITLE}} |
| Version | {{X.Y}} |
| Status | {{DRAFT / IN REVIEW / APPROVED / CHANGED (CR-###) / DROPPED}} |
| Parent CRS | {{CRS_ID}} |
| Type | {{FUNCTIONAL / NON-FUNCTIONAL}} |
| Change type | {{NEW / CHANGE}} |
| Category | {{FUNCTIONAL: FEATURE / INTEGRATION / DATA / REPORTING; NON-FUNCTIONAL: SECURITY / PERFORMANCE / RELIABILITY / USABILITY / COMPLIANCE / SCALABILITY}} |
| Complexity | {{LOW / MEDIUM / HIGH}} |
| Complexity rationale | {{ONE_LINE_WHY}} |
| Source | {{FULL IDS SEPARATED BY "; " - use case steps/flows, IS or QE (e.g. CHATBOT-CRS-03-UC01-S3; CHATBOT-CRS-03-UC01-E1)}} |

## 2. Requirement Statement
<!-- One sentence starting "The system shall". One behaviour only. -->
{{THE_SYSTEM_SHALL_...}}

## 3. Context
| Field | Value |
|-------|-------|
| Actors | {{ACTORS separated by "; ", main actor first (e.g. Customer; Support agent) / N/A - non-functional}} |
| User story | {{As a <actor from the use case>, I want <capability> so that <benefit> / N/A - non-functional}} |
| Why it matters | {{ONE_LINE_BUSINESS_REASON}} |
| Current behaviour | {{CHANGE: what the existing system does today, citing the module (MOD-## from CODEBASE-BASELINE.md) or design items / N/A - new behaviour}} |

## 4. Scope Boundaries
### 4.1 Included
| # | Included in this SR |
|---|---------------------|
| 1 | {{ITEM}} |

### 4.2 Not Included
<!-- Anything a developer might reasonably assume is part of this SR but is not. Handled by: an SR ID, "Out of project scope", or "Phase 3 detailed design". -->
| # | Not included | Handled by |
|---|--------------|------------|
| 1 | {{ITEM or N/A - none}} | {{SR_ID / OUT OF PROJECT SCOPE / PHASE 3 DETAILED DESIGN or N/A}} |

## 5. Preconditions
| # | Precondition |
|---|--------------|
| 1 | {{SYSTEM_OR_USER_STATE_REQUIRED_BEFORE_THE_BEHAVIOUR or N/A - none}} |

## 6. Behaviour
<!-- What the system does, in order. ID: B1, B2 ... Each row cites the Source ID it implements (must be listed in section 1 Source). Non-functional SR with no behaviour: one row "N/A - non-functional". -->
| ID | System behaviour | Implements source |
|----|------------------|-------------------|
| {{B1 or N/A - non-functional}} | {{WHAT_THE_SYSTEM_DOES or N/A}} | {{SOURCE_ID or N/A}} |

## 7. Error and Alternate Handling
<!-- Every condition under which the normal behaviour cannot complete. ID: ER1, ER2 ... User-facing message: its meaning now; exact text is fixed in detailed design. -->
| ID | Condition | System response | User-facing message |
|----|-----------|-----------------|---------------------|
| {{ER1 or N/A - none}} | {{CONDITION or N/A}} | {{RESPONSE or N/A}} | {{MESSAGE_MEANING / NONE - not shown to user or N/A}} |

## 8. Data
<!-- Every data item this SR reads or produces, at business level. Constraints: length, range, format, allowed values. -->
| Field | Direction | Type | Required | Constraints | Valid example | Invalid example |
|-------|-----------|------|----------|-------------|---------------|-----------------|
| {{FIELD or N/A - no data}} | {{IN / OUT / IN-OUT or N/A}} | {{TEXT / NUMBER / DATE / BOOLEAN / LIST / ... or N/A}} | {{YES / NO or N/A}} | {{CONSTRAINTS or N/A}} | {{VALID_VALUE or N/A}} | {{INVALID_VALUE or N/A}} |

## 9. Validations and Rules
<!-- ID: VR1, VR2 ... Origin: SR-specific, or "CRS rule <n> of <CRS ID>" (cite, do not copy the CRS's wording). -->
| ID | Rule | Origin |
|----|------|--------|
| {{VR1 or N/A - none}} | {{RULE or N/A}} | {{SR-SPECIFIC / CRS RULE n OF CRS_ID or N/A}} |

## 10. Acceptance Criteria
<!-- AC ID: <SR ID>-AC## . Covers: the B, ER, VR and Source IDs this criterion verifies, separated by "; ". Type: POSITIVE / NEGATIVE / BOUNDARY. Use literal values in Given / When / Then. -->
| AC ID | Covers | Type | Given | When | Then |
|-------|--------|------|-------|------|------|
| {{SR_ID}}-AC01 | {{IDS}} | {{POSITIVE / NEGATIVE / BOUNDARY}} | {{PRECONDITION_WITH_VALUES}} | {{ACTION_WITH_VALUES}} | {{EXPECTED_RESULT_WITH_VALUES}} |

## 11. Non-Functional Constraints
<!-- Only constraints specific to this SR. Shared needs live in their own non-functional SR, listed under Dependencies. -->
| Requirement | Threshold | How to verify |
|-------------|-----------|---------------|
| {{REQUIREMENT or N/A - none}} | {{MEASURABLE_THRESHOLD or N/A}} | {{TEST_OR_MEASUREMENT or N/A}} |

## 12. Dependencies
<!-- Dependency: HARD (needs the other SR's working code merged to dev), CONTRACT (needs only the approved interface; can be built against a mock), EXTERNAL MILESTONE (needs something outside the team by a date, e.g. sandbox access, another team's release). -->
| Depends on | Type | Dependency | What is needed |
|------------|------|------------|----------------|
| {{ID_OR_NAME or N/A - none}} | {{SR / CRS / EXTERNAL SYSTEM / DATA or N/A}} | {{HARD / CONTRACT / EXTERNAL MILESTONE or N/A}} | {{WHAT_IS_NEEDED or N/A}} |

## 13. Assumptions and Open Questions
<!-- Type QUESTION: status OPEN / ANSWERED. Type ASSUMPTION: status UNCONFIRMED / CONFIRMED. Resolution: the answer, or who confirmed and when. -->
| ID | Type | Description | Owner | Status | Resolution |
|----|------|-------------|-------|--------|------------|
| {{Q1 / A1 or N/A - none}} | {{QUESTION / ASSUMPTION or N/A}} | {{DESCRIPTION or N/A}} | {{NAME (ROLE) or N/A}} | {{OPEN / ANSWERED / UNCONFIRMED / CONFIRMED or N/A}} | {{RESOLUTION or N/A}} |

## 14. Change History
| Version | Date | Change | Author | CR ID |
|---------|------|--------|--------|-------|
| {{X.Y}} | {{YYYY-MM-DD}} | {{CHANGE}} | {{NAME (ROLE)}} | {{CR_ID or N/A - initial}} |
