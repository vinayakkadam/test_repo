<!-- AIDLC-TEMPLATE: TPL-CHECKLIST v1.0 | Do not edit this line -->
<!-- Org default checklist. Shipped with the skill and copied to tools/aidlc/review/. Changed only by the skill owner. -->
# Review Checklist: ORG

## 1. Document Control
| Field | Value |
|-------|-------|
| Scope | ORG |
| Version | 1.0 |
| Status | APPROVED |
| Owner | AIDLC skill owner (ORG) |
| Date | 2026-11-28 |

## 2. Rules
| Rule ID | Area | Check | Severity | How to check |
|---------|------|-------|----------|--------------|
| CHK-01 | Requirement fit | Every B#, ER# and VR# of the SR is implemented, and nothing outside the SR is | BLOCKER | Compare the diff with brief section 4 and the change list |
| CHK-02 | Requirement fit | Every error condition ER# returns the response and message defined in the SR and design | MAJOR | Trace each ER# to code and to a test |
| CHK-03 | Requirement fit | Every validation VR# is enforced on the server side, not only in the UI | MAJOR | Find the server-side check for each VR# |
| CHK-04 | Architecture | Code sits in the component paths of ARCHITECTURE.md 11.1 and follows the dependency rules in 11.2 | BLOCKER | Check file paths and imports against the guardrails |
| CHK-05 | Architecture | No library, framework or pattern outside ARCHITECTURE.md section 8 and accepted ADRs | BLOCKER | Check new imports and package files |
| CHK-06 | Contracts | API requests and responses match the contract file exactly (names, types, status codes) | BLOCKER | Compare handlers and DTOs with the contract operations in the brief |
| CHK-07 | Contracts | Database changes go through a migration and are additive unless a CR allows otherwise | MAJOR | Look for schema changes outside migrations or destructive statements |
| CHK-08 | Error handling | Errors follow the convention in ARCHITECTURE.md 11.3; nothing is swallowed silently | MAJOR | Check catch blocks and error mapping |
| CHK-09 | Tests | Every acceptance criterion has a test whose name contains its AC ID, including negative ones | BLOCKER | Match the test plan with the test files |
| CHK-10 | Tests | Tests assert behaviour with literal values from the AC; no empty or always-passing tests | MAJOR | Read assertions |
| CHK-11 | Readability | Names follow ARCHITECTURE.md 11.3; functions do one thing; no dead or commented-out code | MINOR | Read the diff |
| CHK-12 | Logging | Logging follows the convention; no personal or secret data in logs | MAJOR | Check log statements |
| CHK-13 | Configuration | No hard-coded environment values (URLs, hosts, limits); config comes from the defined source | MAJOR | Search literals in the diff |
| CHK-14 | Performance | No query or remote call inside a loop over unbounded data; pagination where lists can grow | MAJOR | Check loops around data access |
| CHK-15 | Maintainability | No duplicated logic that already exists in the codebase; reuse shared helpers | MINOR | Search for similar functions |
| CHK-16 | Scope | No unrelated refactoring or formatting changes outside the change list | MAJOR | Compare the diff with the change list |

## 3. Stricter Severity for Org Rules
| Rule ID | Org severity | Project severity | Reason |
|---------|--------------|------------------|--------|
| N/A - org file | N/A | N/A | N/A |

## 4. Change History
| Version | Date | Change | Author | CR ID |
|---------|------|--------|--------|-------|
| 1.0 | 2026-11-28 | Initial org checklist | AIDLC skill owner (ORG) | N/A - review rules |
