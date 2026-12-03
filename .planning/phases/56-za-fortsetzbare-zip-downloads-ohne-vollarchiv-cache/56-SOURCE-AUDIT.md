# Phase 56 source coverage audit

| Source | Item | Coverage |
|---|---|---|
| GOAL | Resumable standard ZIP/ZIP64 attachment without a full archive cache | 56-01 feasibility gate, 56-02 deterministic interval layout, 56-03 persisted contract, 56-04 existing attachment endpoint |
| CONTEXT | D-01 standard ZIP attachment and extraction | 56-04, 56-05, 56-06 |
| CONTEXT | D-02 one unchanged enhanced direct-folder path | 56-04, 56-05, 56-06 |
| CONTEXT | D-03 inclusive known-size 4 GB eligibility | 56-01 audits and records the existing predicate/call sites; 56-04 preserves it; 56-05 records non-bypass evidence; 56-06 prepares the pending central end-of-phase UAT handoff |
| CONTEXT | D-04 deterministic ZIP/ZIP64 bytes and strong ETag | 56-01, 56-02, 56-03, 56-04, 56-05 |
| CONTEXT | D-05 immutable selected-manifest source only | 56-01, 56-02 descriptor pre/post identity evidence and controlled abort, 56-03 capture/preflight identity evidence, 56-04 stream admission/termination, 56-05 measurement |
| CONTEXT | D-06 200/206/412/416 and If-Range | 56-04, 56-05, 56-06 |
| CONTEXT | D-07 manifest lifetime/restart bounds | 56-01, 56-03, 56-04, 56-05 |
| CONTEXT | D-08 no ZIP retention/prefix replay, bounded cleanup | 56-01, 56-02, 56-04, 56-05 explicitly distinguishes forbidden server cache from allowed temporary client extraction input |
| CONTEXT | D-09 no proxy whole-archive buffering | 56-05 |
| CONTEXT | D-10 synthetic PS3 fixture plus extraction/hash proof | 56-05, 56-06 |
| CONTEXT | D-11 >4 GB range/resource/source-change/expiry/concurrency evidence | 56-05, 56-06 |
| CONTEXT | D-12 no automated tests before live UAT; browser claims require execution | 56-01 through 56-06, particularly 56-05 and 56-06 |
| RESEARCH | Persisted CRC32/layout evidence is required for a restart-safe representation | 56-01 controlled decision, 56-03 capture/persistence |
| RESEARCH | Do not retrofit ranges to the Phase 55 forward-only queue ZIP | 56-02 and 56-04 preserve separate responsibilities |
| RESEARCH | Existing manifest authorization and mapping capabilities remain the only resolver | 56-02, 56-03, 56-04 |
| RESEARCH | Keep proxy unbuffered and document timeout caveat | 56-05 |
| RESEARCH RESOLVED DISPOSITION 1 | CRC32 capture is a Plan 56-01 feasibility gate | `56-FEASIBILITY.md` records the conditional GO: the current manifest lacks authoritative CRC32, so only a verified mapping-bound creation pass plus transactional persistence may proceed after `persisted-capture`; otherwise STOP with the Phase 55 stream retained. |
| RESEARCH RESOLVED DISPOSITION 2 | Persisted index form is a Plan 56-01 feasibility gate | `56-FEASIBILITY.md` locks archive revision, archive ETag digest inputs, explicit member ordinal, normalized UTF-8 name bytes, CRC32, sizes, local/data/central offsets and lengths, fixed ZIP64 policy, deterministic tail and empty comment before 56-03 schema work. |
| RESEARCH RESOLVED DISPOSITION 3 | Observe browser attachment resume | 56-06 prepares pending external central end-of-phase Human UAT only; no pre-UAT claim or browser execution |
| RESEARCH VALIDATION ARCHITECTURE | Static, isolated protocol/resource, migration and pending browser-UAT evidence boundaries | 56-VALIDATION.md, executed by 56-05; 56-06 prepares the central UAT handoff |

## Exclusions

The deferred desktop client, browser-independent automatic folder output,
production game-data changes, main merge, release and beta publication do not
appear in these plans. No new package, downloader, automated test or test suite
is planned before browser UAT.

## Controlled feasibility condition

If no existing CRC32 evidence is available and the user rejects one verified,
bounded source pass at manifest capture followed by persistence, the phase stops
at Plan 56-01 and retains the Phase 55 non-resumable stream. Plans 56-02 through
56-06 must not claim the resume goal in that branch.

## Plan 56-01 audit result

The audit found no existing persisted CRC32 in `DownloadManifestMember` or its
source member contract. Scanner-side CRC32 calculation is not an authoritative,
durable archive input. The documented `persisted-capture` route is therefore the
only scoped path that can meet D-04 and D-08: capture CRC32 during the existing
verified manifest-creation pass, persist it with the complete revision/index,
and later serve only intersecting source intervals through mapping-bound leases.

The audit also confirms that `SHARED_DOWNLOAD_MINIMUM_SIZE_BYTES` remains
`4_000_000_000` with its inclusive `>=` call sites unchanged. No deferred item
is scheduled by this plan: browser attachment resume remains explicitly pending
live UAT, while desktop-client delivery, browser-independent folder output,
production game-data work, main merge, release, and beta publication remain
outside the phase.
