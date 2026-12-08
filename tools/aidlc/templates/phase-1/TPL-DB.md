<!-- AIDLC-TEMPLATE: TPL-DB v2.2 | Do not edit this line -->
<!-- DESIGN DEPTH: Stage 3 fixes the logical model: sections 2-6 and 8, with classification at entity and key-attribute level. The physical design (columns, types, constraints, indexes, relationships in the schema file), column-level classification, migrations and seed data are completed in Phase 3 by the detailed design of the FIRST SR (in plan order) that uses the entity, unless the entity is marked "Required at Stage 3 (tailoring)".
Each fact lives in one place: physical structure ONLY in the schema file; database technology and version ONLY in ARCHITECTURE.md section 8; SR links ONLY in section 8. -->
# Database Design: {{PROJECT_NAME}}

## 1. Document Control
| Field | Value |
|-------|-------|
| Project | {{PROJECT_NAME}} ({{CODE}}) |
| Version | {{X.Y}} |
| Status | {{DRAFT / IN REVIEW / APPROVED}} |
| Prepared by | {{NAME (ROLE)}} |
| Date | {{YYYY-MM-DD}} |
| Input SRS version | {{SRS_BASELINE_VERSION}} |

## 2. Database Overview
| Item | Value |
|------|-------|
| Database technology | {{NAME - as listed in ARCHITECTURE.md section 8}} |
| Hosting | {{HOSTING}} |
| Schema file | {{PATH, e.g. docs/specs/design/db/schema.sql}} |
| Schema format | {{SQL DDL / DBML / OTHER}} |
| Naming convention | {{TABLES, COLUMNS, KEYS, INDEXES, CONSTRAINTS}} |
| Migration approach | {{TOOL, LOCATION OF MIGRATIONS, NAMING e.g. one migration per SR named <SR ID>_<description>}} |
| Backup and retention | {{POLICY}} |

## 3. Schema Change Policy
<!-- Fixed baseline below stays as is. Add project-specific rules in the table, or one row "N/A - none". -->
The first SR (in plan order) that uses an entity defines its physical table in
the schema file and its migration. Later SRs may make additive changes (new
nullable columns, new tables, new indexes) through reviewed migrations. A
destructive change to an approved table (dropping or renaming a table or
column, changing a type, making a nullable column NOT NULL, tightening a
constraint) requires a change request and a migration plan for existing data.
Every change to the schema file has a matching migration, and vice versa.

| # | Project-specific rule |
|---|-----------------------|
| 1 | {{RULE or N/A - none}} |

## 4. Entity Relationship Diagram
```mermaid
{{MERMAID_ERDIAGRAM: logical entities labelled with ENT IDs and their relationships}}
```

## 5. Entity Inventory
<!-- Entity ID: <CODE>-ENT-## . Owning component: the only component allowed to write this entity (from ARCHITECTURE.md section 4). Expected volume: rows now and growth, e.g. "10k rows, +2k/month". Physical design: "Pending - Phase 3 (<SR ID>)", "Done (vX.Y, <Review ID>)" or "Required at Stage 3 (tailoring)".
Legacy projects: every table or collection already in the database is listed first with "Existing (as-is)" (its physical structure is in the schema file, taken from the current schema), or "Change - Phase 3 (<SR ID>)" when an approved SR changes it (designed at that SR's gate 3.2, with a migration). Changing an "Existing (as-is)" entity later needs a change request. Existing entities are classified at Stage 3 like new ones. -->
| Entity ID | Table or collection | Description | Owning component | Key attributes | Expected volume | Physical design |
|-----------|---------------------|-------------|------------------|----------------|-----------------|-----------------|
| {{CODE}}-ENT-{{##}} | {{TABLE_NAME}} | {{DESCRIPTION}} | {{CMP_ID}} | {{IDENTIFIER_AND_MAIN_ATTRIBUTES}} | {{VOLUME_AND_GROWTH}} | {{Pending - Phase 3 (SR ID) / Done (vX.Y, RV ID) / Required at Stage 3 (tailoring) / Existing (as-is) / Change - Phase 3 (SR ID)}} |

## 6. Data Classification and Retention
<!-- Stage 3: one row per entity, or per key attribute holding personal or confidential data. Phase 3: column-level rows are added when the physical table is designed. Attribute: "(entity)" for a whole-entity row, otherwise the attribute or column name. -->
| Entity ID | Attribute | Classification | Retention | Protection |
|-----------|-----------|----------------|-----------|------------|
| {{ENT_ID}} | {{(entity) / ATTRIBUTE_OR_COLUMN}} | {{PUBLIC / INTERNAL / CONFIDENTIAL / PERSONAL}} | {{PERIOD}} | {{ENCRYPTION / MASKING / NONE}} |

## 7. Migration and Seed Data
<!-- Added per SR in Phase 3. At Stage 3 a single row "Pending - Phase 3" is allowed. -->
| # | Item | SR ID | Approach |
|---|------|-------|----------|
| 1 | {{MIGRATION_OR_SEED_ITEM or Pending - Phase 3}} | {{SR_ID or Pending}} | {{APPROACH or Pending}} |

## 8. SR Coverage
<!-- The only place SRs are linked to data. One row per approved SR; every approved SR must appear. -->
| SR ID | Entity IDs |
|-------|------------|
| {{SR_ID}} | {{ENT_IDS or N/A - no data stored}} |

## 9. Change History
| Version | Date | Change | Author | CR ID |
|---------|------|--------|--------|-------|
| {{X.Y}} | {{YYYY-MM-DD}} | {{CHANGE}} | {{NAME (ROLE)}} | {{CR_ID or N/A - initial}} |
