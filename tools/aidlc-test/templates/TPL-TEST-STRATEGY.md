<!-- AIDLC-TEMPLATE: TPL-TEST-STRATEGY v1.0 | Do not edit this line -->
<!-- One per project: docs/test/TEST-STRATEGY.md. Drafted by the Tech Leader with the AI, approved by the Project Leader (gate T.1). Baselined when approved and merged to dev; any later change is a new version approved the same way.
Rows shown as fixed text (reason codes, severities, default exit criteria) are org defaults: keep them; projects may add rows and make exit criteria stricter, never weaker. Check with: python3 tools/aidlc-test/test_tools.py strategy --check -->
# Test Strategy: {{PROJECT_NAME}}

## 1. Document Control
| Field | Value |
|-------|-------|
| Project | {{PROJECT_NAME}} ({{CODE}}) |
| Version | {{X.Y}} |
| Status | {{DRAFT / IN REVIEW / APPROVED}} |
| Prepared by | {{NAME (ROLE)}} |
| Date | {{YYYY-MM-DD}} |

## 2. Test Levels
<!-- In scope: YES / NO / LATER. SR FUNCTIONAL is always YES. Reason required for NO and LATER. -->
| Test level | In scope | Notes |
|------------|----------|-------|
| SR FUNCTIONAL | YES | Every SR: positive, negative, boundary, exception and authorisation cases |
| INTEGRATION | {{YES / NO / LATER}} | {{NOTES or N/A - reason}} |
| END-TO-END | {{YES / NO / LATER}} | {{NOTES or N/A - reason}} |
| REGRESSION | {{YES / NO / LATER}} | {{NOTES or N/A - reason}} |
| PERFORMANCE | {{YES / NO / LATER}} | {{NOTES or N/A - reason}} |
| SECURITY | {{YES / NO / LATER}} | {{NOTES or N/A - reason}} |
| ACCESSIBILITY | {{YES / NO / LATER}} | {{NOTES or N/A - reason}} |
| USER ACCEPTANCE | {{YES / NO / LATER}} | {{NOTES or N/A - reason}} |

## 3. Systems Under Test and Tools
<!-- One row per system type the project delivers. System type: WEB / API / DESKTOP / MOBILE / DATABASE / BATCH. Components: CMP IDs from ARCHITECTURE.md section 4. Tool: must appear in ARCHITECTURE.md section 8 (Technology column); if it does not, change the architecture first. Run command: how the suite for this system is run locally and in CI. Result file: path of the JUnit XML (or equivalent) it writes. -->
| System type | Components | Automation tool | Version | Language | Run command | Result file |
|-------------|------------|-----------------|---------|----------|-------------|-------------|
| {{WEB / API / DESKTOP / MOBILE / DATABASE / BATCH}} | {{CMP_IDS}} | {{TOOL}} | {{PINNED_VERSION}} | {{LANGUAGE}} | {{COMMAND}} | {{PATH e.g. test-results/web/junit.xml}} |

## 4. Automation Code
| Field | Value |
|-------|-------|
| Folder | {{PATH, default tests/e2e/}} |
| Structure | {{e.g. tests/e2e/<system type>/<SR ID>/ with shared page or screen objects in tests/e2e/<system type>/support/}} |
| Test naming | Every test name contains its test case ID (or the ID with underscores where hyphens are not allowed) |
| Data | Read from docs/test/data/<SR ID>/; no hard-coded test data, credentials or waits |
| CI job | {{JOB_NAME and when it runs}} |

## 5. Test Environments
<!-- Build identification: how a run records exactly what was tested (commit SHA, build number, image tag). Data reset: how the environment returns to a known state before a run. -->
| Environment | Purpose | Location | Build identification | Data reset | Owner |
|-------------|---------|----------|----------------------|------------|-------|
| {{NAME e.g. LOCAL / PREVIEW / TEST}} | {{PURPOSE}} | {{URL_OR_HOST}} | {{COMMIT SHA / BUILD NO / IMAGE TAG}} | {{METHOD}} | {{NAME (ROLE)}} |

## 6. Test Data Policy
| Field | Value |
|-------|-------|
| Source | SYNTHETIC ONLY - data classified PERSONAL or CONFIDENTIAL in DB.md is never copied from a real system |
| Location | docs/test/data/<SR ID>/ (one folder per SR, described in DATA.md) |
| Generation | {{METHOD e.g. hand-written JSON/CSV, factory library, seed script}} |
| Setup | {{METHOD e.g. seed script, API calls, migrations + fixtures}} |
| Teardown | {{METHOD e.g. transaction rollback, delete by run ID, environment reset}} |
| Secrets | {{e.g. CI secret variables / vault; never in data files, scripts or evidence}} |

## 7. Evidence Policy
<!-- Capture: ALWAYS / ON FAILURE / NEVER (NEVER needs a reason in Notes). Evidence files are not committed: they go to the store below; each run record keeps the link and SHA-256 of every file. -->
| Evidence type | Capture | Notes |
|---------------|---------|-------|
| SCREENSHOT | {{ALWAYS / ON FAILURE}} | {{e.g. every key step for UI tests}} |
| VIDEO | {{ALWAYS / ON FAILURE / NEVER}} | {{NOTES or N/A - none}} |
| API REQUEST AND RESPONSE | {{ALWAYS / ON FAILURE / NEVER}} | {{NOTES or N/A - none}} |
| APPLICATION LOG | {{ALWAYS / ON FAILURE / NEVER}} | {{NOTES or N/A - none}} |
| NETWORK CAPTURE | {{ALWAYS / ON FAILURE / NEVER}} | {{NOTES or N/A - none}} |

| Field | Value |
|-------|-------|
| Evidence store | {{e.g. CI artifacts of the run / file store path / object storage bucket}} |
| Link format | {{e.g. https://ci.example/runs/<run>/artifacts/<file>}} |
| Retention | {{PERIOD, at least until the project's final acceptance}} |
| Checksum | SHA-256 of every evidence file, recorded in the run record |
| Manual evidence | Screenshot, log or response attached for every failed step and for every step marked EVIDENCE REQUIRED |

## 8. Automate-or-Manual Criteria
<!-- Org default reason codes (fixed rows). A project may add rows with codes starting P-. Each test case gets AUTOMATE, MANUAL or BOTH with at least one reason code. -->
| Reason code | Points to | Meaning |
|-------------|-----------|---------|
| A-REGRESSION | AUTOMATE | Re-run in every regression |
| A-DATA-DRIVEN | AUTOMATE | Many data combinations of the same steps |
| A-API | AUTOMATE | Verifiable through an API without the UI |
| A-STABLE-UI | AUTOMATE | UI with test IDs that is not expected to change |
| A-CRITICAL | AUTOMATE | Business-critical path (MUST SR) |
| M-VISUAL | MANUAL | Needs human judgement of look, layout or wording |
| M-EXPLORATORY | MANUAL | Open-ended exploration around the SR |
| M-ONE-OFF | MANUAL | Run once or rarely; automation would not pay back |
| M-NO-SANDBOX | MANUAL | Depends on an external system without a test environment |
| M-HARDWARE | MANUAL | Needs physical devices, printing or scanning |
| M-CAPTCHA-OTP | MANUAL | CAPTCHA, one-time passwords or similar human checks |
| M-UNSTABLE-UI | MANUAL | UI still changing; automate later |

## 9. Defect Management
<!-- Severity definitions are org defaults (fixed rows). -->
| Severity | Meaning |
|----------|---------|
| BLOCKER | Testing or a core function cannot continue; no workaround |
| CRITICAL | A required function fails or data is wrong or lost; workaround is not acceptable |
| MAJOR | A function behaves wrongly but a workaround exists |
| MINOR | Cosmetic, wording or low-impact deviation |

| Field | Value |
|-------|-------|
| Defect record | docs/test/defects/<DEF ID>.md - the source of truth |
| Confirmed by | {{ROLE who confirms an AI-drafted defect, e.g. DEVELOPER running the test}} |
| Notification channel | {{TRACKER / CHAT / EMAIL / NONE - and target, e.g. Jira project ABC}} |
| Notify when | After the defect is confirmed by a person; never automatically |
| Re-test | The test cases that found it are re-run on the fixed build; the defect closes only on PASSED with evidence |

## 10. Exit Criteria
<!-- Org defaults (fixed rows). Projects may add stricter rows; targets may be raised, never lowered. -->
| Criterion | Target |
|-----------|--------|
| Planned test cases executed | 100% |
| Test cases of MUST SRs passed | 100% |
| All test cases passed | >= 95% |
| Acceptance criteria covered by at least one test case | 100% |
| Open BLOCKER defects | 0 |
| Open CRITICAL defects | 0 |
| Open MAJOR defects | Only with written acceptance by the Client |

## 11. Roles
| Activity | Responsible |
|----------|-------------|
| Test strategy | Tech Leader drafts; Project Leader approves (gate T.1) |
| SR test cases and test data | {{ROLE e.g. the SR's developer with the AI}} |
| Automation scripts | {{ROLE}} |
| Test execution | {{ROLE}} |
| Defect confirmation | {{ROLE}} |
| Test reports | {{ROLE}} |

## 12. Change History
| Version | Date | Change | Author | CR ID |
|---------|------|--------|--------|-------|
| {{X.Y}} | {{YYYY-MM-DD}} | {{CHANGE}} | {{NAME (ROLE)}} | {{N/A - test strategy}} |
