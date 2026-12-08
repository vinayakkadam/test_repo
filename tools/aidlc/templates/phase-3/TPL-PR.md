<!-- AIDLC-TEMPLATE: TPL-PR v1.0 | Do not edit this line -->
<!-- Pull request description for one SR into dev. Generate with: python3 scripts/sr.py pr-body <SR ID> [--coverage-report <file>] > pr.md and paste it as the PR description. Do not edit it by hand: CI regenerates and compares. If anything changes, regenerate and paste again. -->
# {{SR_ID}}: {{SR_TITLE}}

## 1. Pull Request Control
| Field | Value |
|-------|-------|
| {{FIELD}} | {{VALUE}} |

## 2. Approach
{{APPROACH from the approved implementation plan}}

## 3. Plan vs Actual
| Measure | Value |
|---------|-------|
| {{MEASURE}} | {{VALUE}} |

## 4. Acceptance Criteria and Tests
| AC ID | Test file | Test name | Found in tests |
|-------|-----------|-----------|----------------|
| {{AC_ID}} | {{PATH}} | {{TEST_NAME}} | {{YES / NO}} |

## 5. Quality Checks
| Check | Result |
|-------|--------|
| {{CHECK}} | {{RESULT}} |

## 6. AI Code Review
| Field | Value |
|-------|-------|
| {{FIELD}} | {{VALUE}} |

| Finding ID | Severity | Rule ID | Location | Resolution |
|------------|----------|---------|----------|------------|
| {{AIR-## or N/A - no findings}} | {{SEVERITY or N/A}} | {{RULE_ID or N/A}} | {{LOCATION or N/A}} | {{RESOLUTION or N/A}} |

| Rule set | Passed | Fixed | Not applicable | Total |
|----------|--------|-------|----------------|-------|
| {{RULE_SET}} | {{N}} | {{N}} | {{N}} | {{N}} |
