# Reader and cache handoff

This handoff records bounded observations, not permission to activate catalog
suppression or correction. The public predicate remains true in production;
`require_catalog_suppression_coverage` and
`require_catalog_correction_fence_coverage` unconditionally raise. The legacy
irreversible promotion path remains unavailable. Phase 94 evidence retains the
exact scope and substitutions of `94-VERIFICATION.md` and
`94-FOLLOWUP-CONTRACT.md`.

## Evidence matrix

The wave files identify tested revisions, commands, fixture construction and
limitations. All restricted policies below were injected only in isolated
probes. None demonstrate production suppression.

| Reader or cache | Observed evidence | Remaining boundary |
| --- | --- | --- |
| ROM list, search, count, detail, character and ID indexes, facets | Wave 2: normal 11/12, restricted 11, physical 11/12; real query code, SQLite and FakeRedis | Migrated schemas, supported dialects, real Redis and authorization middleware not established. |
| Metadata ID and hash lookup | Wave 8: actual handlers returned 11 and 12 normally and only 11 under injected restriction; synthetic SQLite without constraints | HTTP middleware, supported dialects and alternate hash/source identity cases remain unproved. |
| Collections, virtual membership, count and size | Wave 3: normal and restricted membership, empty/private collections and physical reads | Middleware, hidden roles, other statistics and supported dialects remain open. |
| Save/state reads, identifiers, downloads and sync negotiation | Wave 4: ownership and restriction, retained ROM-less asset, substituted adapters | Actual storage, migrated schema and middleware remain open; background push/pull is package 5. |
| Screenshot download | Wave 8: actual wrapped body and visibility assertion allowed 11/12 normally, denied 12 with restricted policy; temporary bytes and substituted handler/path/permissions | Middleware, actual storage and role matrix not exercised. |
| Music track and artist/album/genre/year facets | Wave 8 detected 11/12 in both normal and restricted output. Quick `270101-opu` repaired the shared predicate at `aa914f301`; its adapted isolated probe returned 11/12 normally and only 11 and its four facet values under restriction. | Synthetic SQLite, no migrated supported database or HTTP middleware. Earlier Phase 94 music observations retain their own scope. |
| Manifest, transfer, media, streaming | Wave 5: restricted manifests, list/detail, media and cached streaming names; permission and broker adapters substituted | Active source validation, transfer tokens, order-attempt response, in-flight controls and policy transitions remain open. |
| Detail loading, play history and netplay | Wave 6: restricted detail/history and parseable netplay IDs; physical detail retained | Netplay IDs are client supplied; missing, stale and forged identities and existing rooms require trusted binding and transition protocol before activation. |
| Activity cache and socket | Wave 7: cached restricted record omitted, socket paths checked with substituted lookup and transport | Recipient authorization, Redis cross-worker delivery and concurrent policy publication remain open. Existing unrestricted broadcast reaches all simulated clients. |
| Scan/source physical readers | Wave 2 physical scalar/detail only; Phase 94 selected paths per its verification | Filesystem identity matching, scan, retry and finalization are not collectively proven; package 2 owns them. |

Wave 8 probe command, with an invented secret and temporary files only:
`ROMM_BASE_PATH="$TMPDIR/probe-base" ROMM_AUTH_SECRET_KEY=<synthetic> PYTHONPATH=backend PYTHONPYCACHEPREFIX="$TMPDIR/pycache" .venv/bin/python "$TMPDIR/wave8_probe.py"`.
The probe copies the Wave 2 synthetic SQLite schema, adds two invented tracks,
uses actual handlers and the wrapped screenshot endpoint, and substitutes the
screenshot persistence, path resolution and permissions. Metadata and hash
checks completed for both policies; screenshot checks completed for both. The
initial music output reproduced a failure of the intended restriction; the
adapted Quick probe established the corrected cases. Neither probe tests migrated
schemas or real services. Two existing SQLAlchemy relationship
warnings appeared. The probe is temporary, not a permanent test.

## Cache and transaction contract

`filter_values:ver` defaults to zero. The derived keys are
`filter_values:{schema}:{cache_key}:v{version}`,
`char_index:{cache_key}:v{version}`, `rom_id_index:{cache_key}:v{version}`,
and registry `filter_values:keys:v{version}`. Restricted reads bypass these
three cache families. Versioned stores use WATCH and reject stale versions;
invalidation increments the version and removes registered old keys. Wave 2
observed the old-store check, a deterministic FakeRedis WATCH conflict and
invalidation; it also reproduced a stale fill when invalidation occurred before
database commit. A later invalidation removed the stale result. Actual writer
commit ordering, process failure and concurrency on real Redis and supported
databases remain unproved. Activity keys `activity:user:{user_id}:{device_id}`
and `activity:rom:{rom_id}` use 90/120 second TTLs and are checked at read;
streaming keys `romm:streaming:session:{container-key}` use six-hour TTL and
netplay uses `netplay:rooms`. No atomic policy-transition guarantee follows.

Phase 94's ordered ROM and relation-owner locks apply only to cooperating
writers and supported admitted transactions, not direct SQL, stale ORM state,
unfenced inserts or filesystem effects. Read its contract before use. No
future caller may activate either guard until all relevant readers, writers,
inserts, isolation semantics and supported dialects are independently proven,
and that caller explicitly invokes the guards. Neither guard is ready.

## Follow-up order and boundaries

1. Current package 1: retain the recorded bounded reader evidence and review
   any subsequently identified alternate readers before activation.
2. ROM, scan, source and insert fences, including missing rows and physical
   identity reads.
3. Collections and user relationships, including all owners and bulk changes.
4. Files, components and media, including transaction and filesystem boundaries.
5. Assets and operational history, including background sync and event races.
6. Cross-database integration and handoff, including real Redis, cache publication,
   supported dialects, isolation and failure recovery.

Only after these packages: a separately planned correction API for preview,
revision-bound confirmation, resumption and undo; then v2 UI, Storybook and
isolated UAT. Neither is implemented here. No actual catalog or NAS data, live
service, full scan, browser, full suite, release or merge was used or authorized.
