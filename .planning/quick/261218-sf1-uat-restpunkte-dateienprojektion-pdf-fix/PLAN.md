---
quick_id: 261218-sf1
status: complete
job_id: 261218-2915
---

# UAT rest points: Files projection, PDF fixture, and mobile footer

## Scope

Preserve the Root-accepted ROM24 readiness/category behavior, desktop dialog
width, and Operator_Guide removal persistence. Correct only the remaining
Files tab projection, remaining UAT PDFs, and compact mobile footer layout.
Root performs authenticated browser UAT.

## Plan

1. Make FilesTab treat a persisted manifest `unassigned` override as the
   effective category and a dedicated unassigned navigation group, exposing the
   existing manual-assignment action again without changing source data.
2. Replace the remaining synthetic PDF fixture bytes with valid multi-page PDF
   documents in the existing ignored Dev library, then inspect their document
   structure locally without modifying readiness records.
3. Extract the responsive selection footer as a focused feature composite that
   keeps desktop actions aligned and stacks the mobile summary/action cleanly.
4. Update architecture documentation and quick state, run targeted static
   checks only, write the summary, and commit.

## Acceptance

- A removed manual remains visible as an original file under Nicht zugeordnet,
  and the row can be marked as a manual again.
- Guide and Reference UAT PDFs are valid two-page documents.
- The xs footer has readable selection text and a full-width queue action;
  desktop layout and free selection remain intact.
