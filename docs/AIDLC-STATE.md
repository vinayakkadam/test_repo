<!-- AIDLC-TEMPLATE: TPL-STATE v1.0 | Do not edit this line -->
# AIDLC State: Test_Project (TEST)

## 1. Current Position
| Field | Value |
|-------|-------|
| Project type | SCRATCH |
| Current phase | 1 - Requirements |
| Current stage | Stage 1 |
| Stage status | IN PROGRESS |
| Waiting on | N/A - nothing pending |
| Last updated | 2026-12-08 by vinayak Kadam (PROJECT LEADER) |

## 2. Team
| Name | Role |
|------|------|
| vinayak Kadam | PROJECT LEADER |
| Ben Okafor | TECH LEADER |
| Dana Kim | PROJECT MANAGER |
| Eli Novak | CLIENT |
| Chen Li | DEVELOPER |
| member 5 | DEVELOPER |

## 3. Integrations
| Purpose | Tool | Notes |
|---------|------|-------|
| Repository | N/A - not used | N/A |
| Tracker | N/A - not used | N/A |
| CI | aidlc-checks | N/A |
| Test tools | N/A - not used | N/A |

## 4. Tailoring
| # | Tailoring agreed | Approved by |
|---|------------------|-------------|
| 1 | ID claims: issued through the AIDLC web platform, which serializes ID issue; rows travel on the stage branch | vinayak Kadam (PROJECT LEADER) |

## 5. Baselined Artifacts
| Artifact | Path | Version | Approved by | Date |
|----------|------|---------|-------------|------|
| AIDLC state | docs/AIDLC-STATE.md | 1.0 | vinayak Kadam (PROJECT LEADER) | 2026-12-08 |
| Audit log | docs/AUDIT.md | 1.0 | vinayak Kadam (PROJECT LEADER) | 2026-12-08 |

## 6. Open Items
| Item ID | Type | Description | Owner | Due |
|---------|------|-------------|-------|-----|
| OI-01 | QUESTION | BLOCKING: The BRD states that 'Migration cleanup of the full legacy vendor master (separate data project)' is out of scope for Release 1 (BR-16). However, the problem statement mentions 'Poor legacy data pollutes the new process' (R-03) as a high-impact risk. Is the strategy to rely entirely on the separate data project to clean the legacy data before the portal goes live, or should the portal itself include a limited data migration/cleanup feature for the subset of suppliers being onboarded in Release 1? | vinayak Kadam | N/A |
| OI-02 | QUESTION | The BRD specifies that 'Mobile native apps (the portal will be responsive web only)' are out of scope (BR-16). Given that suppliers may not have reliable access to desktops or may be in different locations, is the 'responsive web' design sufficient to meet the 'Supplier satisfaction' objective (BO-06) and the 'Usability' NFR (NFR-07), or should we consider a dedicated mobile app for Release 2 as a hard constraint? | vinayak Kadam | N/A |
| OI-03 | QUESTION | BLOCKING: The BRD defines the approval workflow as fixed (Procurement -> Compliance -> Finance) in BR-07 ('Must'), but also mentions a 'configurable approval workflow' in the same requirement. Is the workflow truly configurable (allowing admin to change the sequence) for Release 1, or is the sequence fixed as described in the 'Must' criteria? | vinayak Kadam | N/A |
| OI-04 | QUESTION | BLOCKING: The BRD states that 'Expiring certificates (e.g. insurance, ISO) trigger renewal requests' is 'Won't (R1) Deferred to Release 2' (BR-16). However, this is linked to Objective BO-04 ('Provide a complete audit trail for every approval'). Does the audit trail requirement (BO-04) include tracking the status of expiring certificates even if the automatic renewal request is deferred, or is the entire certificate management process (including tracking) out of scope for Release 1? | vinayak Kadam | N/A |
| OI-05 | QUESTION | BLOCKING: The BRD mentions that 'Bank changes always require Finance re-approval before taking effect in ERP' (BR-10). Does this mean *any* change to the bank details (even a typo correction) triggers a full re-approval workflow involving all three approvers (Procurement, Compliance, Finance), or only changes to the bank account number itself? | vinayak Kadam | N/A |
| OI-06 | QUESTION | The BRD states that 'Approved suppliers are created automatically in the ERP vendor master' (BR-08) with a target of 'within 15 minutes of final approval'. The dependency is 'ERP integration team availability for build and testing'. Is the 15-minute SLA a hard requirement for the integration process itself, or is it a target that can be missed if the ERP is slow to respond, provided the user sees a confirmation within the portal? | vinayak Kadam | N/A |
| OI-07 | QUESTION | BLOCKING: The BRD states that 'Suppliers can update bank, address and contact details, which trigger re-approval' (BR-10). However, the 'Out of scope' section explicitly excludes 'Supplier self-service updates to bank, address and contact details, with re-approval'. Is this a contradiction, or is the 'self-service' aspect of the update out of scope while the 'trigger' logic remains in scope? | vinayak Kadam | N/A |
| OI-08 | QUESTION | BLOCKING: The BRD states that 'Purchase orders, invoicing and payment processing' are out of scope (BR-16). However, the objective BO-03 is to 'Reduce payment rejections caused by bad bank data'. If payment processing is out of scope, how will the system measure 'payment rejections' (BO-03) or ensure that the 'bad bank data' issue is resolved in a way that impacts the Finance team's ability to pay? | vinayak Kadam | N/A |

## 7. Open Change Requests
| CR ID | Summary | Status |
|-------|---------|--------|
| N/A - none | N/A | N/A |
