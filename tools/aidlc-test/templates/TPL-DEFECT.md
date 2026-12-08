<!-- AIDLC-TEMPLATE: TPL-DEFECT v1.0 | Do not edit this line -->
<!-- One per defect: docs/test/defects/<DEF ID>.md - the source of truth for the defect. Drafted by: python3 tools/aidlc-test/test_tools.py defect --draft <RUN ID> <TC ID> from a PRODUCT DEFECT in a run's triage; confirmed by the role in TEST-STRATEGY section 9; notified only after confirmation; closed by the developer who fixed it, only with a later run in which the test case PASSED.
Status: DRAFT -> OPEN (confirmed) -> FIXED -> CLOSED; or REJECTED (not a defect, with the reason). A CLOSED defect that comes back is REOPENED with a History row. Severity: BLOCKER / CRITICAL / MAJOR / MINOR (TEST-STRATEGY section 9). -->
# Defect {{DEF_ID}}: {{TITLE}}

## 1. Defect Control
| Field | Value |
|-------|-------|
| Defect ID | {{CODE}}-DEF-{{###}} |
| Title | {{ONE_LINE_SUMMARY}} |
| Severity | {{BLOCKER / CRITICAL / MAJOR / MINOR}} |
| Status | {{DRAFT / OPEN / FIXED / CLOSED / REJECTED}} |
| SR ID | {{SR_ID}} |
| Test case | {{TC_ID}} |
| Requirement items | {{COVERS of the test case: AC, B#, ER#, VR# ...}} |
| System type | {{WEB / API / DESKTOP / MOBILE / DATABASE / BATCH}} |
| Found in run | {{RUN_ID}} |
| Build | {{COMMIT SHA / BUILD}} |
| Environment | {{ENVIRONMENT}} |
| Found by | {{NAME (ROLE)}} |
| Found on | {{YYYY-MM-DD}} |
| Confirmed by | {{NAME (ROLE) - YYYY-MM-DD or N/A - not confirmed yet}} |
| Assigned to | {{NAME (DEVELOPER)}} |
| Fix | {{COMMIT / PR or N/A - not fixed yet}} |
| Re-test run | {{RUN_ID or N/A - not re-tested yet}} |
| Closed by | {{NAME (DEVELOPER) - YYYY-MM-DD or N/A - not closed}} |

## 2. Description
<!-- What is wrong, in one or two sentences, citing the requirement it breaks. -->
{{DESCRIPTION}}

## 3. Steps to Reproduce
| Step | Action | Expected result | Actual result |
|------|--------|-----------------|---------------|
| {{N}} | {{ACTION}} | {{EXPECTED [SOURCE]}} | {{ACTUAL}} |

## 4. Evidence
| Type | File | Link | SHA-256 |
|------|------|------|---------|
| {{EVIDENCE TYPE}} | {{FILE}} | {{LINK}} | {{SHA256}} |

## 5. Notification
<!-- Sent only after the defect is confirmed, through the channel in TEST-STRATEGY section 9. Reference: the tracker issue key, message link or email subject. None: one row "N/A - not sent yet" (or "N/A - channel NONE"). -->
| Channel | Target | Sent on | Sent by | Reference |
|---------|--------|---------|---------|-----------|
| {{TRACKER / CHAT / EMAIL or N/A - not sent yet}} | {{TARGET or N/A}} | {{YYYY-MM-DD or N/A}} | {{NAME (ROLE) or N/A}} | {{REFERENCE or N/A}} |

## 6. History
<!-- Append-only. Event: DRAFTED / CONFIRMED / NOTIFIED / FIXED / RE-TESTED / CLOSED / REJECTED / REOPENED. -->
| Date | Event | By | Note |
|------|-------|----|------|
| {{YYYY-MM-DD}} | {{EVENT}} | {{NAME (ROLE)}} | {{NOTE or N/A}} |
