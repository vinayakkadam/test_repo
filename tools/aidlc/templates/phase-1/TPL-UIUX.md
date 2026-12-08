<!-- AIDLC-TEMPLATE: TPL-UIUX v2.3 | Do not edit this line -->
<!-- DESIGN DEPTH: Stage 3 fixes sections 2, 3, 4 (ID, name, purpose) and 5. Wireframes, layout, elements, states and final messages are designed per SR in Phase 3 and hold "Pending - Phase 3 (<SR ID>)" until then, unless the screen is marked "Required at Stage 3 (tailoring)".
Written so an LLM can build and test the UI without guessing. Each fact lives in one place: SR links only in section 8; actors and goals in the CRS's use cases; the component library in ARCHITECTURE.md section 8. -->
# UI and UX Design: {{PROJECT_NAME}}

## 1. Document Control
| Field | Value |
|-------|-------|
| Project | {{PROJECT_NAME}} ({{CODE}}) |
| Version | {{X.Y}} |
| Status | {{DRAFT / IN REVIEW / APPROVED}} |
| Prepared by | {{NAME (ROLE)}} |
| Date | {{YYYY-MM-DD}} |
| Input SRS version | {{SRS_BASELINE_VERSION}} |

## 2. Design Standards
| Item | Value |
|------|-------|
| Accessibility target | {{e.g. WCAG 2.1 AA}} |
| Supported platforms and devices | {{PLATFORMS}} |
| Supported browsers | {{BROWSERS or N/A - not web}} |
| Responsive breakpoints | {{e.g. mobile < 768 px, tablet 768-1199 px, desktop >= 1200 px or N/A - single layout}} |
| Component library | {{NAME - must be listed in ARCHITECTURE.md section 8}} |
| Design tokens source | {{EXACT FILE PATH OR PACKAGE for colours, typography, spacing}} |
| Test ID convention | {{e.g. data-testid="<screen>-<element>" in kebab case}} |
| Localisation | {{LANGUAGES or N/A - single language}} |
| i18n key convention | {{e.g. <screen>.<element>.<purpose> or N/A - single language}} |

## 3. User Journeys
<!-- A journey is a use case played out across screens. Journey ID: <CODE>-JRN-## . Actor and goal come from the use case; do not repeat them. -->
| Journey ID | Use case ID | Screen sequence |
|------------|-------------|-----------------|
| {{CODE}}-JRN-{{##}} | {{UC_ID}} | {{SCR_IDS in order, separated by " > "}} |

## 4. Screen Inventory
<!-- Screen ID: <CODE>-SCR-## . Wireframe file: "Pending - Phase 3 (<SR ID>)" at Stage 3; once designed, stored in the repository at docs/specs/design/ui/wireframes/<Screen ID>.png or .svg . Detailed design: "Pending - Phase 3 (<SR ID>)", "Done (vX.Y, <Review ID>)" or "Required at Stage 3 (tailoring)".
Legacy projects: every screen already in the product is listed first with "Existing (as-is)" (wireframe file: a screenshot path, or "N/A - existing screen"), or "Change - Phase 3 (<SR ID>)" when an approved SR changes it (designed at that SR's gate 3.2). Changing an "Existing (as-is)" screen later needs a change request. -->
| Screen ID | Name | Purpose | Wireframe file | Detailed design |
|-----------|------|---------|----------------|-----------------|
| {{CODE}}-SCR-{{##}} | {{NAME}} | {{PURPOSE}} | {{Pending - Phase 3 (SR ID) / docs/specs/design/ui/wireframes/SCR_ID.png / N/A - existing screen}} | {{Pending - Phase 3 (SR ID) / Done (vX.Y, RV ID) / Required at Stage 3 (tailoring) / Existing (as-is) / Change - Phase 3 (SR ID)}} |

## 5. Navigation Map
```mermaid
{{MERMAID_DIAGRAM: screens as nodes with SCR IDs, navigation as edges}}
```

## 6. Screen Specifications
<!-- One block per screen in the Screen Inventory, in the same order. At Stage 3 every cell below the heading may hold "Pending - Phase 3 (<SR ID>)"; all of it is completed in the SR's detailed design, unless the screen is marked "Required at Stage 3 (tailoring)". -->
<!-- repeat -->
### {{SCREEN_ID}}: {{SCREEN_NAME}}
| Field | Value |
|-------|-------|
| Entry points | {{FROM_WHICH_SCREENS_OR_ACTIONS}} |
| Layout | {{REGIONS TOP TO BOTTOM, e.g. header with title; search bar; results list; footer with pagination}} |
| APIs used | {{API_IDS or N/A - none}} |

| Element ID | Element | Type | Behaviour | Validation | Data source |
|------------|---------|------|-----------|------------|-------------|
| {{TEST_ID per convention}} | {{ELEMENT}} | {{BUTTON / INPUT / LIST / TEXT / LINK / ...}} | {{BEHAVIOUR}} | {{VALIDATION or N/A}} | {{API_ID / ENT_ID or N/A}} |

| State | What the user sees |
|-------|--------------------|
| Loading | {{DISPLAY}} |
| Empty | {{DISPLAY or N/A - never empty}} |
| Error | {{DISPLAY}} |
| Success | {{DISPLAY}} |
<!-- /repeat -->

## 7. Messages and UX Copy
<!-- Message ID: <CODE>-MSG-### . Source: the SR error it presents (<SR ID>-ER#), the SR behaviour (<SR ID>-B#), or GENERAL. At Stage 3 a single row "Pending - Phase 3" is allowed; exact text is added per SR in Phase 3. -->
| Message ID | Screen ID | Source | Context | Text | i18n key |
|------------|-----------|--------|---------|------|----------|
| {{CODE}}-MSG-{{###}} | {{SCR_ID}} | {{SR_ID-ER# / SR_ID-B# / GENERAL}} | {{WHEN_SHOWN}} | {{EXACT_TEXT}} | {{KEY or N/A - single language}} |

## 8. SR Coverage
<!-- The only place SRs are linked to the UI. One row per approved SR; every approved SR must appear. -->
| SR ID | Screen IDs | Journey IDs |
|-------|------------|-------------|
| {{SR_ID}} | {{SCR_IDS or N/A - no UI}} | {{JRN_IDS or N/A - no UI}} |

## 9. Change History
| Version | Date | Change | Author | CR ID |
|---------|------|--------|--------|-------|
| {{X.Y}} | {{YYYY-MM-DD}} | {{CHANGE}} | {{NAME (ROLE)}} | {{CR_ID or N/A - initial}} |
