<!-- AIDLC-TEMPLATE: TPL-IDREG v2.3 | Do not edit this line -->
# ID Registry: Test_Project (TEST)

## 1. Issued IDs
<!-- One row per issued ID, in the order issued. Never delete or renumber a row.
Get every new ID from: python3 scripts/id_registry.py next --type <CRS|UC|IS|QE|SR> [--crs ##] [--as "<your name>"]
Registered types: CRS, UC (use case), IS (other in-scope item), QE (quality expectation), SR.
Not registered: use case step and flow IDs (S#, A#, E#) and design IDs (CMP, ADR, INT, JRN, SCR, MSG, API, ENT).
Parent: N/A - top level for CRSs; the CRS ID for UC, IS, QE and SR.
CRS Owner: CRSs only, mandatory from the moment the CRS ID is issued - the one person who drafts the CRS and issues IDs under it (name exactly as in the Team table of AIDLC-STATE.md; may be the Project Leader). Only the Project Leader sets or changes it. UC, IS, QE and SR rows: N/A - CRS owner.
Current version: the item's document version; UC, IS and QE carry their CRS's version.
Status: Draft / In review / Approved / Changed (CR-###) / Dropped.
Related IDs: Split from <ID> / Merged into <ID> / Replaces <ID> / Replaced by <ID>, several separated by "; ", or N/A - none.
Tracker key: the item's key in the project tracker, or N/A - not synced. -->
| ID | Type | Title | Parent | CRS Owner | Current version | Status | Related IDs | Tracker key | Issued on | Notes |
|----|------|-------|--------|------------|-----------------|--------|-------------|-------------|-----------|-------|
| TEST-CRS-01 | CRS | Vendor Onboarding Portal (VOP) | N/A - top level | vinayak Kadam | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-08 | N/A |
| TEST-CRS-02 | CRS | Implement Self-Service Vendor Onboarding Portal | N/A - top level | vinayak Kadam | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-08 | N/A |
| TEST-CRS-03 | CRS | Configure Multi-Step Approval Workflow and SLA Management | N/A - top level | vinayak Kadam | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-08 | N/A |
| TEST-CRS-04 | CRS | Automate Supplier Data Validation and Sanctions Screening | N/A - top level | vinayak Kadam | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-08 | N/A |
| TEST-CRS-05 | CRS | Integrate with ERP Vendor Master and Manage Supplier Profile Updates | N/A - top level | vinayak Kadam | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-08 | N/A |
| TEST-CRS-06 | CRS | Provide Self-Service Supplier Profile Management and Status Visibility | N/A - top level | vinayak Kadam | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-08 | N/A |
| TEST-CRS-07 | CRS | Implement Comprehensive Audit Logging and Reporting | N/A - top level | vinayak Kadam | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-08 | N/A |
| TEST-CRS-03-UC01 | UC | Request New Supplier Onboarding | TEST-CRS-03 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-03-UC02 | UC | Supplier Self-Registration and Profile Setup | TEST-CRS-03 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-03-UC03 | UC | Multi-Step Approval Workflow | TEST-CRS-03 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-03-IS01 | IS | Status dashboard and email notifications for requesters, reviewers and suppliers | TEST-CRS-03 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-03-IS02 | IS | Audit log and standard reports | TEST-CRS-03 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-03-QE01 | QE | Security: Bank and tax data encrypted at rest and in transit | TEST-CRS-03 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-03-QE02 | QE | Security: Internal users sign in with company SSO | TEST-CRS-03 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-03-QE03 | QE | Access control: Role-based access; users see only the requests their role permits | TEST-CRS-03 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-03-QE04 | QE | Availability: 99.5% uptime during business hours | TEST-CRS-03 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-03-QE05 | QE | Performance: Pages load in under 3 seconds for 95% of requests | TEST-CRS-03 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-03-QE06 | QE | Scalability: Supports 3,000 active suppliers and 150 new onboardings per month | TEST-CRS-03 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-03-QE07 | QE | Usability: Supplier can complete registration in under 30 minutes | TEST-CRS-03 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-03-QE08 | QE | Data retention: Records and audit logs retained for 7 years | TEST-CRS-03 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-03-QE09 | QE | Compliance: Personal data handled in line with applicable data-protection law | TEST-CRS-03 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-03-QE10 | QE | Localisation: English at launch; date, currency and address formats by supplier country | TEST-CRS-03 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-01-UC01 | UC | Request Supplier Onboarding | TEST-CRS-01 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-01-UC02 | UC | Supplier Self-Registration | TEST-CRS-01 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-01-UC03 | UC | Approve Supplier Onboarding | TEST-CRS-01 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-01-UC04 | UC | Update Supplier Profile | TEST-CRS-01 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-01-IS01 | IS | Audit log and standard reports | TEST-CRS-01 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-01-QE01 | QE | Security: Internal users sign in with company SSO; suppliers use email plus one-time passcode. | TEST-CRS-01 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-01-QE02 | QE | Security: Bank and tax data encrypted at rest and in transit (TLS 1.2+); bank numbers masked on screen except to Finance. | TEST-CRS-01 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-01-QE03 | QE | Access control: Role-based access; users see only the requests their role permits. | TEST-CRS-01 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-01-QE04 | QE | Availability: 99.5% uptime during business hours (Mon–Fri, 08:00–20:00 IST). | TEST-CRS-01 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-01-QE05 | QE | Performance: Pages load in under 3 seconds for 95% of requests at 200 concurrent users. | TEST-CRS-01 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-01-QE06 | QE | Scalability: Supports 3,000 active suppliers and 150 new onboardings per month without redesign. | TEST-CRS-01 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-01-QE07 | QE | Usability and accessibility: Supplier can complete registration in under 30 minutes; WCAG 2.1 AA accessible. | TEST-CRS-01 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-01-QE08 | QE | Data retention: Records and audit logs retained for 7 years, then archived per records policy. | TEST-CRS-01 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-01-QE09 | QE | Privacy and compliance: Personal data handled in line with applicable data-protection law (e.g. India DPDP Act, GDPR for EU suppliers). | TEST-CRS-01 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-01-QE10 | QE | Localisation: English at launch; date, currency and address formats by supplier country. | TEST-CRS-01 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-02-UC01 | UC | Request New Supplier Onboarding | TEST-CRS-02 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-02-UC02 | UC | Supplier Self-Registration | TEST-CRS-02 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-02-UC03 | UC | Submit Supplier Profile and Documents | TEST-CRS-02 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-02-UC04 | UC | Approval Workflow | TEST-CRS-02 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-02-UC05 | UC | Supplier Profile Update and Re-Approval | TEST-CRS-02 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-02-IS01 | IS | Audit log and standard reports | TEST-CRS-02 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-02-QE01 | QE | Security: Internal users sign in with company SSO; suppliers use email plus one-time passcode | TEST-CRS-02 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-02-QE02 | QE | Security: Bank and tax data encrypted at rest and in transit (TLS 1.2+); bank numbers masked on screen except to Finance | TEST-CRS-02 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-02-QE03 | QE | Access control: Role-based access; users see only the requests their role permits | TEST-CRS-02 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-02-QE04 | QE | Availability: 99.5% uptime during business hours (Mon–Fri, 08:00–20:00 IST) | TEST-CRS-02 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-02-QE05 | QE | Performance: Pages load in under 3 seconds for 95% of requests at 200 concurrent users | TEST-CRS-02 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-02-QE06 | QE | Scalability: Supports 3,000 active suppliers and 150 new onboardings per month without redesign | TEST-CRS-02 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-02-QE07 | QE | Usability and accessibility: Supplier can complete registration in under 30 minutes; WCAG 2.1 AA accessible | TEST-CRS-02 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-02-QE08 | QE | Data retention: Records and audit logs retained for 7 years, then archived per records policy | TEST-CRS-02 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-02-QE09 | QE | Privacy and compliance: Personal data handled in line with applicable data-protection law (e.g. India DPDP Act, GDPR for EU suppliers) | TEST-CRS-02 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-02-QE10 | QE | Localisation: English at launch; date, currency and address formats by supplier country | TEST-CRS-02 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-04-UC01 | UC | Automate Tax ID and Bank Account Validation | TEST-CRS-04 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-04-UC02 | UC | Screen Supplier Against Sanctions and Watch Lists | TEST-CRS-04 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-04-IS01 | IS | Automated validation service integration | TEST-CRS-04 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-04-IS02 | IS | Sanctions screening service integration | TEST-CRS-04 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-04-IS03 | IS | Audit log entry for validation and screening results | TEST-CRS-04 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-04-QE01 | QE | Security: Bank and tax data must be encrypted at rest and in transit. | TEST-CRS-04 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-04-QE02 | QE | Privacy and compliance: Personal data (tax ID, bank details) must be handled in line with applicable data-protection law (e.g., India DPDP Act, GDPR). | TEST-CRS-04 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-04-QE03 | QE | Accuracy: Validation and screening results must be accurate and reliable. | TEST-CRS-04 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-05-UC01 | UC | Create ERP Vendor Record on Approval | TEST-CRS-05 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-05-UC02 | UC | Update ERP Vendor Record on Profile Change | TEST-CRS-05 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-05-IS01 | IS | Sync ERP Vendor Master Schema | TEST-CRS-05 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-05-IS02 | IS | Generate Integration Error Report | TEST-CRS-05 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-05-QE01 | QE | Security: Bank and tax data encrypted at rest and in transit (TLS 1.2+); bank numbers masked on screen except to Finance. | TEST-CRS-05 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-05-QE02 | QE | Security: Role-based access; users see only the requests their role permits. | TEST-CRS-05 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-05-QE03 | QE | Availability: 99.5% uptime during business hours (Mon–Fri, 08:00–20:00 IST). | TEST-CRS-05 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-05-QE04 | QE | Performance: Pages load in under 3 seconds for 95% of requests at 200 concurrent users. | TEST-CRS-05 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-05-QE05 | QE | Scalability: Supports 3,000 active suppliers and 150 new onboardings per month without redesign. | TEST-CRS-05 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-05-QE06 | QE | Usability: Supplier can complete registration in under 30 minutes; WCAG 2.1 AA accessible. | TEST-CRS-05 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-05-QE07 | QE | Data Retention: Records and audit logs retained for 7 years, then archived per records policy. | TEST-CRS-05 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-05-QE08 | QE | Compliance: Personal data handled in line with applicable data-protection law (e.g. India DPDP Act, GDPR for EU suppliers). | TEST-CRS-05 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-05-QE09 | QE | Localisation: English at launch; date, currency and address formats by supplier country. | TEST-CRS-05 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-06-UC01 | UC | Register Supplier Profile | TEST-CRS-06 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-06-UC02 | UC | View Onboarding Status | TEST-CRS-06 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-06-UC03 | UC | Update Supplier Profile | TEST-CRS-06 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-06-IS01 | IS | Supplier Profile Database | TEST-CRS-06 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-06-IS02 | IS | Status Notification Service | TEST-CRS-06 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-06-IS03 | IS | Supplier Feed Integration | TEST-CRS-06 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-06-IS04 | IS | Supplier Status Update Feed | TEST-CRS-06 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-06-IS05 | IS | Supplier Profile Validation Feed | TEST-CRS-06 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-06-QE01 | QE | Security: Bank and tax data encrypted at rest and in transit. | TEST-CRS-06 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-06-QE02 | QE | Usability and accessibility: Supplier can complete registration in under 30 minutes. | TEST-CRS-06 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-06-QE03 | QE | Privacy and compliance: Personal data handled in line with applicable data-protection law. | TEST-CRS-06 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-07-UC01 | UC | Log and Record System Actions | TEST-CRS-07 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-07-UC02 | UC | Export Audit Logs | TEST-CRS-07 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-07-IS01 | IS | Standard Audit Reports | TEST-CRS-07 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-07-IS02 | IS | Audit Log Retention and Archiving | TEST-CRS-07 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-07-QE01 | QE | Security: Audit logs must be protected and accessible only to authorized users. | TEST-CRS-07 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-07-QE02 | QE | Privacy and compliance: Audit logs must comply with applicable data protection laws (e.g., India DPDP Act, GDPR). | TEST-CRS-07 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
| TEST-CRS-07-QE03 | QE | Availability: Audit logs must be available for retrieval within the retention period. | TEST-CRS-07 | N/A - CRS owner | v0.1 | Draft | N/A - none | N/A - not synced | 2026-12-14 | N/A |
