# Phase 92: ZA Community Management - Context

**Gathered:** 2026-12-29
**Status:** Discussed; technical implementation and verification recorded
**Job ID:** 261229-3c52
**Phase directory:** `.planning/phases/92-za-community-management`
**Assignment:** `.planning/ki-run/261229-3c52.json`

<domain>
The full approved Phase E delivers protected community catalog management, bounded
editorial operations, evidence lifecycle, and revision-bound package workflows.
It does not introduce a public contribution interface or modify local knowledge.
</domain>

<decisions>
- The four areas are sequential, independently reviewable work packages in this
  one job: catalog and lists; bulk operations; consequences and learning evidence;
  package history and publication. Do not silently reduce approved scope.
- Reuse catalog, authorization, signing, import, rollback, search, UI and job
  contracts. All filters, stable pagination and selection run server-side.
- Distinguish source, permission, revision, generation and unknown impact. Protect
  personal corrections and independent evidence. Approval alone does not train.
- Bind preview and execution to exact revisions, permissions and base generation.
  Long operations are bounded, asynchronous, resumable and auditable.
- Use real data, bounded responses, measured query plans and incremental metrics.
  Large 100000/500000 runs require separate approval.
- No tests or browser harness before human UAT. Typecheck, lint and build instead.
  Human performs browser UAT; no deployment or access to a real NAS is authorized.
- Approved desktop/mobile sketch is authoritative. Stories and tests follow UAT.
- Technical implementation choices are delegated to the agent.
</decisions>

<canonical_refs>
- `/home/d1sk/ki-run/tasks/za-lernmodell-intelligence-community-gesamtausbau.md`: Phase E, E1-E4 and cross-cutting constraints.
- `/home/d1sk/ki-run/tasks/za-intelligence-community-sketches/za-community-management.html`: approved design.
- `backend/models/metadata_catalog.py`, `backend/endpoints/metadata_catalog.py` and `backend/handler/metadata_catalog/`: existing contracts.
- `CLAUDE.md`: decomposition, documentation and frontend/backend requirements.
</canonical_refs>

<deferred>
Phase F separately checks Asterix cross-provider transfer and automatic detection;
local Erlerntes Wissen belongs to later model management. Large-scale tests and
post-UAT tests/stories remain subject to their explicit approval gates.
</deferred>
