<!-- AIDLC-TEMPLATE: TPL-SECPOLICY v1.0 | Do not edit this line -->
<!-- Security rules enforced by the AI code review before every pull request (Phase 3), in addition to the security scanners.
ORG file: tools/aidlc/review/SECURITY-POLICY.md (shipped with the skill; Rule IDs SEC-##).
PROJECT file (optional): docs/review/policy/PROJECT-SECURITY-POLICY.md (Rule IDs PSEC-##), e.g. client or regulatory rules. A project file may ADD rules and make org rules STRICTER (section 3); it can never remove or weaken an org rule.
Severity: BLOCKER / MAJOR / MINOR / INFO. Waiving a BLOCKER or MAJOR security finding needs the Tech Leader AND the Project Manager. Changes: reviewed by the Tech Leader, approved by the Project Manager. -->
# Security Policy: {{ORG / PROJECT_NAME}}

## 1. Document Control
| Field | Value |
|-------|-------|
| Scope | {{ORG / PROJECT}} |
| Version | {{X.Y}} |
| Status | {{DRAFT / IN REVIEW / APPROVED}} |
| Owner | {{NAME (ROLE)}} |
| Date | {{YYYY-MM-DD}} |

## 2. Rules
| Rule ID | Area | Rule | Severity | Reference | How to check |
|---------|------|------|----------|-----------|--------------|
| {{SEC-## / PSEC-##}} | {{AREA}} | {{WHAT_MUST_BE_TRUE}} | {{BLOCKER / MAJOR / MINOR / INFO}} | {{STANDARD e.g. OWASP ASVS V5.3.4 or N/A - internal}} | {{HOW_TO_CHECK}} |

## 3. Stricter Severity for Org Rules
<!-- Project file only. Org file: one row "N/A - org file". Project severity must be higher than the org severity. -->
| Rule ID | Org severity | Project severity | Reason |
|---------|--------------|------------------|--------|
| {{SEC-## or N/A - none / N/A - org file}} | {{SEVERITY or N/A}} | {{SEVERITY or N/A}} | {{REASON or N/A}} |

## 4. Change History
| Version | Date | Change | Author | CR ID |
|---------|------|--------|--------|-------|
| {{X.Y}} | {{YYYY-MM-DD}} | {{CHANGE}} | {{NAME (ROLE)}} | {{N/A - review rules}} |
