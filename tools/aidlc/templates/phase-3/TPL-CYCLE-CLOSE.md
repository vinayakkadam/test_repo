<!-- AIDLC-TEMPLATE: TPL-CYCLE-CLOSE v1.1 | Do not edit this line -->
<!-- One file per delivery cycle: docs/plan/cycles/CYCLE-<nn>-CLOSE.md, made on the last day of the cycle. People own sections 1-5 and 11; sections 6-10 are GENERATED from the frozen cycle plan, Git (dev and feature branches), the implementation records and AUDIT.md by: python3 scripts/sr.py cycle close <nn> --write
Done = the SR's implementation record reached dev on or before the cut-off. No partial credit.
Approval: Project Leader, then Client (gate 3.3). Frozen after merge, like the plan. The next cycle plan cannot be generated until this close is approved and merged. -->
# Cycle {{NN}} Close: {{PROJECT_NAME}}

## 1. Document Control
| Field | Value |
|-------|-------|
| Project | {{PROJECT_NAME}} ({{CODE}}) |
| Cycle | {{NN}} |
| Version | {{X.Y}} |
| Status | {{DRAFT / IN REVIEW / APPROVED - FROZEN}} |
| Prepared by | {{NAME (ROLE)}} |
| Date | {{YYYY-MM-DD}} |
| Cut-off | {{YYYY-MM-DD - cycle end date}} |

## 2. Integration Run
<!-- Run by the Tech Leader on dev after the cut-off: every user journey touched by SRs done this cycle, end to end. Defects: IDs from section 4, or N/A - none. -->
| Journey ID | Result | Defects | Notes |
|------------|--------|---------|-------|
| {{JRN_ID or N/A - no UI journeys}} | {{PASS / FAIL or N/A}} | {{DEFECT_IDS or N/A - none}} | {{NOTES or N/A}} |

## 3. Client Review
| Field | Value |
|-------|-------|
| Date | {{YYYY-MM-DD}} |
| Attendees | {{NAMES (ROLES)}} |
| Outcome | {{ACCEPTED / ACCEPTED WITH REMARKS / NOT ACCEPTED}} |
| Remarks | {{REMARKS or N/A - none}} |
| Change requests raised | {{CR_IDS or N/A - none}} |

## 4. Integration Defects
<!-- Defect ID: <CODE>-C<nn>-D## (cycle-scoped). Handling: FIXED IN RESERVE (small fix merged before cut-off through a normal PR on a fix branch for the SR) or CARRIED OVER (becomes an item for the next cycle plan). The SR stays DONE either way. -->
| Defect ID | SR ID | Severity | Description | Handling |
|-----------|-------|----------|-------------|----------|
| {{DEFECT_ID or N/A - none}} | {{SR_ID or N/A}} | {{BLOCKER / MAJOR / MINOR or N/A}} | {{DESCRIPTION or N/A}} | {{FIXED IN RESERVE / CARRIED OVER or N/A}} |

## 5. Carry-over Decisions
<!-- One row for every SR shown as CARRIED OVER in section 7. Decision: CONTINUE (next cycle, same assignee unless stated) / RE-PRIORITISE (PM decides at the re-forecast; not-started SRs only) / RE-ASSIGN <NAME>. None: one row "N/A - nothing carried over". -->
| SR ID | Reason | Decision |
|-------|--------|----------|
| {{SR_ID or N/A - nothing carried over}} | {{REASON or N/A}} | {{CONTINUE / RE-PRIORITISE / RE-ASSIGN NAME or N/A}} |

<!-- GENERATED:START -->
## 6. Delivery Summary
| Measure | Value |
|---------|-------|
| {{MEASURE}} | {{VALUE}} |

## 7. SR Results
| SR ID | Assignee | Result | State at cut-off | Planned hours | Actual hours | Remaining hours | Developer note |
|-------|----------|--------|------------------|---------------|--------------|-----------------|----------------|
| {{SR_ID}} | {{NAME}} | {{DONE / CARRIED OVER}} | {{MERGED / MERGED AFTER CUT-OFF / IN REVIEW / IN PROGRESS / NOT STARTED}} | {{H}} | {{H or N/A}} | {{H or N/A}} | {{NOTE or N/A}} |

## 8. Estimate Accuracy by Band
| Band | Done SRs | Band hours | Average actual | Variance (%) | Suggested band hours |
|------|----------|------------|----------------|--------------|----------------------|
| {{LOW / MEDIUM / HIGH}} | {{N}} | {{H}} | {{H or N/A}} | {{% or N/A}} | {{H or N/A - reason}} |

## 9. Deviations
| Date | Type | SR ID | Detail | Source |
|------|------|-------|--------|--------|
| {{YYYY-MM-DD or N/A - none}} | {{TYPE or N/A}} | {{SR_ID or N/A}} | {{DETAIL or N/A}} | {{AUDIT.md / IMPLEMENTATION RECORD or N/A}} |

## 10. Delivery Status for the Master Plan
<!-- Copy these rows into MASTER-PLAN.md section 6 before the next re-forecast. -->
| SR ID | Status | Assignee | Remaining hours | As of |
|-------|--------|----------|-----------------|-------|
| {{SR_ID or N/A - nothing to report}} | {{DONE / IN PROGRESS or N/A}} | {{NAME or N/A}} | {{H or N/A}} | {{YYYY-MM-DD or N/A}} |
<!-- GENERATED:END -->

## 11. Lessons and Actions
| # | Lesson or action | Owner |
|---|------------------|-------|
| 1 | {{LESSON or N/A - none}} | {{NAME (ROLE) or N/A}} |
