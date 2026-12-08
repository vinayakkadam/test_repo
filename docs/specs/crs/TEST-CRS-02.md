<!-- AIDLC-TEMPLATE: TPL-CRS v1.5 | Do not edit this line -->
# TEST-CRS-02: VOP-01: Implement Self-Service Vendor Onboarding Portal

## 1. CRS Summary
| Field | Value |
|-------|-------|
| CRS ID | TEST-CRS-02 |
| Title | VOP-01: Implement Self-Service Vendor Onboarding Portal |
| Version | 0.1 |
| Status | DRAFT |
| Priority | MUST |
| Business owner | Vendor Management Lead |
| Source | CLIENT DOCUMENT: 2026-12-08-business-requirements-document-vendor-onboarding-portal-samp.docx |

## 2. Business Objective
Northwind will replace its email-and-spreadsheet supplier onboarding with a self-service web portal, cutting average onboarding time from 21 days to 7 days by Q3 2027. Suppliers will register, upload documents and track status online, while Procurement, Finance and Compliance review and approve in a single tracked workflow.

## 3. Business Context and Problem Statement
Today a new supplier is onboarded through emailed PDF forms, a shared spreadsheet tracker and manual entry into the ERP vendor master. This creates four problems:
- **Slow cycle time:** onboarding takes 21 working days on average; urgent purchases are delayed or bypass the process.
- **Data quality:** about 18% of vendor master records have missing or mismatched bank, tax or address data, causing payment rejections.
- **Compliance exposure:** there is no consistent audit trail of who verified tax IDs, bank details or sanctions screening, which was flagged in the last internal audit.
- **Poor visibility:** suppliers and requesters chase status by email; Procurement spends roughly 30% of its time on follow-ups.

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
#### TEST-CRS-02-UC01: Request New Supplier Onboarding
| Field | Value |
|-------|-------|
| Actor | Requester |
| Goal | Raise a request to onboard a new supplier, stating business justification and expected annual spend |
| Trigger | Employee identifies a need for a new supplier |
| Outcome | A new onboarding case is created in the portal with a unique request number |
| Business rules applied | N/A - none |

| Step | Action |
|------|--------|
| S1 | Requester fills the online request form with mandatory fields |

| Flow ID | Branches from step | Condition | Result |
|---------|--------------------|-----------|--------|
| N/A - none | N/A | N/A | N/A |

#### TEST-CRS-02-UC02: Supplier Self-Registration
| Field | Value |
|-------|-------|
| Actor | Supplier contact |
| Goal | Register as a new supplier via a secure invitation link |
| Trigger | Procurement or Requester issues a secure, time-limited registration link |
| Outcome | Supplier account is created and they can access the onboarding portal |
| Business rules applied | N/A - none |

| Step | Action |
|------|--------|
| S1 | Supplier clicks the secure link |
| S2 | System validates link expiry and issues a one-time passcode if needed |
| S3 | Supplier enters company and contact details |

| Flow ID | Branches from step | Condition | Result |
|---------|--------------------|-----------|--------|
| A1 | S2 | Link expired | Supplier notified; Procurement can reissue link |
| E1 | S3 | Mandatory field missing | Error shown; field marked as required |

#### TEST-CRS-02-UC03: Submit Supplier Profile and Documents
| Field | Value |
|-------|-------|
| Actor | Supplier contact |
| Goal | Submit complete supplier profile and required documents for approval |
| Trigger | Supplier completes all mandatory fields and uploads required documents |
| Outcome | Submission is queued for the approval workflow |
| Business rules applied | 1, 2, 3 |

| Step | Action |
|------|--------|
| S1 | Supplier fills company, tax, bank, contact and certification details |
| S2 | Supplier uploads documents (tax certificates, bank letter, ISO certificates, insurance) |
| S3 | System validates tax ID format and bank account details |
| S4 | System screens supplier against sanctions and watch lists |
| S5 | System checks document completeness based on supplier type and country |

| Flow ID | Branches from step | Condition | Result |
|---------|--------------------|-----------|--------|
| E1 | S3 | Invalid tax ID format | Entry blocked; error message shown |
| E1 | S3 | Invalid bank account format | Entry blocked; error message shown |
| E1 | S4 | Sanctions match found | Case routed to Compliance; approval blocked |
| E1 | S5 | Missing required document | Upload prompt shown; submission blocked |
| A1 | S5 | All documents uploaded | Submission queued for approval |

#### TEST-CRS-02-UC04: Approval Workflow
| Field | Value |
|-------|-------|
| Actor | Procurement reviewer, Compliance reviewer, Finance approver |
| Goal | Review and approve the supplier submission |
| Trigger | Submission is queued for approval |
| Outcome | Supplier is approved and added to the ERP vendor master |
| Business rules applied | 1, 2, 3, 4 |

| Step | Action |
|------|--------|
| S1 | Procurement reviews commercial details |
| S2 | Compliance reviews sanctions, certifications and risk flags |
| S3 | Finance verifies bank and tax details |
| S4 | Each approver can approve, reject or return for correction with a mandatory comment |

| Flow ID | Branches from step | Condition | Result |
|---------|--------------------|-----------|--------|
| E1 | S1 | Procurement rejects or returns | Case sent back to supplier with comment |
| E1 | S2 | Compliance rejects or returns | Case sent back to supplier with comment |
| E1 | S3 | Finance rejects or returns | Case sent back to supplier with comment |
| A1 | S3 | Finance approves | Supplier record created in ERP; notifications sent |

#### TEST-CRS-02-UC05: Supplier Profile Update and Re-Approval
| Field | Value |
|-------|-------|
| Actor | Supplier contact |
| Goal | Update bank, address or contact details for an approved supplier |
| Trigger | Supplier logs in and initiates profile update |
| Outcome | Updated details are reflected in the ERP vendor master after re-approval |
| Business rules applied | 4 |

| Step | Action |
|------|--------|
| S1 | Supplier updates bank, address or contact details |
| S2 | System triggers re-approval workflow |
| S3 | Finance re-verifies bank details |
| S4 | Finance approves; ERP record updated |

| Flow ID | Branches from step | Condition | Result |
|---------|--------------------|-----------|--------|
| E1 | S3 | Bank details invalid | Update blocked; supplier notified |
| E1 | S4 | Finance rejects | Update not applied; supplier notified |

### 5.2 Other In-Scope Items
| Item ID | Item | Type |
|---------|------|------|
| TEST-CRS-02-IS01 | Audit log and standard reports | REPORT |

### 5.3 Out of Scope
| # | Item | Reason |
|---|------|-------|
| 1 | Purchase orders, invoicing and payment processing | Out of scope for Release 1 |
| 2 | Supplier performance scoring and contract management | Out of scope for Release 1 |
| 3 | Migration cleanup of the full legacy vendor master | Separate data project |
| 4 | Mobile native apps | The portal will be responsive web only |

## 6. Success Criteria
| # | Criterion | Measure | Target |
|---|-----------|---------|-------|
| 1 | Reduce supplier onboarding cycle time | Portal workflow timestamps | 7 working days |
| 2 | Improve vendor master data quality | Monthly data-quality report | Under 2% records with errors |
| 3 | Reduce payment rejections caused by bad bank data | Finance AP exception log | Under 5 per quarter |
| 4 | Provide a complete audit trail for every approval | Internal audit sample | 100% of onboardings |
| 5 | Cut Procurement time spent on follow-ups | Time survey, quarterly | Under 10% of team time |
| 6 | Raise supplier satisfaction with onboarding | Post-onboarding survey CSAT | 4.0 / 5 or higher |

## 7. Business Rules
| # | Rule |
|---|------|
| 1 | Request form saves with mandatory fields; a unique request number is generated |
| 2 | Link expires after 14 days; expired links can be reissued by Procurement |
| 3 | Supplier can leave and resume; all mandatory fields validated before submit |
| 4 | Required document list changes by type/country; PDF, JPG, PNG up to 10 MB each |
| 5 | Invalid formats are blocked at entry; bank validation result is stored on the record |
| 6 | Screening runs on submit; any match routes the case to Compliance and blocks approval |
| 7 | Submissions follow a configurable approval workflow: Procurement, then Compliance, then Finance |
| 8 | Each approver can approve, reject or return for correction with a mandatory comment |
| 9 | Approved suppliers are created automatically in the ERP vendor master |
| 10 | Vendor record and ERP vendor number created within 15 minutes of final approval |
| 11 | Every action is logged with user, timestamp, old and new values |
| 12 | Bank changes always require Finance re-approval before taking effect in ERP |
| 13 | Notifications sent within 5 minutes; templates editable by admins |
| 14 | Users see a dashboard of requests by status, age and owner |
| 15 | Reviewers are reminded, then escalated, when a step exceeds its SLA |
| 16 | Standard reports on cycle time, rejection reasons and volume are available |

## 8. Quality and Compliance Expectations
| QE ID | Category | Expectation | Measure or reference |
|-------|----------|-------------|----------------------|
| TEST-CRS-02-QE01 | Security | Internal users sign in with company SSO; suppliers use email plus one-time passcode | N/A |
| TEST-CRS-02-QE02 | Security | Bank and tax data encrypted at rest and in transit (TLS 1.2+); bank numbers masked on screen except to Finance | N/A |
| TEST-CRS-02-QE03 | Access control | Role-based access; users see only the requests their role permits | N/A |
| TEST-CRS-02-QE04 | Availability | 99.5% uptime during business hours (Mon–Fri, 08:00–20:00 IST) | N/A |
| TEST-CRS-02-QE05 | Performance | Pages load in under 3 seconds for 95% of requests at 200 concurrent users | N/A |
| TEST-CRS-02-QE06 | Scalability | Supports 3,000 active suppliers and 150 new onboardings per month without redesign | N/A |
| TEST-CRS-02-QE07 | Usability and accessibility | Supplier can complete registration in under 30 minutes; WCAG 2.1 AA accessible | N/A |
| TEST-CRS-02-QE08 | Data retention | Records and audit logs retained for 7 years, then archived per records policy | N/A |
| TEST-CRS-02-QE09 | Privacy and compliance | Personal data handled in line with applicable data-protection law (e.g. India DPDP Act, GDPR for EU suppliers) | N/A |
| TEST-CRS-02-QE10 | Localisation | English at launch; date, currency and address formats by supplier country | N/A |

## 9. Dependencies
| Depends on | Type | Description |
|------------|------|-------------|
| ERP API | EXTERNAL SYSTEM | The ERP exposes an API for creating and updating vendor master records |
| Sanctions-screening service | EXTERNAL SYSTEM | Sanctions-screening service subscription (procured by Compliance) |
| Bank account validation service | EXTERNAL SYSTEM | Bank account validation service (procured by Finance) |
| ERP integration team | TEAM | ERP integration team availability for build and testing |
| SSO configuration | EXTERNAL SYSTEM | SSO configuration by the Identity team |

## 10. Assumptions and Constraints
| Type | Description |
|------|-------------|
| ASSUMPTION | The ERP exposes an API for creating and updating vendor master records |
| ASSUMPTION | Suppliers have email access and can upload scanned documents |
| ASSUMPTION | Approval roles and delegations are already defined in the HR system |
| CONSTRAINT | Budget is capped at the approved FY27 allocation; no new ERP licences |
| CONSTRAINT | Go-live must avoid the year-end financial close window (15 Mar – 15 Apr) |
| CONSTRAINT | Hosting must use the company's approved cloud tenancy |

## 11. Risks
| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| ERP integration takes longer than planned | MEDIUM | HIGH | Start integration spike in week 1; fall back to a validated CSV upload for go-live |
| Suppliers resist using a portal | MEDIUM | MEDIUM | Short guide and video; Procurement helpdesk for first 3 months |
| Poor legacy data pollutes the new process | HIGH | MEDIUM | Run the separate data-cleanup project in parallel; validate on every profile update |
| Approvers become a bottleneck | MEDIUM | HIGH | SLA reminders, escalation and delegation rules (BR-13) |
| Third-party screening or bank validation services unavailable | LOW | HIGH | Queue and retry; manual-check path with audit log entry |

## 12. Open Questions
| Question ID | Question | Raised to | Status | Answer |
|-------------|----------|-----------|--------|--------|
| TEST-CRS-02-Q01 | Which specific ERP system is in use and what integration capabilities are available? | IT Director | OPEN | N/A |
| TEST-CRS-02-Q02 | What are the exact data fields and formats required by the ERP vendor master? | IT Director | OPEN | N/A |
| TEST-CRS-02-Q03 | Which sanctions and watch list services are approved for use? | Compliance Manager | OPEN | N/A |
| TEST-CRS-02-Q04 | What is the approved cloud tenancy and its API limits? | IT Director | OPEN | N/A |
| TEST-CRS-02-Q05 | What is the approved budget for the project? | CFO | OPEN | N/A |
| TEST-CRS-02-Q06 | What is the exact definition of "year-end financial close window"? | CFO | OPEN | N/A |
| TEST-CRS-02-Q07 | What are the current SLA targets for each approval step? | Vendor Management Lead | OPEN | N/A |
| TEST-CRS-02-Q08 | What is the current data retention policy for audit logs? | Compliance Manager | OPEN | N/A |
| TEST-CRS-02-Q09 | What are the specific data protection laws applicable to the supplier countries? | Compliance Manager | OPEN | N/A |
| TEST-CRS-02-Q10 | What is the current supplier satisfaction score? | Vendor Management Lead | OPEN | N/A |

## 13. Change History
| Version | Date | Change | Author | CR ID |
|---------|------|--------|--------|-------|
| 0.1 | 2026-12-08 | Initial draft for review | vinayak Kadam | N/A - initial |
