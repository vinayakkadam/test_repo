<!-- AIDLC-TEMPLATE: TPL-REVIEW v2.0 | Do not edit this line -->
<!-- One record per review gate (and per round, as new rows). The check script verifies this record whenever docs/AUDIT.md logs an Approved event citing its Review ID: the Gate must exist in scripts/gates.json, every required approver role must have APPROVED in the required order, each approver must hold that role in the Team table of docs/AIDLC-STATE.md, and nobody may approve their own draft unless another person reviewed and ACCEPTED it. Names exactly as in the Team table. -->
# Review and Approval Record: {{ARTIFACT_NAME}}

## 1. Record Details
| Field | Value |
|-------|-------|
| Review ID | {{CODE}}-RV-{{###}} |
| Project | {{PROJECT_NAME}} ({{CODE}}) |
| Phase / Stage | {{PHASE / Stage N, e.g. 1 / Stage 1}} |
| Gate | {{GATE ID from scripts/gates.json, e.g. 1.1, 1.3-core, 1.3-api, 2.3}} |
| Review round | {{ROUND_NUMBER}} |
| Artifacts under review | {{ARTIFACT_PATHS_AND_VERSIONS}} |
| Prepared by | {{NAME}} |
| Date submitted | {{YYYY-MM-DD}} |

## 2. Pre-Review Checks
| Check | Result | Evidence |
|-------|--------|----------|
| Template compliance (check_template.py) | {{PASS / FAIL}} | {{CHECKER_OUTPUT_SUMMARY}} |
| ID, trace-back and stage checks (id_registry.py) | {{PASS / FAIL / N/A - reason}} | {{CHECK_SUMMARY}} |
| Open questions listed | {{YES / NO}} | {{LOCATION}} |

## 3. Review Comments
<!-- One row per comment. Comment ID: <Review ID>-C## . Severity: MAJOR / MINOR / SUGGESTION. Status: OPEN / RESOLVED / NOT ACCEPTED. None: one row "N/A - none". -->
| Comment ID | Location | Comment | Severity | Raised by | Resolution | Status |
|------------|----------|---------|----------|-----------|------------|--------|
| {{REVIEW_ID}}-C01 | {{SECTION_OR_ID}} | {{COMMENT}} | {{SEVERITY}} | {{NAME}} | {{RESOLUTION}} | {{STATUS}} |

## 4. Reviewers
<!-- Everyone who reviewed. Outcome: ACCEPTED / CHANGES REQUESTED. -->
| Reviewer | Role | Outcome | Date |
|----------|------|---------|------|
| {{NAME}} | {{ROLE as in the Team table}} | {{ACCEPTED / CHANGES REQUESTED}} | {{YYYY-MM-DD}} |

## 5. Approvals
<!-- One row per approval, in the order required by the gate (Order 1, 2, ...). Decision: APPROVED / APPROVED WITH CONDITIONS / REJECTED / PENDING. Conditions become open items in docs/AIDLC-STATE.md. -->
| Order | Approver | Role | Decision | Date | Conditions |
|-------|----------|------|----------|------|------------|
| {{N}} | {{NAME}} | {{ROLE as in the Team table}} | {{APPROVED / APPROVED WITH CONDITIONS / REJECTED / PENDING}} | {{YYYY-MM-DD}} | {{CONDITIONS or N/A - none}} |

## 6. Next Step
| Field | Value |
|-------|-------|
| Next stage unlocked | {{YES / NO}} |
| Next stage | {{PHASE / STAGE}} |
| AUDIT.md entry | {{ENTRY_NUMBER}} |
