<!-- AIDLC-TEMPLATE: TPL-CRS v1.5 | Do not edit this line -->
# TEST-CRS-03: VOP-02: Configure Multi-Step Approval Workflow and SLA Management

## 1. CRS Summary
| Field | Value |
|-------|-------|
| CRS ID | TEST-CRS-03 |
| Title | VOP-02: Configure Multi-Step Approval Workflow and SLA Management |
| Version | 0.1 |
| Status | DRAFT |
| Priority | MUST |
| Business owner | vinayak Kadam (PROJECT LEADER) |
| Source | CLIENT DOCUMENT: 2026-12-08-business-requirements-document-vendor-onboarding-portal-samp.docx |

## 2. Business Objective
Configure the Vendor Onboarding Portal to enforce a configurable, multi-step approval workflow (Procurement, Compliance, Finance) with strict Service Level Agreements (SLAs) for each step, ensuring no approval step exceeds its time limit without triggering an automated reminder or escalation to a manager, thereby reducing cycle time and compliance risk.

## 3. Business Context and Problem Statement
Currently, the onboarding process relies on email and spreadsheets, causing slow cycle times (21 days), poor data quality, and compliance exposure due to a lack of audit trails. Specifically, there is no consistent tracking of who verified tax IDs, bank details, or sanctions screening. The new system must replace this manual process with a tracked, digital workflow where every action is logged and timed.

## 4. Target Users
| Persona | Description | Need |
|---------|-------------|------|
| Requester | Any employee needing a new supplier | Raise onboarding requests and track status |
| Supplier contact | External vendor representative | Register, submit data and documents, update profile |
| Procurement reviewer | Vendor Management team | Validate commercial details, coordinate workflow |
| Compliance reviewer | Compliance team | Review sanctions, certifications and risk flags |
| Finance approver | Accounts Payable | Verify bank and tax details, approve for payment |
| System administrator | IT | Manage users, roles, form fields and workflow rules |

## 5. Scope
### 5.1 Use Cases
<!-- repeat min=0 -->
#### TEST-CRS-03-UC01: Request New Supplier Onboarding
| Field | Value |
|-------|-------|
| Actor | Requester |
| Goal | Raise a request to onboard a new supplier |
| Trigger | Employee identifies a new supplier needing onboarding |
| Outcome | A new onboarding case is created in the portal |
| Business rules applied | N/A - none |

| Step | Action |
|------|--------|
| S1 | Requester fills out the request form with mandatory fields (business justification, expected annual spend). |

| Flow ID | Branches from step | Condition | Result |
|---------|--------------------|-----------|--------|
| N/A - none | N/A | N/A | Requester submits the form. |
<!-- /repeat -->

#### TEST-CRS-03-UC02: Supplier Self-Registration and Profile Setup
| Field | Value |
|-------|-------|
| Actor | Supplier contact |
| Goal | Complete company, tax, bank, contact and certification details |
| Trigger | Supplier receives a secure, time-limited registration invitation |
| Outcome | A draft supplier profile is saved in the system |
| Business rules applied | N/A - none |

| Step | Action |
|------|--------|
| S1 | Supplier clicks the invitation link. |
| S2 | System validates the link expiry (14 days). |
| S3 | Supplier enters company, tax, bank, contact and certification details. |
| S4 | System validates data format (e.g., tax ID, bank account). |
| S5 | Supplier uploads required documents (tax certificates, bank letter, ISO certificates, insurance). |
| S6 | System saves the draft profile. |

| Flow ID | Branches from step | Condition | Result |
|---------|--------------------|-----------|--------|
| A1 | S2 | Link expired | Supplier cannot access registration; Procurement must reissue link. |
| E1 | S4 | Invalid tax ID or bank format | System blocks entry; displays specific error message. |
<!-- /repeat -->

#### TEST-CRS-03-UC03: Multi-Step Approval Workflow
| Field | Value |
|-------|-------|
| Actor | Procurement reviewer, Compliance reviewer, Finance approver |
| Goal | Review and approve the supplier profile |
| Trigger | Supplier submits the completed draft profile |
| Outcome | Supplier profile is approved and created in the ERP vendor master |
| Business rules applied | 1, 7, 10 |

| Step | Action |
|------|--------|
| S1 | System routes the submission to the Procurement reviewer. |
| S2 | Procurement reviewer reviews commercial details and decides to Approve, Reject, or Return for correction. |
| S3 | If Approved, system routes to Compliance reviewer. If Rejected or Returned, case status updates and supplier is notified. |
| S4 | Compliance reviewer reviews sanctions, certifications and risk flags. |
| S5 | If Approved by Compliance, system routes to Finance approver. If Rejected or Returned, case status updates and supplier is notified. |
| S6 | Finance approver verifies bank and tax details. |
| S7 | If Approved by Finance, system creates the approved vendor record in the ERP vendor master within 15 minutes. |

| Flow ID | Branches from step | Condition | Result |
|---------|--------------------|-----------|--------|
| A1 | S2 | Procurement reviewer exceeds SLA (2 working days) | System sends reminder email to Procurement reviewer; if still unattended, escalates to manager. |
| E1 | S2 | Procurement reviewer rejects or returns | Case status updates to "Rejected" or "Returned"; supplier notified to correct and resubmit. |
| A2 | S4 | Compliance reviewer exceeds SLA (2 working days) | System sends reminder email to Compliance reviewer; if still unattended, escalates to manager. |
| E2 | S4 | Compliance reviewer rejects or returns | Case status updates to "Rejected" or "Returned"; supplier notified to correct and resubmit. |
| A3 | S6 | Finance approver exceeds SLA (2 working days) | System sends reminder email to Finance approver; if still unattended, escalates to manager. |
| E3 | S6 | Finance approver rejects or returns | Case status updates to "Rejected" or "Returned"; supplier notified to correct and resubmit. |
| E4 | S6 | Bank validation fails | System blocks approval; routes to Compliance for manual check path. |
<!-- /repeat -->

### 5.2 Other In-Scope Items
| Item ID | Item | Type |
|---------|------|------|
| TEST-CRS-03-IS01 | Status dashboard and email notifications for requesters, reviewers and suppliers | REPORT |
| TEST-CRS-03-IS02 | Audit log and standard reports | REPORT |
<!-- /repeat -->

### 5.3 Out of Scope
| # | Item | Reason |
|---|------|------|
| 1 | Purchase orders, invoicing and payment processing | Outside the scope of vendor onboarding |
| 2 | Supplier performance scoring and contract management | Deferred to future releases |
| 3 | Mobile native apps | The portal will be responsive web only |
<!-- /repeat -->

## 6. Success Criteria
| # | Criterion | Measure | Target |
|---|-----------|---------|--------|
| 1 | Reduce supplier onboarding cycle time | Portal workflow timestamps | 7 working days |
| 2 | Provide a complete audit trail for every approval | Internal audit sample | 100% of onboardings |
| 3 | Cut Procurement time spent on follow-ups | Time survey, quarterly | Under 10% |
| 4 | Ensure no approval step exceeds SLA without escalation | System logs | 0% of steps exceeding SLA without escalation |

## 7. Business Rules
| # | Rule |
|---|------|
| 1 | Submission follows a configurable approval workflow: Procurement, then Compliance, then Finance. |
| 2 | Each approver can approve, reject or return for correction with a mandatory comment. |
| 3 | Approved suppliers are created automatically in the ERP vendor master within 15 minutes of final approval. |
| 4 | Every action is logged with user, timestamp, old and new values. |
| 5 | Suppliers can update bank, address and contact details, which trigger re-approval. |
| 6 | Bank changes always require Finance re-approval before taking effect in ERP. |
| 7 | Reviewers are reminded, then escalated, when a step exceeds its SLA. |
| 8 | Reminder sent at 2 working days; escalation to manager at 4 working days. |

## 8. Quality and Compliance Expectations
| QE ID | Category | Expectation | Measure or reference |
|-------|----------|-------------|----------------------|
| TEST-CRS-03-QE01 | Security | Bank and tax data encrypted at rest and in transit | TLS 1.2+; bank numbers masked on screen except to Finance |
| TEST-CRS-03-QE02 | Security | Internal users sign in with company SSO | N/A |
| TEST-CRS-03-QE03 | Access control | Role-based access; users see only the requests their role permits | N/A |
| TEST-CRS-03-QE04 | Availability | 99.5% uptime during business hours | Mon–Fri, 08:00–20:00 IST |
| TEST-CRS-03-QE05 | Performance | Pages load in under 3 seconds for 95% of requests | 200 concurrent users |
| TEST-CRS-03-QE06 | Scalability | Supports 3,000 active suppliers and 150 new onboardings per month | N/A |
| TEST-CRS-03-QE07 | Usability | Supplier can complete registration in under 30 minutes | WCAG 2.1 AA accessible |
| TEST-CRS-03-QE08 | Data retention | Records and audit logs retained for 7 years | Archived per records policy |
| TEST-CRS-03-QE09 | Compliance | Personal data handled in line with applicable data-protection law | India DPDP Act, GDPR for EU suppliers |
| TEST-CRS-03-QE10 | Localisation | English at launch; date, currency and address formats by supplier country | N/A |

## 9. Dependencies
| Depends on | Type | Description |
|------------|------|-------------|
| Sanctions-screening service subscription | EXTERNAL SYSTEM | Procured by Compliance |
| Bank account validation service | EXTERNAL SYSTEM | Procured by Finance |
| ERP integration team availability | TEAM | For build and testing |
| SSO configuration | EXTERNAL SYSTEM | By the Identity team |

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
| Approvers become a bottleneck | MEDIUM | HIGH | SLA reminders, escalation and delegation rules. |
| Third-party screening or bank validation services unavailable | LOW | HIGH | Queue and retry; manual-check path with audit log entry. |

## 12. Open Questions
| Question ID | Question | Raised to | Status | Answer |
|-------------|----------|-----------|--------|--------|
| TEST-CRS-03-Q01 | What are the exact SLA durations for each approval step (Procurement, Compliance, Finance)? | Vendor Management Lead | OPEN | N/A |
| TEST-CRS-03-Q02 | What are the specific escalation paths and roles for each approval step if SLA is breached? | Vendor Management Lead | OPEN | N/A |
| TEST-CRS-03-Q03 | How should the system handle cases where the supplier cannot be found in the external sanctions screening service? | Compliance Manager | OPEN | N/A |
<!-- /repeat -->

## 13. Change History
| Version | Date | Change | Author | CR ID |
|---------|------|--------|--------|-------|
| 0.1 | 2026-12-08 | Initial draft for review | vinayak Kadam | N/A - initial |
