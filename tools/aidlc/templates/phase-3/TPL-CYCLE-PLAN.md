<!-- AIDLC-TEMPLATE: TPL-CYCLE-PLAN v1.0 | Do not edit this line -->
<!-- One file per delivery cycle: docs/plan/cycles/CYCLE-<nn>-PLAN.md. People own sections 1, 2 and 6; sections 3-5 are GENERATED from the re-forecast master plan by: python3 scripts/sr.py cycle plan <nn> --write
Approval: Project Leader (gate 3.1). Once approved and merged to dev the file is FROZEN for the cycle: CI fails any later change. Mid-cycle changes are logged as "Cycle deviation" events in AUDIT.md, never made here. -->
# Cycle {{NN}} Plan: {{PROJECT_NAME}}

## 1. Document Control
| Field | Value |
|-------|-------|
| Project | {{PROJECT_NAME}} ({{CODE}}) |
| Cycle | {{NN}} |
| Version | {{X.Y}} |
| Status | {{DRAFT / IN REVIEW / APPROVED - FROZEN}} |
| Prepared by | {{NAME (ROLE)}} |
| Date | {{YYYY-MM-DD}} |
| Master plan | {{MASTER-PLAN vX.Y, plan from YYYY-MM-DD}} |

## 2. Cycle Goal
<!-- One or two sentences: what the client will be able to see working at the end of this cycle. -->
{{GOAL}}

<!-- GENERATED:START -->
## 3. Cycle Summary
| Measure | Value |
|---------|-------|
| {{MEASURE}} | {{VALUE}} |

## 4. Committed SRs
| SR ID | Title | CRS ID | Priority | Assignee | Hours | Start | Finish | Depends on | Carry-over |
|-------|-------|---------|----------|----------|-------|-------|--------|------------|------------|
| {{SR_ID}} | {{TITLE}} | {{CRS_ID}} | {{PRIORITY}} | {{NAME / NAME + NAME}} | {{H}} | {{YYYY-MM-DD}} | {{YYYY-MM-DD}} | {{IDS (TYPE) or N/A - none}} | {{YES / NO}} |

## 5. Developer Queues
| Developer | Email | Queue (in order) | Hours | Capacity (hours) |
|-----------|-------|------------------|-------|------------------|
| {{NAME}} | {{EMAIL}} | {{SR_IDS in order}} | {{H}} | {{H}} |
<!-- GENERATED:END -->

## 6. Change History
<!-- Only drafts before approval. After approval the file is frozen; no rows are added. -->
| Version | Date | Change | Author | CR ID |
|---------|------|--------|--------|-------|
| {{X.Y}} | {{YYYY-MM-DD}} | {{CHANGE}} | {{NAME (ROLE)}} | {{N/A - planning data}} |
