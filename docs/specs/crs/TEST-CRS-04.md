<!-- AIDLC-TEMPLATE: TPL-CRS v1.5 | Do not edit this line -->
# TEST-CRS-04: VOP-03: Automate Supplier Data Validation and Sanctions Screening

## 1. CRS Summary
| Field | Value |
|-------|-------|
| CRS ID | TEST-CRS-04 |
| Title | VOP-03: Automate Supplier Data Validation and Sanctions Screening |
| Version | 0.1 |
| Status | DRAFT |
| Priority | MUST |
| Business owner | vinayak Kadam (PROJECT LEADER) |
| Source | CLIENT DOCUMENT: 2026-12-08-business-requirements-document-vendor-onboarding-portal-samp.docx |

## 2. Business Objective
Automate the validation of supplier bank and tax data and screen all suppliers against sanctions and watch lists to reduce payment rejections, ensure compliance, and improve data quality in the vendor master.

## 3. Business Context and Problem Statement
Currently, supplier onboarding relies on manual email exchanges and spreadsheet tracking, leading to slow cycle times (21 working days), poor data quality (18% error rate in vendor master), and compliance exposure due to a lack of consistent audit trails for tax IDs, bank details, and sanctions screening. This CRS addresses the need to automate checks and screening to mitigate these risks and improve process efficiency.

## 4. Target Users
| Persona | Description | Need |
|---------|-------------|------|
| Supplier contact | External vendor representative | Ability to submit data and documents online and receive automated validation results. |
| Compliance reviewer | Compliance team member | Ability to view automated sanctions screening results and risk flags before manual review. |
| Finance approver | Accounts Payable team | Ability to view validated bank and tax details before approving for payment. |

## 5. Scope
### 5.1 Use Cases
<!-- repeat min=0 -->
#### TEST-CRS-04-UC01: Automate Tax ID and Bank Account Validation
| Field | Value |
|-------|-------|
| Actor | SYSTEM |
| Goal | Validate supplier-provided tax ID format and bank account details against defined rules. |
| Trigger | Supplier submits registration form with tax and bank details. |
| Outcome | Validation results (Pass/Fail) are recorded on the supplier record. |

| Step | Action |
|------|--------|
| S1 | System receives tax ID and bank account number from the submission. |

| Flow ID | Branches from step | Condition | Result |
|---------|--------------------|-----------|--------|
| A1 | S1 | Tax ID format invalid | Validation result: FAIL; Error message displayed to supplier. |
| E1 | S1 | Bank account number invalid (e.g., insufficient digits, invalid routing) | Validation result: FAIL; Error message displayed to supplier. |
| E2 | S1 | Tax ID format valid but bank account invalid | Validation result: PARTIAL; Tax ID accepted, bank details rejected. |
| E3 | S1 | Tax ID format valid and bank account valid | Validation result: PASS; Record marked as validated. |
<!-- /repeat -->

#### TEST-CRS-04-UC02: Screen Supplier Against Sanctions and Watch Lists
| Field | Value |
|-------|-------|
| Actor | SYSTEM |
| Goal | Screen supplier name and address against external sanctions and watch lists. |
| Trigger | Supplier submits registration form. |
| Outcome | Screening result (Clear/Match/Partial) is recorded and the case status is updated. |

| Step | Action |
|------|--------|
| S1 | System extracts supplier name and address from the submission. |
| S2 | System sends supplier details to the external sanctions-screening service. |
| S3 | System receives screening results and matches against internal watch lists. |
| S4 | System records the match status (Clear, Match, Partial) and risk score. |

| Flow ID | Branches from step | Condition | Result |
|---------|--------------------|-----------|--------|
| E1 | S4 | Match found (High confidence) | Case status updated to "Sanctioned"; Approval blocked; Case routed to Compliance for immediate review. |
| E2 | S4 | Partial match found (Low confidence) | Case status updated to "Review Required"; Flagged for Compliance review. |
| E3 | S4 | No match found | Screening result recorded as "Clear"; Case proceeds to next approval step. |
<!-- /repeat -->

### 5.2 Other In-Scope Items
| Item ID | Item | Type |
|---------|------|------|
| TEST-CRS-04-IS01 | Automated validation service integration | BATCH |
| TEST-CRS-04-IS02 | Sanctions screening service integration | EXTERNAL API |
| TEST-CRS-04-IS03 | Audit log entry for validation and screening results | LOG |

### 5.3 Out of Scope
| # | Item | Reason |
|---|------|-------|
| 1 | Manual entry of tax or bank data by Procurement | Automation is the primary objective. |
| 2 | Screening of historical suppliers not in the new registration flow | Out of scope for this release; covered by existing compliance processes. |
| 3 | Payment processing or reconciliation | Covered by other CRSs (e.g., VOP-04). |

## 6. Success Criteria
| # | Criterion | Measure | Target |
|---|-----------|---------|--------|
| 1 | Tax ID and Bank Validation Accuracy | Percentage of valid submissions that pass validation | 100% of valid submissions pass; 0% of invalid submissions pass. |
| 2 | Sanctions Screening Accuracy | Percentage of flagged suppliers that are correctly identified | 100% of high-confidence matches flagged; 0% false positives (no matches flagged). |
| 3 | Validation and Screening Turnaround Time | Time from submission to result availability | < 2 minutes for automated results. |
| 4 | Compliance Audit Trail Completeness | Percentage of records with complete audit logs | 100% of onboardings have audit log entries for validation and screening. |

## 7. Business Rules
| # | Rule |
|---|------|
| 1 | Tax ID format must match the country-specific pattern defined in the system configuration. |
| 2 | Bank account number must pass format validation and, if applicable, external validation service check. |
| 3 | Sanctions screening must run for every new supplier registration. |
| 4 | If a match is found (High confidence), the supplier cannot be approved until the match is resolved. |
| 5 | If a partial match is found, the case must be routed to Compliance for manual review. |
| 6 | Validation and screening results must be logged in the audit trail with timestamp and user ID. |
| 7 | Suppliers with failed validation or high-confidence sanctions matches cannot proceed to the next approval step. |

## 8. Quality and Compliance Expectations
| QE ID | Category | Expectation | Measure or reference |
|-------|----------|-------------|----------------------|
| TEST-CRS-04-QE01 | Security | Bank and tax data must be encrypted at rest and in transit. | TLS 1.2+; AES-256 encryption. |
| TEST-CRS-04-QE02 | Privacy and compliance | Personal data (tax ID, bank details) must be handled in line with applicable data-protection law (e.g., India DPDP Act, GDPR). | Compliance with DPDP Act/GDPR; data minimization principles. |
| TEST-CRS-04-QE03 | Accuracy | Validation and screening results must be accurate and reliable. | Accuracy measured against known test cases; 100% pass rate for valid data. |

## 9. Dependencies
| Depends on | Type | Description |
|------------|------|-------------|
| TEST-CRS-04-UC01 | CRS | Tax ID and Bank Account Validation |
| TEST-CRS-04-UC02 | CRS | Screen Supplier Against Sanctions and Watch Lists |
| TEST-CRS-04-IS01 | IS | Automated validation service integration |
| TEST-CRS-04-IS02 | IS | Sanctions screening service integration |
| TEST-CRS-04-IS03 | IS | Audit log entry for validation and screening results |
| N/A - none | N/A | N/A |

## 10. Assumptions and Constraints
| Type | Description |
|------|-------------|
| ASSUMPTION | The external sanctions-screening service is available and accessible. |
| ASSUMPTION | The bank account validation service is available and accessible. |
| ASSUMPTION | The ERP system supports the creation of vendor master records via API. |
| CONSTRAINT | Budget is capped at the approved FY27 allocation; no new ERP licences. |
| CONSTRAINT | Go-live must avoid the year-end financial close window (15 Mar – 15 Apr). |
| CONSTRAINT | Hosting must use the company's approved cloud tenancy. |

## 11. Risks
| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| R-01 | Third-party screening or bank validation services unavailable | High | Queue and retry; manual-check path with audit log entry. |
| R-02 | Poor legacy data pollutes the new process | High | Run the separate data-cleanup project in parallel; validate on every profile update. |
| R-03 | False positives in sanctions screening | Medium | Implement partial match handling; route to Compliance for manual review. |
| R-04 | Suppliers resist using automated validation | Medium | Provide short guide and video; Procurement helpdesk for first 3 months. |

## 12. Open Questions
| Question ID | Question | Raised to | Status | Answer |
|-------------|----------|-----------|--------|--------|
| TEST-CRS-04-Q01 | Which specific sanctions lists should be screened against? | Compliance Manager | OPEN | N/A |
| TEST-CRS-04-Q02 | What is the acceptable threshold for partial matches in sanctions screening? | Compliance Manager | OPEN | N/A |
| TEST-CRS-04-Q03 | How should failed validation attempts be communicated to the supplier? | Vendor Management Lead | OPEN | N/A |
| TEST-CRS-04-Q04 | What is the data retention period for validation and screening logs? | Compliance Manager | OPEN | N/A |

## 13. Change History
| Version | Date | Change | Author | CR ID |
|---------|------|--------|--------|-------|
| 0.1 | 2026-12-08 | Initial draft for review | vinayak Kadam | N/A - initial |
