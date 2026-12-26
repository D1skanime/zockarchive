# Phase 86: ZA: Anbieter-IDs aus Community-Paket im Schnellscan verwenden - Context

**Gathered:** 2026-12-26
**Status:** Ready for planning
**Mode:** Autonomous, requirements supplied by the job brief
**ki-run job:** `261226-6373`

This phase is bound to the active job through
`.planning/ki-run/261226-6373.json`, whose `phase_dir` names this directory.

<domain>
## Phase Boundary

Resolve active, approved community identity references from the supplied Game
Boy package for previously unassigned scan candidates, then use the existing
provider adapters, catalog association lifecycle, and bounded media import
path. The work must remain conservative: ambiguous, revoked, contradictory,
or provider-failing references stay open and are reported. It must not create
a parallel search, media, or learning pipeline.

</domain>

<decisions>
## Implementation Decisions

### Community evidence resolution
- Only active, approved community references from the imported package may be
  considered for an unassigned title.
- Identity is unique only when platform, provider, and corroborating identity
  evidence agree. Region, edition, and series remain distinct.
- Personal confirmed mappings and exact hash evidence take precedence. Imported
  evidence retains Community provenance and never becomes a personal learning
  confirmation.
- Ambiguous, revoked, conflicting, or insufficiently evidenced candidates must
  remain unassigned with an attributable reason.

### Provider and media lifecycle
- A selected reference is fetched by its provider-qualified ID through the
  existing provider adapter and its result is validated before the regular scan
  applies it.
- Existing catalog, confidence, rollback, learning, and media ownership rules
  remain authoritative. Do not add another pipeline or mutate complete records
  on every scan.
- Missing media may be imported through the existing bounded role selection and
  retrieval rules. Existing protected, manual, and deliberately cleared media
  stays authoritative.
- A provider error is an explicit outcome, never success inferred from an
  existing file, name similarity, or incidental hash match.

### Package and evidence contracts
- Inspect the supplied manifest and JSONL model before implementation. Extend
  the compatible package format only if a required identity fact is absent, and
  regenerate the private package only from already evidenced data.
- Do not manually populate expected provider IDs in a result database.
- Preserve the package, existing evidence, and predecessor lifecycle contracts.

### UAT and isolation
- The acceptance run uses the same 52 read-only NAS folders in an empty isolated
  Dev database and separate media path. The old Dev database and media remain
  untouched and NAS paths are never written.
- Report the source of each adopted ID, actual provider calls, saved media, open
  references, and provider errors. Compare a small identical sample without
  community evidence. The data logger remains unassigned.
- Treat ScreenScraper 403 as a separately documented provider failure. Do not
  retry external providers in loops or use live third-party lookups during
  verification.

### the agent's Discretion
- Choose the smallest compatible schema, resolver placement, database migration
  details, and internal observability shape after inspecting the existing
  Phase 85 contracts.
- Split the work into at most eight dependency-ordered plans and include
  documentation updates for every changed responsibility or data flow.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Existing lifecycle and community evidence
- `.planning/phases/85-za-lerntransfer-reale-gb-befunde-und-community-lernwissen/85-CONTEXT.md` - locked provenance, revocation, and package decisions.
- `.planning/phases/85-za-lerntransfer-reale-gb-befunde-und-community-lernwissen/85-05-PLAN.md` - versioned community evidence schema and staged projection.
- `.planning/phases/85-za-lerntransfer-reale-gb-befunde-und-community-lernwissen/85-06-PLAN.md` - import and export operator contract.
- `docs/BACKEND_ARCHITECTURE.md` - backend responsibility and persistence documentation to keep current.

### Supplied private evidence
- `/home/d1sk/ki-run/tasks/za-gb-de-uat-package/manifest.json` - private package manifest, read-only.
- `/home/d1sk/ki-run/tasks/za-gb-de-uat-package/entries-00001.jsonl` - private community reference entries, read-only.
- `/home/d1sk/ki-run/tasks/za-gb-de-uat-package/RESULT.md` - baseline empty-schema scan and provider failure evidence.

</canonical_refs>

<specifics>
## Specific Ideas

- The package contains 51 games, 138 provider references, and 48 active learning
  examples. The baseline has 52 NAS folders, including one data logger which
  must remain unassigned.
- A baseline quick scan in an empty schema yielded zero provider IDs, catalog
  links, and images. ScreenScraper returned HTTP 403; the existing unique-link
  helper requires a previously stored ID.
- Before live acceptance, do not add tests or run test suites. The required
  pre-UAT evidence is targeted typecheck, lint, and build only.

</specifics>

<deferred>
## Deferred Ideas

None. Browser/live UAT, post-approval tests, release, tag, production update,
and any public publication are outside this phase.

</deferred>
