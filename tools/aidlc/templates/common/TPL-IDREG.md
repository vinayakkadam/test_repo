<!-- AIDLC-TEMPLATE: TPL-IDREG v2.3 | Do not edit this line -->
# ID Registry: {{PROJECT_NAME}} ({{CODE}})

## 1. Issued IDs
<!-- One row per issued ID, in the order issued. Never delete or renumber a row.
Get every new ID from: python3 scripts/id_registry.py next --type <CRS|UC|IS|QE|SR> [--crs ##] [--as "<your name>"]
Registered types: CRS, UC (use case), IS (other in-scope item), QE (quality expectation), SR.
Not registered: use case step and flow IDs (S#, A#, E#) and design IDs (CMP, ADR, INT, JRN, SCR, MSG, API, ENT).
Parent: N/A - top level for CRSs; the CRS ID for UC, IS, QE and SR.
CRS Owner: CRSs only, mandatory from the moment the CRS ID is issued - the one person who drafts the CRS and issues IDs under it (name exactly as in the Team table of AIDLC-STATE.md; may be the Project Leader). Only the Project Leader sets or changes it. UC, IS, QE and SR rows: N/A - CRS owner.
Current version: the item's document version; UC, IS and QE carry their CRS's version.
Status: Draft / In review / Approved / Changed (CR-###) / Dropped.
Related IDs: Split from <ID> / Merged into <ID> / Replaces <ID> / Replaced by <ID>, several separated by "; ", or N/A - none.
Tracker key: the item's key in the project tracker, or N/A - not synced. -->
| ID | Type | Title | Parent | CRS Owner | Current version | Status | Related IDs | Tracker key | Issued on | Notes |
|----|------|-------|--------|------------|-----------------|--------|-------------|-------------|-----------|-------|
| {{ID}} | {{CRS / UC / IS / QE / SR}} | {{TITLE}} | {{CRS_ID or N/A - top level}} | {{OWNER NAME for CRSs / N/A - CRS owner}} | {{vX.Y}} | {{STATUS}} | {{RELATED or N/A - none}} | {{KEY or N/A - not synced}} | {{YYYY-MM-DD}} | {{NOTES or N/A}} |
