# Phase 85: ZA Lerntransfer, reale GB-Befunde und Community-Lernwissen - Context

**Gathered:** 2026-12-24
**Status:** Ready for planning
**Source:** ki-run job 261224-3ae8, user-approved follow-up after job 261223-d4e0

<domain>
## Phase Boundary

Make confirmed manual corrections transferable to genuinely unseen scan names without
turning rank values into probabilities or conflating title variants. Repair the safe
Game Boy hash lookup path and the confirmed learning-evidence lifecycle defects.
Extend the existing local community catalog with a versioned, revocable exchange
contract for approved learning evidence, stable game identities and confirmed provider
links. Provider search, aliases, platform relevance, source provenance and animated
Hero selection must remain bounded and understandable.

This phase does not erase GB data, alter NAS files, release, tag, deploy, publish a
public package, or claim the future destructive restore-and-rescan acceptance test.
</domain>

<decisions>
## Implementation Decisions

### Learning and scan safety
- Learn reusable query transformations from explicit original-context to confirmed
  identity pairs. Retain original name, region, language, serial, sequel and edition
  as durable identity signals. Derived queries are search inputs only, never an
  equivalence assertion.
- Preserve hash identity before text similarity. A scan may use bounded, cached query
  variants and must remain open when evidence is ambiguous, incomplete, withdrawn or
  platform-incompatible.
- Automatic matches and duplicated imports are not independent human training examples.
  Personal active confirmations override community proposals. A retraction immediately
  excludes its evidence from materialized links, training and suggestions.
- Compare the existing ranker to suitable established library capabilities before
  selecting a model. Do not expose raw ranks as calibrated probabilities without an
  explicit calibration contract and documented limitations.
- Repair `record_confirmation` so compatible independently confirmed provider links for
  one source context survive. A provider-specific replacement or retraction affects
  only its evidence; explicit whole-ROM unmatch can retract the complete association.
  Historical migration must not revive actually retracted or false evidence.

### Game Boy scanner and provider behavior
- Let ScreenScraper consider eligible ROM main files relative to the captured game
  directory, including a single GB ROM inside its game folder. Preserve platform and
  path boundaries; do not select arbitrary nested manuals, OSTs or the largest file.
  Treat multiple candidate ROMs explicitly.
- Use available checksums and alias knowledge for matching existing inventory while
  keeping non-game, utility, homebrew and unknown outcomes distinct from a normal game
  or a BIOS identity.
- Normalize diacritics and ASCII transliteration for query variants. Group compatible
  provider aliases intelligibly without merging different sequels, remakes, hacks,
  editions or platforms. Keep cover/media candidates independent.
- Make explicitly selected providers authoritative, including no unselected automatic
  Steam association. Investigate provenance rather than hiding an undesired link.
- Surface provider-description conflicts and provenance as resolvable source facts;
  a confirmed provider link does not make all of its text universally authoritative.
- Preserve existing manual Hero, Logo and image selection. Add reproducible handling of
  a genuine animated asset and bounded automatic choice only, without refreshes on each
  quick scan.

### Community learning package
- Exchange declarative, versioned, reviewable evidence rather than executable models or
  foreign learned weights. Build local derived state from approved community evidence
  plus local personal evidence.
- Package entries may contain only portable original naming context, stable
  game/platform identity, provider namespace and ID, aliases, region, edition,
  validity, provenance, revision, retraction and conflict data. They must never contain
  installation-local ROM/user IDs, account data, credentials or private paths.
- Extend export/import coherently with catalog game identities and confirmed provider
  links needed for fast local re-scans. Document that provider references are not media
  bytes and whether media is later downloaded through ordinary provider policy.
- Reuse existing package trust, staging, generation and rollback boundaries. Only the
  human approves official community publication; submission/distribution is not an
  existing public service and must be described honestly.
- Imports, updates, rollbacks and revocations are idempotent. Community failures never
  remove personal mappings.

### Acceptance and safety boundary
- The 52-name mapping list is evidence of manual identification, not a DB, media or
  learning-history backup. The named task files were not present in this checkout or
  assigned job workspace at context collection and must be located or represented by
  their recorded facts without inventing fixtures.
- Before human live UAT, do not create or run new tests, test suites, browser harnesses,
  browser checks, external-provider calls, database resets or NAS writes. Allowed
  evidence is typecheck, lint, build and static/backend compilation as applicable.
- The later human-authorized restore, backup, controlled cleanup and A/B/C community
  measurements remain a UAT procedure, not an implementation shortcut.

### the agent's Discretion
- Select small coherent modules, schema names, migration strategy, bounded cache keys,
  provider adapter integration points and UI placement from current code conventions.
- Keep implementation to eight or fewer dependency-ordered plans. If the researched
  scope cannot fit, stop with a concrete split proposal rather than exceeding the cap.
</decisions>

<code_context>
## Existing Code Insights

### Reusable Assets
- `backend/handler/metadata/learning/scan_decision.py` provides bounded,
  version-checked exact/open/suggestion decisions but currently has no learned query
  transformation path.
- `backend/handler/metadata/learning/repository.py` materializes active events,
  links, candidate projections and ranker state. Its confirmation loop currently
  deactivates different targets sharing a source context.
- `backend/handler/metadata/ss_handler.py`, scan metadata pipeline modules and
  `backend/handler/filesystem/rom_scan_hashing.py` own provider lookup and scan facts.
- `backend/handler/metadata_catalog/{package,importer,exporter,curation}.py` and
  `metadata_catalog_handler.py` provide existing package validation, staged activation,
  rollback and positive-list curation boundaries.

### Established Patterns
- Provider targets use namespace plus provider ID, and scan decisions fail open on
  unavailable or stale derived state.
- Catalog content uses strict versioned packages and immutable generation activation.
- Backend ownership is endpoint to handler to database/metadata adapter. Any API shape
  change requires generated frontend contract work and frontend typecheck.

### Integration Points
- Manual match and scan metadata pipeline code own confirmation capture and applying
  validated provider results.
- ScreenScraper lookup eligibility is owned by its metadata handler and must consume
  scan file facts without bypassing the scanner lifecycle.
- Catalog export/import UI and protected routes are the only acceptable surfaces for
  community package workflow changes.
</code_context>

<specifics>
## Specific Ideas

- Validate the documented GB cases, including ROM7088 direct hash result 66727,
  regional naval aliases, Glücksrad transliteration, Mystic Quest platform ranking,
  explicit provider selection, the non-game Datenlogger and the animated SGDB Hero.
- Distinguish confirmed defects from observations whose provider origin remains to be
  traced, including Jurassic Park, Monopoly and Montezuma descriptions.
</specifics>

<deferred>
## Deferred Ideas

- Public community upload/distribution service, contributor accounts and automatic
  official publication.
- Human-controlled full backup, destructive GB cache cleanup, community-only versus
  learning-only measurement, rollback live validation and post-acceptance tests.
</deferred>
