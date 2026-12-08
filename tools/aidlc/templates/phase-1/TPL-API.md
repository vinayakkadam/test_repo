<!-- AIDLC-TEMPLATE: TPL-API v2.2 | Do not edit this line -->
<!-- DESIGN DEPTH: Stage 3 fixes sections 2-6, 8 and 10, the full contracts of every CROSS-TEAM and EXTERNAL endpoint and event, and stubs (method, path, operationId) for every INTERNAL endpoint in the contract file. Internal endpoint detail, examples and SR-specific error codes are completed in Phase 3 by the detailed design of the FIRST SR (in plan order) that uses the endpoint; later SRs reuse it unchanged.
Each fact lives in one place: request/response schemas and examples ONLY in the contract file; SR links ONLY in section 10. -->
# API Design: {{PROJECT_NAME}}

## 1. Document Control
| Field | Value |
|-------|-------|
| Project | {{PROJECT_NAME}} ({{CODE}}) |
| Version | {{X.Y}} |
| Status | {{DRAFT / IN REVIEW / APPROVED}} |
| Prepared by | {{NAME (ROLE)}} |
| Date | {{YYYY-MM-DD}} |
| Input SRS version | {{SRS_BASELINE_VERSION}} |

## 2. API Conventions
| Item | Value |
|------|-------|
| Style | {{REST / GRAPHQL / GRPC / OTHER}} |
| Contract file | {{PATH, e.g. docs/specs/design/api/openapi.yaml}} |
| Contract format | {{OPENAPI 3.x / GRAPHQL SDL / PROTOBUF / ASYNCAPI / OTHER}} |
| Operation ID rule | {{e.g. every operation's operationId equals its API ID}} |
| Base URL pattern | {{BASE_URL}} |
| Versioning | {{STRATEGY, e.g. /v1 path prefix}} |
| Authentication | {{METHOD}} |
| Content type | {{e.g. application/json}} |
| Pagination | {{APPROACH or N/A - none}} |
| Error format | {{STANDARD_ERROR_SHAPE, defined once in the contract file}} |
| Rate limiting | {{LIMITS or N/A - none}} |
| Examples | {{e.g. every operation has at least one success and one error example in the contract file}} |

## 3. Breaking-Change Policy
<!-- Fixed baseline below stays as is. Add project-specific rules in the table, or one row "N/A - none". -->
A breaking change is any change that can make an existing consumer fail:
removing or renaming an endpoint, field, parameter or event; changing a type or
format; making an optional field required; adding a required request field;
changing an error code or status code; tightening validation. A breaking change
to an approved CROSS-TEAM or EXTERNAL contract requires a new API version and a
change request. Non-breaking additions (new optional fields, new endpoints) need
review but no change request.

| # | Project-specific rule |
|---|-----------------------|
| 1 | {{RULE or N/A - none}} |

## 4. Roles and Permission Scopes
| Role or scope | Description |
|---------------|-------------|
| {{ROLE_OR_SCOPE}} | {{WHAT_IT_ALLOWS}} |

## 5. Standard Error Codes
<!-- Codes shared by all endpoints (authentication, authorisation, validation, not found, conflict, rate limit, server error). SR-specific codes go in section 9. -->
| Error code | HTTP status | Condition | Message |
|------------|-------------|-----------|---------|
| {{ERROR_CODE}} | {{STATUS}} | {{CONDITION}} | {{MESSAGE}} |

## 6. Endpoint Inventory
<!-- API ID: <CODE>-API-### (equals the operationId in the contract file). Consumer: INTERNAL / CROSS-TEAM / EXTERNAL. Contract status: "Full (Stage 3)" for CROSS-TEAM and EXTERNAL; "Stub - Phase 3 (<SR ID>)" for INTERNAL until detailed; then "Done (vX.Y, <Review ID>)".
Legacy projects: every endpoint already in the code is listed first with "Existing (as-is)" (its contract describes the code as it is; CROSS-TEAM and EXTERNAL in full, INTERNAL at least as a stub), or "Change - Phase 3 (<SR ID>)" when an approved INTERNAL-consumer SR changes it (designed at that SR's gate 3.2). A CROSS-TEAM or EXTERNAL endpoint that an SR changes is designed in full now: "Full (Stage 3)". Changing an "Existing (as-is)" item later needs a change request. -->
| API ID | Method | Path | Summary | Consumer | Contract status |
|--------|--------|------|---------|----------|-----------------|
| {{CODE}}-API-{{###}} | {{METHOD}} | {{PATH}} | {{SUMMARY}} | {{INTERNAL / CROSS-TEAM / EXTERNAL}} | {{Full (Stage 3) / Stub - Phase 3 (SR ID) / Done (vX.Y, RV ID) / Existing (as-is) / Change - Phase 3 (SR ID)}} |

## 7. Endpoint Notes
<!-- One block per endpoint in the inventory, in the same order. Only what the contract file cannot express. INTERNAL endpoints may hold "Pending - Phase 3 (<SR ID>)" in every cell until detailed. -->
<!-- repeat -->
### {{API_ID}}: {{METHOD}} {{PATH}}
| Field | Value |
|-------|-------|
| Permissions | {{ROLES_OR_SCOPES_FROM_SECTION_4 or N/A - public}} |
| Idempotent | {{YES / NO}} |
| Side effects | {{e.g. sends email, writes audit log, publishes EVT-### or N/A - none}} |
<!-- /repeat -->

## 8. Events
<!-- Asynchronous interfaces: webhooks, queue/topic messages, scheduled callbacks. Event ID: <CODE>-EVT-### . Payload schema lives in the contract file. Zero events: one row "N/A - none". -->
| Event ID | Name | Producer | Consumers | Channel | Delivery guarantee | Consumer type | Contract status |
|----------|------|----------|-----------|---------|--------------------|---------------|-----------------|
| {{CODE}}-EVT-{{### or N/A - none}} | {{NAME or N/A}} | {{CMP_ID or N/A}} | {{CMP_IDS / TEAM / EXTERNAL SYSTEM or N/A}} | {{QUEUE / TOPIC / WEBHOOK URL or N/A}} | {{AT-MOST-ONCE / AT-LEAST-ONCE / EXACTLY-ONCE or N/A}} | {{INTERNAL / CROSS-TEAM / EXTERNAL or N/A}} | {{Full (Stage 3) / Stub - Phase 3 (SR ID) / Done (vX.Y, RV ID) / Existing (as-is) / Change - Phase 3 (SR ID) or N/A}} |

## 9. SR-Specific Error Codes
<!-- Error codes that present a specific SR error. Source: <SR ID>-ER# . At Stage 3 a single row "Pending - Phase 3" is allowed. -->
| Error code | HTTP status | API IDs | Source | Condition | Message |
|------------|-------------|---------|--------|-----------|---------|
| {{ERROR_CODE or Pending - Phase 3}} | {{STATUS or Pending}} | {{API_IDS or Pending}} | {{SR_ID-ER# or Pending}} | {{CONDITION or Pending}} | {{MESSAGE or Pending}} |

## 10. SR Coverage
<!-- The only place SRs are linked to APIs and events. One row per approved SR; every approved SR must appear. -->
| SR ID | API IDs | Event IDs |
|-------|---------|-----------|
| {{SR_ID}} | {{API_IDS or N/A - no API}} | {{EVT_IDS or N/A - none}} |

## 11. Change History
| Version | Date | Change | Author | CR ID |
|---------|------|--------|--------|-------|
| {{X.Y}} | {{YYYY-MM-DD}} | {{CHANGE}} | {{NAME (ROLE)}} | {{CR_ID or N/A - initial}} |
