<!-- AIDLC-TEMPLATE: TPL-ADR v1.1 | Do not edit this line -->
<!-- One file per decision: docs/specs/design/adr/<ADR ID>.md . Get the ID from: python3 scripts/id_registry.py next --type ADR
Once ACCEPTED, the content is never edited. Only the Status may later change to SUPERSEDED BY <ADR ID>, with a Change History row. A changed decision is a new ADR that supersedes this one.
Only ACCEPTED decisions bind implementation. -->
# {{ADR_ID}}: {{DECISION_TITLE}}

## 1. Decision Summary
| Field | Value |
|-------|-------|
| ADR ID | {{CODE}}-ADR-{{###}} |
| Title | {{DECISION_TITLE}} |
| Status | {{PROPOSED / ACCEPTED / REJECTED / SUPERSEDED BY ADR_ID}} |
| Date | {{YYYY-MM-DD}} |
| Decided by | {{NAME (ROLE)}} |
| Supersedes | {{ADR_ID or N/A - none}} |
| Related SRs | {{SR_IDS separated by "; " or N/A - none}} |
| Affected components | {{CMP_IDS or N/A - none}} |
| Affected integrations | {{INT_IDS or N/A - none}} |

## 2. Context
<!-- The problem and the forces at play: requirements, constraints, quality expectations. -->
{{PROBLEM_AND_FORCES}}

## 3. Options Considered
| Option | Description | Pros | Cons |
|--------|-------------|------|------|
| {{A}} | {{DESCRIPTION}} | {{PROS}} | {{CONS}} |

## 4. Decision
{{THE_CHOSEN_OPTION_IN_ONE_OR_TWO_SENTENCES}}

## 5. Rationale
{{WHY_THIS_OPTION_OVER_THE_OTHERS}}

## 6. Consequences
| Type | Consequence |
|------|-------------|
| {{POSITIVE / NEGATIVE / FOLLOW-UP}} | {{CONSEQUENCE}} |

## 7. Architecture Updates Required
<!-- Changes this decision requires in ARCHITECTURE.md (e.g. section 8 add a technology, section 11 add a guardrail). After Stage 3 approval, a non-N/A row requires a change request on ARCHITECTURE.md. -->
| Architecture section | Change |
|----------------------|--------|
| {{SECTION or N/A - none}} | {{CHANGE or N/A}} |

## 8. Change History
| Version | Date | Change | Author | CR ID |
|---------|------|--------|--------|-------|
| {{X.Y}} | {{YYYY-MM-DD}} | {{CHANGE}} | {{NAME (ROLE)}} | {{CR_ID or N/A - initial}} |
