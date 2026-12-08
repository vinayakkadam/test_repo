<!-- AIDLC-TEMPLATE: TPL-CRS v1.5 | Do not edit this line -->
# TEST-CRS-06: VOP-05: Provide Self-Service Supplier Profile Management and Status Visibility

## 1. CRS Summary
| Field | Value |
|-------|-------|
| CRS ID | TEST-CRS-06 |
| Title | VOP-05: Provide Self-Service Supplier Profile Management and Status Visibility |
| Version | 0.1 |
| Status | DRAFT |
| Priority | MUST |
| Business owner | vinayak Kadam (PROJECT LEADER) |
| Source | CLIENT DOCUMENT: 2026-12-08-business-requirements-document-vendor-onboarding-portal-samp.docx |

## 2. Business Objective
Enable suppliers to create, update, and view their own profiles and onboarding status within the Vendor Onboarding Portal, reducing manual follow-ups and improving data accuracy for the supplier record.

## 3. Business Context and Problem Statement
Currently, supplier onboarding relies on email exchanges and manual data entry into the ERP, causing delays and data errors. Suppliers lack visibility into the status of their onboarding requests, leading to frustration and prolonged waiting times. This CRS addresses the need for a self-service mechanism where suppliers can manage their profiles and track progress without relying on email chains.

## 4. Target Users
| Persona | Description | Need |
|---------|-------------|------|
| Supplier Contact | External vendor representative responsible for submitting company and compliance details. | Ability to register, submit documents, update profile details, and view the real-time status of their onboarding request. |

## 5. Scope
<!-- In-scope work is described ONLY as use cases (5.1) plus non-interactive items (5.2). Do not repeat a use case as a capability list, and do not restate business rules: cite their numbers from section 7. A use case spanning several CRSs is owned by one CRS; the others reference its UC ID under Dependencies. -->
### 5.1 Use Cases
<!-- repeat min=0 -->
#### TEST-CRS-06-UC01: Register Supplier Profile
| Field | Value |
|-------|-------|
| Actor | Supplier Contact |
| Goal | Create a new supplier profile in the system. |
| Trigger | Supplier receives a secure, time-limited registration invitation link. |
| Outcome | Supplier profile is created and visible to Procurement and Finance. |
| Business rules applied | N/A - none |

| Step | Action |
|------|--------|
| S1 | Supplier clicks the invitation link. |
| S2 | System validates link expiry and session security. |
| S3 | Supplier enters company, tax, bank, contact, and certification details. |
| S4 | System validates mandatory fields and document requirements. |
| S5 | Supplier uploads required documents (PDF, JPG, PNG). |
| S6 | System performs automated checks (tax ID format, bank validation, sanctions). |
| S7 | System creates the draft profile and notifies Procurement. |
<!-- /repeat -->

#### TEST-CRS-06-UC02: View Onboarding Status
| Field | Value |
|-------|-------|
| Actor | Supplier Contact |
| Goal | View the current status of their onboarding request. |
| Trigger | Supplier logs into the portal or receives a status update notification. |
| Outcome | Supplier sees the current step and duration of their request. |
| Business rules applied | N/A - none |

| Step | Action |
|------|--------|
| S1 | Supplier logs into the portal. |
| S2 | System filters requests by Supplier ID. |
| S3 | System displays the current status (e.g., Pending, Under Review, Approved). |
<!-- /repeat -->

#### TEST-CRS-06-UC03: Update Supplier Profile
| Field | Value |
|-------|-------|
| Actor | Supplier Contact |
| Goal | Update bank, address, or contact details on their existing profile. |
| Trigger | Supplier clicks "Edit Profile" and modifies details. |
| Outcome | Profile is updated; if bank details change, a re-approval workflow is triggered. |
| Business rules applied | N/A - none |

| Step | Action |
|------|--------|
| S1 | Supplier logs in and selects "Edit Profile". |
| S2 | Supplier modifies address or contact details. |
| S3 | System validates changes against existing rules. |
| S4 | If bank details change, system triggers re-approval workflow. |
<!-- /repeat -->

### 5.2 Other In-Scope Items
<!-- Only work that is not an actor-driven use case: data migration, batch jobs, reports, housekeeping. Item ID: <CRS ID>-IS## -->
| Item ID | Item | Type |
|---------|------|------|
| TEST-CRS-06-IS01 | Supplier Profile Database | DATA |
| TEST-CRS-06-IS02 | Status Notification Service | BATCH |
| TEST-CRS-06-IS03 | Supplier Feed Integration | FEED |
| TEST-CRS-06-IS04 | Supplier Status Update Feed | FEED |
| TEST-CRS-06-IS05 | Supplier Profile Validation Feed | FEED |

### 5.3 Out of Scope
| # | Item | Reason |
|---|------|------|
| 1 | Purchase orders, invoicing and payment processing | Covered by separate CRS (TEST-CRS-07). |
| 2 | Supplier performance scoring and contract management | Out of scope for Release 1. |
| 3 | Mobile native apps | The portal will be responsive web only. |

## 6. Success Criteria
| # | Criterion | Measure | Target |
|---|-----------|---------|--------|
| 1 | Supplier can complete registration without manual email follow-up. | Time to complete registration | Under 30 minutes |
| 2 | Supplier can view their onboarding status in real-time. | Status update latency | Under 5 minutes |
| 3 | Supplier can update profile details without re-submission (except bank). | Update success rate | 100% |

## 7. Business Rules
| # | Rule |
|---|------|
| 1 | Registration invitation link expires after 14 days. |
| 2 | Mandatory fields must be completed before profile creation. |
| 3 | Document uploads must be in PDF, JPG, or PNG format (max 10 MB each). |
| 4 | Bank changes always require Finance re-approval before taking effect in ERP. |
| 5 | Profile updates to address or contact details do not trigger re-approval. |

## 8. Quality and Compliance Expectations
<!-- Business-level quality needs, in the client's terms. ID: <CRS ID>-QE## . Each one must be covered by at least one non-functional SR in Stage 2. Category: Performance / Security / Privacy and compliance / Availability / Usability and accessibility / Scalability / Other -->
| QE ID | Category | Expectation | Measure or reference |
|-------|----------|-------------|----------------------|
| TEST-CRS-06-QE01 | Security | Bank and tax data encrypted at rest and in transit. | TLS 1.2+ |
| TEST-CRS-06-QE02 | Usability and accessibility | Supplier can complete registration in under 30 minutes. | WCAG 2.1 AA |
| TEST-CRS-06-QE03 | Privacy and compliance | Personal data handled in line with applicable data-protection law. | India DPDP Act, GDPR |

## 9. Dependencies
| Depends on | Type | Description |
|------------|------|-------------|
| TEST-CRS-06-IS03 | FEED | Supplier Feed Integration |
| TEST-CRS-06-IS04 | FEED | Supplier Status Update Feed |
| TEST-CRS-06-IS05 | FEED | Supplier Profile Validation Feed |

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
| TEST-CRS-06-Q01 | What specific data fields are required for the initial supplier profile? | {{NAME (ROLE) or N/A}} | {{OPEN / ANSWERED or N/A}} | {{ANSWER or N/A}} |
| TEST-CRS-06-Q02 | How should expired registration links be handled if the supplier cannot access them? | {{NAME (ROLE) or N/A}} | {{OPEN / ANSWERED or N/A}} | {{ANSWER or N/A}} |

## 13. Change History
| Version | Date | Change | Author | CR ID |
|---------|------|--------|--------|-------|
| {{X.Y}} | {{YYYY-MM-DD}} | {{CHANGE}} | {{NAME (ROLE)}} | {{CR_ID or N/A - initial}} |
