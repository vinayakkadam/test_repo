<!-- AIDLC-TEMPLATE: TPL-CRS v1.5 | Do not edit this line -->
# TEST-CRS-01: Vendor Onboarding Portal (VOP)

## 1. CRS Summary
| Field | Value |
|-------|-------|
| CRS ID | TEST-CRS-01 |
| Title | Vendor Onboarding Portal (VOP) |
| Version | 0.1 |
| Status | DRAFT |
| Priority | MUST |
| Business owner | Vendor Management Lead |
| Source | Meeting - Vendor Onboarding Kickoff, 08 Dec 2026 |

## 2. Business Objective
Reduce the average time to onboard a new supplier from 21 working days to 7 working days by Q3 2027, while ensuring 100% of onboardings have a complete audit trail and payment rejection rates due to bad bank data fall below 5 per quarter.

## 3. Business Context and Problem Statement
Currently, Northwind Components Ltd. onboards new suppliers through a manual process involving emailed PDF forms, a shared spreadsheet tracker, and manual entry into the ERP vendor master. This manual approach creates four critical problems:
- **Slow cycle time:** Onboarding takes 21 working days on average, delaying urgent purchases.
- **Data quality:** Approximately 18% of vendor master records have missing or mismatched bank, tax, or address data, causing payment rejections.
- **Compliance exposure:** There is no consistent audit trail of who verified tax IDs, bank details, or sanctions screening, which was flagged in the last internal audit.
- **Poor visibility:** Suppliers and requesters chase status by email; Procurement spends roughly 30% of its time on follow-ups.

## 4. Target Users
| Persona | Description | Need |
|---------|-------------|------|
| Requester | Any employee needing a new supplier | Raise onboarding request, track status |
| Supplier contact | External vendor representative | Register, submit data and documents, update profile |
| Procurement reviewer | Vendor Management team | Validate commercial details, coordinate the workflow |
| Compliance reviewer | Compliance team | Review sanctions, certifications and risk flags |
| Finance approver | Accounts Payable | Verify bank and tax details, approve for payment |
| ERP administrator | IT | Maintain integration with the vendor master |
| Auditor | Internal Audit | Read-only access to audit trail and reports |

## 5. Scope
### 5.1 Use Cases
#### TEST-CRS-01-UC01: Request Supplier Onboarding
| Field | Value |
|-------|-------|
| Actor | Requester |
| Goal | Raise a request to onboard a new supplier |
| Trigger | Employee identifies a need for a new supplier |
| Outcome | Onboarding request created and assigned to Procurement |
| Business rules applied | 1 |

| Step | Action |
|------|--------|
| S1 | Requester fills out the onboarding form with business justification and expected annual spend. |

| Flow ID | Branches from step | Condition | Result |
|---------|--------------------|-----------|--------|
| A1 | S1 | Requester has an active account | Requester is redirected to the supplier registration flow |
| E1 | S1 | Requester lacks necessary permissions | Error message displayed; request cannot be submitted |

#### TEST-CRS-01-UC02: Supplier Self-Registration
| Field | Value |
|-------|-------|
| Actor | Supplier contact |
| Goal | Register as a new supplier |
| Trigger | Secure, time-limited invitation link received from Procurement |
| Outcome | Supplier account created and pending approval |
| Business rules applied | 2, 3 |

| Step | Action |
|------|--------|
| S1 | Supplier clicks the invitation link. |
| S2 | System validates the link is active and not expired. |
| S3 | Supplier enters company details. |
| S4 | Supplier enters tax details. |
| S5 | Supplier enters bank details. |
| S6 | Supplier enters contact details. |
| S7 | Supplier uploads required documents (tax certificates, bank letter, ISO certificates, insurance). |
| S8 | System performs automated checks (tax ID format, bank account validation, sanctions screening). |
| S9 | System creates a draft profile. |

| Flow ID | Branches from step | Condition | Result |
|---------|--------------------|-----------|--------|
| A1 | S1 | Link expired | Error message displayed; link can be reissued by Procurement |
| E1 | S8 | Tax ID format invalid | Submission blocked; error message displayed |
| E2 | S8 | Bank account validation failed | Submission blocked; error message displayed |
| E3 | S8 | Sanctions screening match found | Case routed to Compliance; approval blocked |

#### TEST-CRS-01-UC03: Approve Supplier Onboarding
| Field | Value |
|-------|-------|
| Actor | Procurement reviewer, Compliance reviewer, Finance approver |
| Goal | Approve the supplier onboarding request |
| Trigger | Supplier profile submitted and automated checks passed |
| Outcome | Supplier record created in ERP vendor master |
| Business rules applied | 4, 5, 6, 7 |

| Step | Action |
|------|--------|
| S1 | Procurement reviewer reviews commercial details. |
| S2 | Compliance reviewer reviews sanctions and certifications. |
| S3 | Finance approver verifies bank and tax details. |
| S4 | All approvers sign off. |
| S5 | System creates approved vendor record in ERP. |

| Flow ID | Branches from step | Condition | Result |
|---------|--------------------|-----------|--------|
| A1 | S1 | Procurement reviewer unavailable | Case escalated to manager |
| E1 | S2 | Sanctions screening match found | Case routed back to Compliance for review |
| E2 | S3 | Bank details mismatch | Case routed back to Finance for review |
| E3 | S4 | Approver unavailable | Case escalated to manager |

#### TEST-CRS-01-UC04: Update Supplier Profile
| Field | Value |
|-------|-------|
| Actor | Supplier contact |
| Goal | Update bank, address, or contact details |
| Trigger | Supplier logs into the portal |
| Outcome | Profile updated and re-approval triggered |
| Business rules applied | 5, 6, 7, 8 |

| Step | Action |
|------|--------|
| S1 | Supplier logs into the portal. |
| S2 | Supplier selects "Update Profile". |
| S3 | Supplier updates bank, address, or contact details. |
| S4 | System validates changes. |
| S5 | System triggers re-approval workflow. |

| Flow ID | Branches from step | Condition | Result |
|---------|--------------------|-----------|--------|
| E1 | S4 | New bank details do not match existing record | Error message displayed; update blocked |
| E2 | S5 | Finance approver unavailable | Case escalated to manager |

### 5.2 Other In-Scope Items
| Item ID | Item | Type |
|---------|------|------|
| TEST-CRS-01-IS01 | Audit log and standard reports | REPORT |

### 5.3 Out of Scope
| # | Item | Reason |
|---|------|-------|
| 1 | Purchase orders, invoicing and payment processing | Out of scope for Release 1 |
| 2 | Supplier performance scoring and contract management | Out of scope for Release 1 |
| 3 | Migration cleanup of the full legacy vendor master | Separate data project |
| 4 | Mobile native apps | The portal will be responsive web only |

## 6. Success Criteria
| # | Criterion | Measure | Target |
|---|-----------|---------|--------|
| 1 | Reduce supplier onboarding cycle time | Portal workflow timestamps | 7 working days |
| 2 | Improve vendor master data quality | Monthly data-quality report | Under 2% records with errors |
| 3 | Reduce payment rejections caused by bad bank data | Finance AP exception log | Under 5 per quarter |
| 4 | Provide a complete audit trail for every approval | Internal audit sample | 100% of onboardings |
| 5 | Cut Procurement time spent on follow-ups | Time survey, quarterly | Under 10% of team time |
| 6 | Raise supplier satisfaction with onboarding | Post-onboarding survey | CSAT 4.0 / 5 or higher |

## 7. Business Rules
| # | Rule |
|---|------|
| 1 | Request form saves with mandatory fields; a unique request number is generated. |
| 2 | Link expires after 14 days; expired links can be reissued by Procurement. |
| 3 | Supplier can leave and resume; all mandatory fields validated before submit. |
| 4 | Required document list changes by type/country; PDF, JPG, PNG up to 10 MB each. |
| 5 | Invalid formats are blocked at entry; bank validation result is stored on the record. |
| 6 | Screening runs on submit; any match routes the case to Compliance and blocks approval. |
| 7 | Each approver can approve, reject or return for correction with a mandatory comment. |
| 8 | Vendor record and ERP vendor number created within 15 minutes of final approval. |
| 9 | Audit log is read-only and exportable; retained for 7 years. |
| 10 | Bank changes always require Finance re-approval before taking effect in ERP. |

## 8. Quality and Compliance Expectations
| QE ID | Category | Expectation | Measure or reference |
|-------|----------|-------------|----------------------|
| TEST-CRS-01-QE01 | Security | Internal users sign in with company SSO; suppliers use email plus one-time passcode. | N/A |
| TEST-CRS-01-QE02 | Security | Bank and tax data encrypted at rest and in transit (TLS 1.2+); bank numbers masked on screen except to Finance. | N/A |
| TEST-CRS-01-QE03 | Access control | Role-based access; users see only the requests their role permits. | N/A |
| TEST-CRS-01-QE04 | Availability | 99.5% uptime during business hours (Mon–Fri, 08:00–20:00 IST). | N/A |
| TEST-CRS-01-QE05 | Performance | Pages load in under 3 seconds for 95% of requests at 200 concurrent users. | N/A |
| TEST-CRS-01-QE06 | Scalability | Supports 3,000 active suppliers and 150 new onboardings per month without redesign. | N/A |
| TEST-CRS-01-QE07 | Usability and accessibility | Supplier can complete registration in under 30 minutes; WCAG 2.1 AA accessible. | N/A |
| TEST-CRS-01-QE08 | Data retention | Records and audit logs retained for 7 years, then archived per records policy. | N/A |
| TEST-CRS-01-QE09 | Privacy and compliance | Personal data handled in line with applicable data-protection law (e.g. India DPDP Act, GDPR for EU suppliers). | N/A |
| TEST-CRS-01-QE10 | Localisation | English at launch; date, currency and address formats by supplier country. | N/A |

## 9. Dependencies
| Depends on | Type | Description |
|------------|------|-------------|
| ERP Vendor Master API | EXTERNAL SYSTEM | API for creating and updating vendor master records. |
| Sanctions-screening service | EXTERNAL SYSTEM | Subscription procured by Compliance. |
| Bank account validation service | EXTERNAL SYSTEM | Service procured by Finance. |
| HR System | EXTERNAL SYSTEM | Approval roles and delegations already defined. |
| Identity team | TEAM | SSO configuration. |
| ERP integration team | TEAM | Availability for build and testing. |

## 10. Assumptions and Constraints
| Type | Description |
|------|-------------|
| ASSUMPTION | The ERP exposes an API for creating and updating vendor master records. |
| ASSUMPTION | Suppliers have email access and can upload scanned documents. |
| ASSUMPTION | Approval roles and delegations are already defined in the HR system. |
| CONSTRAINT | Budget is capped at the approved FY27 allocation; no new ERP licences. |
| CONSTRAINT | Go-live must avoid the year-end financial close window (15 Mar – 15 Apr). |
| CONSTRAINT | Hosting must use the company's approved cloud tenancy. |

## 11. Risks
| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| ERP integration takes longer than planned | MEDIUM | HIGH | Start integration spike in week 1; fall back to a validated CSV upload for go-live. |
| Suppliers resist using a portal | MEDIUM | MEDIUM | Short guide and video; Procurement helpdesk for first 3 months. |
| Poor legacy data pollutes the new process | HIGH | MEDIUM | Run the separate data-cleanup project in parallel; validate on every profile update. |
| Approvers become a bottleneck | MEDIUM | HIGH | SLA reminders, escalation and delegation rules (BR-13). |
| Third-party screening or bank validation services unavailable | LOW | HIGH | Queue and retry; manual-check path with audit log entry. |

## 12. Open Questions
| Question ID | Question | Raised to | Status | Answer |
|-------------|----------|-----------|--------|--------|
| TEST-CRS-01-Q01 | Which specific ERP system is currently in use? | IT Director | OPEN | N/A |
| TEST-CRS-01-Q02 | What is the exact format of the tax IDs used by suppliers? | Compliance Manager | OPEN | N/A |
| TEST-CRS-01-Q03 | Which sanctions screening service will be used? | Compliance Manager | OPEN | N/A |
| TEST-CRS-01-Q04 | What is the current data retention policy for audit logs? | IT Director | OPEN | N/A |
| TEST-CRS-01-Q05 | Are there any specific compliance regulations that apply to the supplier onboarding process? | Compliance Manager | OPEN | N/A |

## 13. Change History
| Version | Date | Change | Author | CR ID |
|---------|------|--------|--------|-------|
| 0.1 | 08 Dec 2026 | Initial draft for review | vinayak Kadam | N/A - initial |
