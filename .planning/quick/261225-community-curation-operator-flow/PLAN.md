---
quick_id: 261225-community-curation-operator-flow
title: Complete local community-learning curation and withdrawal flow
status: in_progress
job_id: 261224-3ae8
---

# Complete the private community-curation operator flow

## Scope

Repair the proven UAT gap in the existing Metadata Sources curation surface.
An operator must be able to review a private, path-free proposal derived from
real confirmed local learning links, selectively release portable stable
identity, platform, provider references, aliases and learning evidence, export
a schema-2 package, and create a protected local withdrawal package. No action
publishes an official package, imports, activates, deletes, or mutates either
of the two existing UAT drafts. Draft changes must reset their form and prior
downloads when the selected target changes.

## Steps

1. Inspect the curation, package schema, generation lifecycle, learning-link
   and v2 settings contracts. Add a narrow server-side proposal projection from
   existing active human-confirmed links and stable local provider identifiers.
   It must reject filesystem paths, never expose IDs/accounts/ROM paths, and
   remain a proposal until individual fields have explicit publication rights.
2. Extend private draft storage/API so the UI can accept a selected proposal
   field without hand-authored JSON. Keep the existing exporter allow-list and
   schema-2 validation authoritative. Add an explicit, local-only withdrawal
   draft/export path that emits tombstoned evidence against selected reviewed
   evidence without activating or publishing anything.
3. Update the v2 Metadata Sources component with reviewable proposal cards,
   per-field confirmation, protected withdrawal action/status, and generation
   state that distinguishes Activate from Rollback. Bind form and download state
   to the current draft identity, clearing stale title/provenance/rights and
   generated downloads on a target switch. Reuse existing primitives and
   localized strings.
4. Update metadata-catalog architecture/operator documentation for the real
   curation and withdrawal workflow. Run only affected build/type/static checks,
   no tests or browser automation. Write SUMMARY.md, update STATE.md, inspect
   the final diff, and commit on the assigned branch. Human browser UAT remains
   the acceptance boundary.

## Acceptance criteria

- A real confirmed personal provider link can be displayed only as a private,
  reviewable portable proposal, then selected field-by-field for schema-2
  export without paths, local IDs, credentials, media or raw payloads.
- Exported reviewed fields contain stable identity/platform/provider links and
  declarative learning evidence, while unreviewed or sensitive data stays out.
- The UI offers a visible protected local community-evidence withdrawal flow
  and shows its status without presenting it as official publication.
- Changing draft target cannot retain another draft's title, provenance, rights
  toggle or generated package downloads.
