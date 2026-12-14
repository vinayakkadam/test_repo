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
