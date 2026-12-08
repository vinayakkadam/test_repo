<!-- AIDLC-TEMPLATE: TPL-INCOV v1.1 | Do not edit this line -->
<!-- Proves that every requirement statement in the client's input landed in a CRS or in a CRS's Out of Scope. Built in Stage 1 step 6, reviewed and approved with the CRSs, updated whenever a new input arrives.
Lands in - one or more of, separated by "; ":
  CRS, use case, step/flow, IS or QE ID (e.g. CHATBOT-CRS-01-UC01-S3)
  "<CRS ID> SC <n>"   success criterion row n in CRS section 6
  "<CRS ID> RULE <n>" business rule row n in CRS section 7
  "<CRS ID> OOS <n>"  Out of Scope row n in CRS section 5.3
  "UNMAPPED"           not yet placed - blocks submission for review -->
# Input Coverage: {{PROJECT_NAME}}

## 1. Document Control
| Field | Value |
|-------|-------|
| Project | {{PROJECT_NAME}} ({{CODE}}) |
| Version | {{X.Y}} |
| Status | {{DRAFT / IN REVIEW / APPROVED}} |
| Prepared by | {{NAME (ROLE)}} |
| Date | {{YYYY-MM-DD}} |

## 2. Input Sources
<!-- Source ID: IN## . Location: a path in the repository (default docs/specs/inputs/<YYYY-MM-DD>-<short-name>.<ext>), or "RESTRICTED: <location>" when the project recorded under Tailoring that inputs are kept outside the repository. -->
| Source ID | Location | Received on | Provided by | Description |
|-----------|----------|-------------|-------------|-------------|
| {{IN##}} | {{PATH / RESTRICTED: LOCATION}} | {{YYYY-MM-DD}} | {{NAME (ROLE / ORGANISATION)}} | {{WHAT_IT_IS}} |

## 3. Requirement Statements
<!-- One row per requirement statement in the inputs. Statement ID: <Source ID>-S### (e.g. IN01-S004). Reference: page, paragraph or line in the source. Statement: the client's wording, shortened only if very long. Resolution: how an UNMAPPED statement was settled, or "N/A - mapped". -->
| Statement ID | Reference | Statement | Lands in | Resolution |
|--------------|-----------|-----------|----------|------------|
| {{IN##-S###}} | {{PAGE / PARAGRAPH / LINE}} | {{STATEMENT}} | {{IDS / CRS_ID SC n / CRS_ID RULE n / CRS_ID OOS n / UNMAPPED}} | {{N/A - mapped / RESOLUTION}} |

## 4. Coverage Summary
<!-- Counts of statements in section 3. A statement landing in both a CRS item and Out of Scope counts as mapped. Verified by id_registry.py check. -->
| Measure | Count |
|---------|-------|
| Requirement statements | {{N}} |
| Mapped to CRS items | {{N}} |
| Out of scope only | {{N}} |
| Unmapped | {{N}} |

## 5. Change History
| Version | Date | Change | Author | CR ID |
|---------|------|--------|--------|-------|
| {{X.Y}} | {{YYYY-MM-DD}} | {{CHANGE}} | {{NAME (ROLE)}} | {{CR_ID or N/A - initial}} |
