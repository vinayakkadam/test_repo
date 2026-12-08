<!-- AIDLC-TEMPLATE: TPL-SECPOLICY v1.0 | Do not edit this line -->
<!-- Org default security policy. Shipped with the skill and copied to tools/aidlc/review/. Changed only by the skill owner. -->
# Security Policy: ORG

## 1. Document Control
| Field | Value |
|-------|-------|
| Scope | ORG |
| Version | 1.0 |
| Status | APPROVED |
| Owner | AIDLC skill owner (ORG) |
| Date | 2026-11-28 |

## 2. Rules
| Rule ID | Area | Rule | Severity | Reference | How to check |
|---------|------|------|----------|-----------|--------------|
| SEC-01 | Secrets | No secrets, keys, tokens or passwords in code, config, tests or logs | BLOCKER | OWASP ASVS V2.10, V6.4 | Secret scanner result plus reading literals in the diff |
| SEC-02 | Input | All external input is validated on the server for type, length, range and format | BLOCKER | OWASP ASVS V5.1 | Find validation for each input field in the brief's data section |
| SEC-03 | Injection | Database access uses parameterised queries or the ORM; no string-built SQL, shell or LDAP commands | BLOCKER | OWASP ASVS V5.3 | Search for string concatenation in queries and commands |
| SEC-04 | Output | Output to HTML, scripts or documents is encoded for its context | MAJOR | OWASP ASVS V5.3.3 | Check templates and rendering code |
| SEC-05 | Authentication | Every new endpoint or screen requires authentication unless the design marks it public | BLOCKER | OWASP ASVS V4.1 | Compare endpoints with API.md roles and scopes |
| SEC-06 | Authorisation | Access is checked on the server for the specific resource (no relying on hidden UI or IDs) | BLOCKER | OWASP ASVS V4.2 | Look for ownership or scope checks per operation |
| SEC-07 | Data protection | Personal and sensitive data follows DB.md classification: encrypted where required, never logged, minimum fields returned | MAJOR | OWASP ASVS V8 | Compare fields with DB.md section 6 |
| SEC-08 | Errors | Error responses reveal no stack traces, internal names or data from other users | MAJOR | OWASP ASVS V7.4 | Check error mapping and messages |
| SEC-09 | Dependencies | New dependencies have no known high or critical vulnerabilities and an approved licence | BLOCKER | OWASP ASVS V14.2 | Dependency scanner result |
| SEC-10 | Crypto | Only approved algorithms and libraries; no home-made crypto; secure random for tokens | BLOCKER | OWASP ASVS V6 | Search crypto and random calls |
| SEC-11 | Files | Uploaded or read files are checked for type and size, and paths cannot escape their folder | MAJOR | OWASP ASVS V12 | Check file handling code |
| SEC-12 | Transport | Outbound calls use TLS with certificate checks enabled | MAJOR | OWASP ASVS V9 | Check HTTP client settings |
| SEC-13 | Logging | Security events (login, permission denied, admin actions) are logged without sensitive data | MINOR | OWASP ASVS V7.1 | Check log statements around security decisions |
| SEC-14 | Static analysis | SAST findings of high or critical severity are fixed or waived | BLOCKER | Org secure coding standard | SAST scanner result |

## 3. Stricter Severity for Org Rules
| Rule ID | Org severity | Project severity | Reason |
|---------|--------------|------------------|--------|
| N/A - org file | N/A | N/A | N/A |

## 4. Change History
| Version | Date | Change | Author | CR ID |
|---------|------|--------|--------|-------|
| 1.0 | 2026-11-28 | Initial org security policy | AIDLC skill owner (ORG) | N/A - review rules |
