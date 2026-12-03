# Phase 57: PS3 Title-ID identification, scanner reconciliation and shared download eligibility - Research

**Researched:** 2026-12-03
**Domain:** Local PS3 identity evidence, metadata resolution, scanner reconciliation, and manifest-backed download eligibility
**Confidence:** MEDIUM

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

- Normalize and validate only recognised PS3 Title-ID forms from trusted local evidence. For folder games, `PARAM.SFO` is preferred over directory and filename hints.
- Preserve all independently observed evidence and surface disagreements as a controlled conflict. Do not invent a serial or silently override one source.
- An exact serial result is authoritative for that attempt and must not be replaced by a subsequent fuzzy title result. Missing, invalid, ambiguous, or failed exact resolution follows the established fallback/manual path.
- Keep release identity, provider record IDs, title text, and regional edition distinct. Do not auto-merge regional, disc/digital, source-distinct, or intentionally separate copies.
- Build the local PS3 GameDB-style Title-ID index through the established Sony index architecture only after licensing, data provenance, update strategy, and coverage have been established.
- Reuse ScreenScraper's existing `serial_number` request path, quotas, cache, candidate selection, media import, suppression, and manual-confirmation protections. Do not introduce another provider or media pipeline.
- One folder contributes one deduplicated serial lookup, with bounded negative caching and existing rate-limit/offline failure behavior. No external metadata service may be repeatedly probed during scans.
- Public source and license claims must be documented with sanitized evidence. The requested pre-analysis paths are absent from this checkout, so they are unavailable evidence rather than a basis for an assumed provider response.
- Treat scanner source reconciliation separately from metadata matching.
- Reuse the existing logical-path, missing-state, complete-hash, reconnect, and mapping-recovery mechanisms. A rename may update an existing record only when existing identity evidence proves the connection.
- A PS3 folder without sufficient historical hash evidence remains an explicit unresolved conflict, not an automatic merge. Existing duplicates are reported separately from duplicate prevention and no production catalog cleanup occurs.
- Define one server-owned predicate used by scan inventory, API capability, manifest authorization, and UI: known complete source inventory and (`size >= 4_000_000_000` or downloadable member count `> 20`). Exactly 20 below the size boundary does not qualify; 21 does.
- Count all downloadable nested members of the complete game inventory, never selected items, directories, or one largest file. Unknown, stale, or partial inventory never fabricates a count or grants eligibility.
- Preserve PC, single-file, permissions, ZIP64/block/range delivery, enhanced folder-download, partial-selection path preservation, and ordinary direct download behavior.
- Improve the existing standard ZIP UI only: show total bytes/member count and truthful preparation and browser handoff states, with no false 0-byte per-file progress or unobserved browser-completion claim.
- Before human UAT, run no tests and no browser harness. Use only relevant typecheck, lint, and build gates. Record provider/live-response evidence honestly and never call third-party metadata services in loops; at most one necessary live lookup is permitted for this job.
- Update the responsible architecture and provider documentation. Defer new automated tests and Storybook stories until explicit post-UAT instruction.

### the agent's Discretion

No additional discretion was recorded. [VERIFIED: `57-CONTEXT.md`]

### Deferred Ideas (OUT OF SCOPE)

- GameTDB provider integration, including cover/metadata retrieval, is deferred.
- RPCS3 compatibility enrichment is deferred.
- Dreamcast multi-disc/file-view observations are a separate recorded scope.
- Post-UAT focused tests and affected Storybook stories are deferred until the job is explicitly returned after human acceptance.
</user_constraints>

## Project Constraints (from AGENTS.md)

- Work in the canonical Linux checkout, preserve unrelated changes, and do not access the NAS, deploy, restart Team4s, or alter Team4s. [VERIFIED: `AGENTS.md`]
- New implementation stays in the active v2 frontend and uses the backend as the API-contract authority. [VERIFIED: `CLAUDE.md`]
- Keep runtime modules focused, target 500 logical lines for new production files, and do not grow a legacy monolith. [VERIFIED: `CLAUDE.md`]
- Update responsible architecture and workflow documentation with the implementation. [VERIFIED: `CLAUDE.md`]
- Do not execute tests or a browser harness before human UAT for this phase; use only relevant typecheck, lint, and build gates. [VERIFIED: `57-CONTEXT.md`]
- Do not commit secrets or provider credentials, and do not perform repeated external metadata calls during scans. [VERIFIED: `CLAUDE.md`; VERIFIED: `57-CONTEXT.md`]

## Summary

The repository already has the correct ownership boundaries for this phase: `sony_serials.py` normalizes known PS3-looking serials only for provider title cleanup; `SSHandler` has established quota, rate-limit, candidate, media, and sensitive-URL behavior; and `ScreenScraperService.get_game_info()` already maps a `serial_number` to ScreenScraper's `serialnum` request parameter. The missing capability is a local-evidence object and an exact-serial path that runs before fuzzy title search, not a new provider. [VERIFIED: `backend/handler/metadata/sony_serials.py`; VERIFIED: `backend/handler/metadata/ss_handler.py`; VERIFIED: `backend/adapters/services/screenscraper.py`]

GameDB-PS3 publishes a structured `PS3.titles.json` serial-to-title mapping and identifies MiSTer Addons and Redump as its sources, but the repository itself is GPL-3.0 and the parent project requests source attribution. Treat ingestion as a licensing/provenance gate, not as permission inferred from technical availability. No GameDB payload, provider response, credential, or live metadata request was downloaded or executed in this research. [CITED: https://github.com/niemasd/GameDB-PS3; CITED: https://raw.githubusercontent.com/niemasd/GameDB-PS3/master/LICENSE; CITED: https://github.com/niemasd/GameDB]

The download path already centralizes verified inventory in `folder_download.py`, response capability projection, manifest authorization, and the v2 `PcComponents` flow. Change one eligibility predicate so it requires complete persisted inventory and accepts either the inclusive 4,000,000,000-byte boundary or more than 20 downloadable manifest members. Keep the standard ZIP UX honest: preparation means the POST is still validating/publishing inventory; handoff means the browser was given the attachment, not that it completed it. [VERIFIED: `backend/handler/filesystem/folder_download.py`; VERIFIED: `backend/endpoints/responses/folder_download.py`; VERIFIED: `backend/endpoints/download_manifests.py`; VERIFIED: `frontend/src/v2/components/GameDetails/PcComponents.vue`]

**Primary recommendation:** Add a small, local-evidence-first PS3 identity seam and a gated read-only GameDB index adapter, then route successful exact serials through the existing ScreenScraper machinery while retaining its fuzzy/manual fallback; centralize the new member-count rule in the existing server-owned eligibility predicate. [VERIFIED: repository integration seams; CITED: https://github.com/niemasd/GameDB-PS3]

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|---|---|---|---|
| Read and validate `PARAM.SFO` Title-ID evidence | API / Backend | Database / Storage | Source access and safe parsing are backend responsibilities; the browser must never inspect storage paths. [VERIFIED: repository storage/scan ownership] |
| Preserve serial evidence and conflicts for a scan attempt | API / Backend | Database / Storage | Scanner code owns discovered facts and decides whether an existing record can be reconnected. [VERIFIED: `backend/handler/scan_handler.py`; VERIFIED: `backend/handler/scan_mapping_identity_recovery.py`] |
| Local serial-to-title index | API / Backend | Database / Storage | Existing Sony indices are Redis-backed backend lookups, not browser data. [VERIFIED: `backend/handler/metadata/base_handler.py`] |
| Exact provider resolution, quotas, cache, media | API / Backend | External provider | ScreenScraper is already wrapped and rate-governed in the backend service/handler pair. [VERIFIED: `backend/adapters/services/screenscraper.py`; VERIFIED: `backend/handler/metadata/ss_handler.py`] |
| Source rename reconciliation | Database / Storage | API / Backend | Mapping revision, logical paths, missing state and exact identity checks belong to the scanner persistence boundary. [VERIFIED: `backend/handler/scan_mapping_identity_recovery.py`] |
| Shared-download authorization | API / Backend | Database / Storage | The manifest endpoint, not the UI, must validate complete persisted inventory. [VERIFIED: `backend/endpoints/download_manifests.py`; VERIFIED: `backend/endpoints/responses/folder_download.py`] |
| Preparation and browser-handoff messaging | Browser / Client | API / Backend | The UI can report only states it observes from its own request and queue lifecycle. [VERIFIED: `frontend/src/v2/components/GameDetails/PcComponents.vue`; VERIFIED: `frontend/src/v2/components/GameDetails/DownloadManager.vue`] |

## Standard Stack

### Core

| Library / subsystem | Version | Purpose | Why standard |
|---|---|---|---|
| Python standard library (`struct`, bounded binary reads, `re`) | Existing Python 3.13+ runtime | Parse only the local `PARAM.SFO` fields needed for trusted Title-ID evidence and normalize recognized forms. | No new dependency is justified for a bounded, read-only extractor; exact SFO wire-format details need fixture confirmation before implementation. [VERIFIED: `CLAUDE.md`; ASSUMED] |
| Existing `MetadataHandler` Sony index convention | Repository internal | Read a serial-keyed, Redis-backed local title index. | PS1, PS2 and PSP already use named index keys and `_sony_serial_format`. [VERIFIED: `backend/handler/metadata/base_handler.py`] |
| Existing `SSHandler` and `ScreenScraperService` | Repository internal | Exact serial request, account limit handling, candidate/media processing, and fallback. | This preserves the existing provider boundary and avoids a second metadata/media pipeline. [VERIFIED: `backend/handler/metadata/ss_handler.py`; VERIFIED: `backend/adapters/services/screenscraper.py`] |
| Existing folder manifest components | Repository internal | Complete inventory, member count, size evidence, and authorization. | The component already records immutable file-only members and is consumed by response and manifest code. [VERIFIED: `backend/handler/filesystem/folder_download.py`; VERIFIED: `backend/endpoints/responses/folder_download.py`] |

### Supporting

| Library / subsystem | Purpose | When to use |
|---|---|---|
| `MappingReadContext` and mapping-identity recovery | Prove a mapping transition before mutating an existing missing record. | Rename/rescan recovery only, never as metadata matching. [VERIFIED: `backend/handler/scan_mapping_identity_recovery.py`] |
| Existing v2 download queue and `PcComponents` | Start the standard ZIP and expose observable preparation/handoff states. | Whole-folder download UI only. [VERIFIED: `frontend/src/v2/components/GameDetails/PcComponents.vue`; VERIFIED: `frontend/src/v2/composables/useBrowserDownloadQueue`] |

**Installation:** No external package installation is recommended. [VERIFIED: research conclusion]

## Provider and Data Decision Matrix

| Source / option | Supported use in this phase | Evidence | License / data condition | Decision |
|---|---|---|---|---|
| Local `PARAM.SFO` | Preferred folder Title-ID evidence. | Folder fixtures already model `PS3_GAME/PARAM.SFO`. [VERIFIED: `backend/tools/ps3_folder_download_fixture.py`] | User-owned local source, read-only. [VERIFIED: `57-CONTEXT.md`] | Use first, after bounded parser/fixture validation. |
| GameDB-PS3 `PS3.titles.json` | Local serial-to-title index only. | The official repository lists it as a serial-to-title JSON mapping. [CITED: https://github.com/niemasd/GameDB-PS3] | Repository license is GPL-3.0; parent project asks for attribution to GameDB and upstream sources. Legal effect on ZA distribution/caching is not established here. [CITED: https://raw.githubusercontent.com/niemasd/GameDB-PS3/master/LICENSE; CITED: https://github.com/niemasd/GameDB] | Conditional: do not ingest until a documented licensing, provenance, update, coverage, and attribution decision is approved. |
| ScreenScraper | Exact `serialnum` resolution using existing adapter, then existing media/cache/manual protections. | Adapter supports `serial_number` and maps it to `serialnum`; Phase context locks reuse. [VERIFIED: `backend/adapters/services/screenscraper.py`; VERIFIED: `57-CONTEXT.md`] | Existing credentials and account limits remain server-only. API terms were not independently retrievable during this research. [VERIFIED: `backend/handler/metadata/ss_handler.py`; ASSUMED] | Use only through existing service and scan-state controls. |
| GameTDB | No provider integration, cover import, or metadata retrieval. | Project offers a PS3 database, but its FAQ requires a backlink for software use and permission for website database use. [CITED: https://www.gametdb.com/PS3/HomePage; CITED: https://www.gametdb.com/Main/FAQ] | Deferred by locked scope. [VERIFIED: `57-CONTEXT.md`] | Exclude. |
| RPCS3 compatibility | No compatibility enrichment. | Compatibility is tracked per Game ID and game media, not only per title. [CITED: https://github.com/RPCS3/rpcs3/wiki/Game-Compatibility] | RPCS3 code is largely GPL-2.0-only, but no compatibility-data API terms were established here. [CITED: https://github.com/RPCS3/rpcs3] | Exclude. |

## Package Legitimacy Audit

No packages are proposed or installed, so the package legitimacy gate does not apply. [VERIFIED: research conclusion]

## Architecture Patterns

### System Architecture Diagram

```text
PS3 folder discovery
  -> bounded local PARAM.SFO read
  -> normalize only recognized PS3 Title-ID
  -> collect independent evidence: SFO, directory, filename
  -> conflict? -> retain facts + explicit unresolved/manual path
  -> one deduplicated serial lookup
       -> approved local GameDB-style index, if available
       -> existing ScreenScraper serialnum request
       -> exact result authoritative for this attempt
       -> missing/invalid/ambiguous/failure -> existing fuzzy/manual path
  -> existing metadata/media/cache persistence

Separate scanner route:
mapping path change + missing row
  -> existing exact mapping/reconnect proof
  -> proven identity -> update mapping location
  -> insufficient history -> unresolved conflict, no merge

Download route:
complete persisted folder inventory
  -> one server predicate: size >= 4 GB OR files > 20
  -> detail capability + manifest authorization
  -> v2 standard ZIP: preparing -> browser handoff (not completion)
```

### Recommended Project Structure

```text
backend/
├── handler/metadata/ps3_title_id.py          # bounded extraction, normalization, evidence/conflict value objects
├── handler/metadata/base_handler.py          # PS3 Redis-index key and exact local title lookup seam
├── handler/metadata/ss_handler.py            # exact serial branch before title fuzzy matching
├── tasks/scheduled/update_ps3_titledb.py     # only after license/provenance approval
├── handler/scan_mapping_identity_recovery.py # narrowly evidenced recovery extension, if evidence permits
└── endpoints/responses/folder_download.py    # one completed-inventory eligibility predicate
frontend/src/v2/components/GameDetails/
└── PcComponents.vue                           # truthful preparation/handoff copy and aggregate display
```

### Pattern 1: Evidence-first identity, not inferred identity

**What:** Represent every observed serial with its source and validity, select `PARAM.SFO` only when it supplies a recognized PS3 form, and retain conflicting values instead of overwriting them. [VERIFIED: `57-CONTEXT.md`; VERIFIED: `backend/handler/metadata/sony_serials.py`]

**When to use:** Folder discovery before provider matching. A directory/filename serial is a lower-priority observation, not a replacement for a valid SFO value. [VERIFIED: `57-CONTEXT.md`]

**Example:**

```python
# Source: repository identity policy in 57-CONTEXT.md
evidence = collect_ps3_title_id_evidence(folder)
if evidence.has_conflict:
    return unresolved_identity(evidence)
serial = evidence.preferred_valid_serial  # valid PARAM.SFO first
if serial:
    return resolve_exact_serial_once(serial)
return resolve_existing_fallback_or_manual()
```

### Pattern 2: Exact-first ScreenScraper branch

**What:** Pass the validated serial through `ScreenScraperService.get_game_info(serial_number=..., system_id=59)` and reuse existing response validation, media extraction, account limits, and error paths; only unsuccessful exact resolution reaches existing fuzzy search/manual selection. [VERIFIED: `backend/adapters/services/screenscraper.py`; VERIFIED: `backend/handler/metadata/ss_handler.py`; VERIFIED: `57-CONTEXT.md`]

**When to use:** Once per unique folder serial in a scan attempt. The current service builds `serialnum`, and no new HTTP client or provider is needed. [VERIFIED: `backend/adapters/services/screenscraper.py`; VERIFIED: `57-CONTEXT.md`]

### Pattern 3: Complete-inventory predicate shared by every gate

**What:** Implement the size-or-count decision in one backend helper that first verifies one ready folder component, nonmissing file-only members, valid hashes, and an exact aggregate size. [VERIFIED: `backend/endpoints/responses/folder_download.py`; VERIFIED: `backend/handler/filesystem/folder_download.py`; VERIFIED: `57-CONTEXT.md`]

**When to use:** Scan inventory publication, detail capability serialization, `POST /download-manifests`, and UI projection. A preparable legacy source cannot receive a count-based grant because it has no complete persisted member inventory. [VERIFIED: `backend/endpoints/download_manifests.py`; VERIFIED: `57-CONTEXT.md`]

### Anti-Patterns to Avoid

- **Title-ID-only merge:** A serial can identify a release but does not prove that two catalog records are the same source copy. Preserve regional/media/source distinctions and use existing reconciliation proof. [VERIFIED: `57-CONTEXT.md`; CITED: https://github.com/RPCS3/rpcs3/wiki/Game-Compatibility]
- **Fuzzy fallback after an exact hit:** It can overwrite a trusted exact result with a title-similarity candidate. Stop title matching after a valid exact result. [VERIFIED: `57-CONTEXT.md`; VERIFIED: `backend/handler/metadata/ss_handler.py`]
- **Directory traversal during response serialization:** The capability must come from persisted complete inventory, not from a new path walk on a GET. [VERIFIED: `backend/endpoints/responses/folder_download.py`; VERIFIED: `57-CONTEXT.md`]
- **Provider polling per evidence source:** Deduplicate per folder serial and keep negative/offline/rate-limit behavior bounded. [VERIFIED: `57-CONTEXT.md`; VERIFIED: `backend/handler/metadata/ss_handler.py`]
- **Claiming browser completion:** Browser handoff is observable; full browser completion is not. [VERIFIED: `57-CONTEXT.md`; VERIFIED: `frontend/src/v2/components/GameDetails/PcComponents.vue`]

## Don't Hand-Roll

| Problem | Do not build | Use instead | Why |
|---|---|---|---|
| Provider HTTP, credentials, quotas, media import | A second PS3 metadata client | `ScreenScraperService` plus `SSHandler` | Existing code protects sensitive parameters and owns scan quota/rate-limit state. [VERIFIED: `backend/adapters/services/screenscraper.py`; VERIFIED: `backend/handler/metadata/ss_handler.py`] |
| Catalog reconciliation | A serial/title based duplicate merger | Existing mapping/path/hash recovery seam | Metadata match and source identity are explicitly separate. [VERIFIED: `57-CONTEXT.md`; VERIFIED: `backend/handler/scan_mapping_identity_recovery.py`] |
| Folder-member selection and ZIP transfer | A PS3-specific downloader | Existing manifest inventory and standard/enhanced flows | Existing code enforces paths, hashes, visibility, ZIP64/range behavior, and browser fallback. [VERIFIED: `57-CONTEXT.md`; VERIFIED: `backend/handler/filesystem/folder_download.py`; VERIFIED: `frontend/src/v2/components/GameDetails/PcComponents.vue`] |
| External metadata/media from GameTDB or RPCS3 | New provider adapters | No integration in this phase | Both are locked out of scope. [VERIFIED: `57-CONTEXT.md`] |

**Key insight:** The new identifier improves a single matching attempt. It is neither a catalog primary key nor permission to merge releases or sources. [VERIFIED: `57-CONTEXT.md`]

## Runtime State Inventory

| Category | Items Found | Action Required |
|---|---|---|
| Stored data | Existing Redis Sony serial indices use `romm:ps1_serial_index`, `romm:ps2_serial_index`, and `romm:psp_serial_index`; no PS3 key exists. [VERIFIED: `backend/handler/metadata/base_handler.py`] | Add a PS3 index only after legal/provenance approval. This is new cached data, not a migration of existing catalog rows. |
| Live service config | ScreenScraper account credentials and limits are configured outside the research scope; no values were read. [VERIFIED: `backend/handler/metadata/ss_handler.py`] | No config change is planned. Reuse existing configuration without logging credentials. |
| OS-registered state | None found in the phase-scoped code and planning paths. [VERIFIED: `rg` audit of `backend`, `frontend`, `.planning/phases/57-*`] | None. |
| Secrets / env vars | ScreenScraper reads existing user/password configuration, and sensitive query keys are stripped before persistence/logging paths. [VERIFIED: `backend/handler/metadata/ss_handler.py`; VERIFIED: `backend/handler/metadata/base_handler.py`] | Do not add or rename secrets; preserve sanitization. |
| Build artifacts / installed packages | No PS3 Title-ID package, generated artifact, or planned external package was found. [VERIFIED: `rg` audit of dependency manifests and PS3 code paths] | None. |

## Common Pitfalls

### Pitfall 1: Treating an identifier as a merge key

**What goes wrong:** A rename/rescan or duplicate-cleanup path collapses two regional, disc/digital, or intentionally separate copies solely because their title text or serial looks related. [VERIFIED: `57-CONTEXT.md`]

**How to avoid:** Keep metadata lookup and source reconciliation separate. Permit an existing-row update only through the current logical-path, mapping, missing-state, and historical identity proof. [VERIFIED: `backend/handler/scan_mapping_identity_recovery.py`; VERIFIED: `57-CONTEXT.md`]

### Pitfall 2: A local index silently establishes legal permission

**What goes wrong:** A scheduled fetch and Redis cache are added because the file is public, without deciding whether GPL-3.0 obligations, source provenance, or attribution apply to ZA's distribution model. [CITED: https://raw.githubusercontent.com/niemasd/GameDB-PS3/master/LICENSE; CITED: https://github.com/niemasd/GameDB]

**How to avoid:** Keep the importer behind an explicit ownership/legal decision and document source, revision, update strategy, coverage, sanitation, and attribution before activation. [VERIFIED: `57-CONTEXT.md`; ASSUMED]

### Pitfall 3: Count from the wrong collection

**What goes wrong:** The UI counts selected files, directories, the largest file, or stale `rom.files`, granting shared download for an inventory that has not been verified. [VERIFIED: `57-CONTEXT.md`]

**How to avoid:** Count only nonmissing persisted manifest members after the existing complete-inventory checks. Require `count > 20`, not `>= 20`, and preserve `size >= 4_000_000_000`. [VERIFIED: `backend/endpoints/responses/folder_download.py`; VERIFIED: `57-CONTEXT.md`]

### Pitfall 4: Misreporting ZIP progress

**What goes wrong:** Standard attachment UI displays invented per-file or completion progress after starting a browser-managed download. [VERIFIED: `57-CONTEXT.md`]

**How to avoid:** Display aggregate byte/member facts from the server capability, show preparation only during the preparation POST, and label the standard action as browser handoff after `queue.start()` succeeds. [VERIFIED: `frontend/src/v2/components/GameDetails/PcComponents.vue`; VERIFIED: `backend/endpoints/responses/folder_download.py`]

## Code Examples

### Central eligibility, preserving complete-inventory checks

```python
# Source: backend/endpoints/responses/folder_download.py and 57-CONTEXT.md
def has_shared_download_threshold(total_size_bytes: int, member_count: int) -> bool:
    return (
        total_size_bytes >= SHARED_DOWNLOAD_MINIMUM_SIZE_BYTES
        or member_count > 20
    )

# Call this only after the existing ready inventory checks prove file-only,
# nonmissing, hashed members. It must be used by response and manifest gates.
```

### Exact serial before fuzzy title fallback

```python
# Source: backend/adapters/services/screenscraper.py and 57-CONTEXT.md
exact = await self.ss_service.get_game_info(
    system_id=platform_ss_id,
    serial_number=validated_serial,
)
if exact and not _is_notgame(exact):
    return build_ss_game(rom, exact, metadata_locale=metadata_locale)
return await self._existing_fuzzy_or_manual_path(...)
```

## State of the Art

| Old approach | Current approach for this phase | Impact |
|---|---|---|
| PS3 serial in filename is removed only from a provider title term. [VERIFIED: `backend/handler/metadata/sony_serials.py`] | Preserve local evidence, prefer valid `PARAM.SFO`, then invoke exact serial resolution before fuzzy search. [VERIFIED: `57-CONTEXT.md`] | Prevents a folder's trusted local serial from being discarded before matching. |
| Shared download requires only verified total size at the inclusive 4 GB boundary. [VERIFIED: `backend/endpoints/responses/folder_download.py`] | Complete inventory grants eligibility at `size >= 4 GB` or `member_count > 20`. [VERIFIED: `57-CONTEXT.md`] | Small but multi-file folders gain the same bounded manifest path without frontend-only authorization. |

## Implementation-Ready Plan Components

The planner should use no more than these seven cohesive components:

1. **Provenance and documentation gate:** Record the missing requested analysis file, evaluate GameDB-PS3 GPL-3.0/provenance/coverage/update/attribution with an owner decision, and update provider/architecture documentation. Do not activate an importer without that decision. [VERIFIED: missing `tasks/za-20261202-ps3-title-id-analysis.md`; CITED: https://raw.githubusercontent.com/niemasd/GameDB-PS3/master/LICENSE]
2. **PS3 local-evidence extractor:** Add a focused bounded `PARAM.SFO` Title-ID reader plus recognized-form normalization and an immutable evidence/conflict value object. Keep file access mapping-authorized and preserve directory/filename observations. [VERIFIED: `57-CONTEXT.md`; ASSUMED]
3. **Approved local-index lifecycle:** If and only if Component 1 approves it, add a version-pinned, sanitized read-only GameDB index updater and a PS3 Redis lookup key following the current Sony-index convention. Otherwise ship no importer and retain local-evidence/provider fallback. [VERIFIED: `backend/handler/metadata/base_handler.py`; CITED: https://github.com/niemasd/GameDB-PS3]
4. **Exact metadata branch:** Add one deduplicated exact-serial path in `SSHandler`, preserving existing ScreenScraper quota, negative-cache, candidate, media, sensitive-URL, failure, fuzzy, and manual behavior. [VERIFIED: `backend/handler/metadata/ss_handler.py`; VERIFIED: `backend/adapters/services/screenscraper.py`; VERIFIED: `57-CONTEXT.md`]
5. **Conservative rename/rescan audit:** Trace the current missing/mapping/hash recovery call graph and make only the narrow reconnection improvement supported by existing complete evidence. Report unresolved/duplicate conflicts separately; do not do catalog cleanup. [VERIFIED: `backend/handler/scan_mapping_identity_recovery.py`; VERIFIED: `57-CONTEXT.md`]
6. **Single download-eligibility predicate:** Refactor response, scan, and manifest gates onto one complete-inventory helper with the exact `>= 4_000_000_000 OR > 20` semantics, preserving all existing direct-download and ZIP/range safeguards. [VERIFIED: `backend/endpoints/responses/folder_download.py`; VERIFIED: `backend/endpoints/download_manifests.py`; VERIFIED: `57-CONTEXT.md`]
7. **Truthful standard-ZIP UX and handoff:** Surface server aggregate bytes/member count and explicit preparing/handed-to-browser states in v2, without false member progress or completion claims; update architecture documentation and run only allowed typecheck/lint/build gates. [VERIFIED: `frontend/src/v2/components/GameDetails/PcComponents.vue`; VERIFIED: `57-CONTEXT.md`; VERIFIED: `CLAUDE.md`]

## Assumptions Log

| # | Claim | Section | Risk if wrong |
|---|---|---|---|
| A1 | A bounded stdlib SFO parser is sufficient and safer than adding a dependency. | Standard Stack, Component 2 | Parser may mishandle a valid SFO variant; fixture-level verification is required before implementation. |
| A2 | GameDB-PS3 GPL-3.0 may impose distribution/caching obligations relevant to ZA. | Decision Matrix, Pitfall 2 | Legal/compliance error; requires owner/legal confirmation before importer activation. |
| A3 | Existing ScreenScraper account/API terms remain suitable for the added exact-serial request. | Decision Matrix | Account-policy or quota conflict; verify against accessible official terms before activating a new scan behavior. |

## Open Questions

1. **What exact GameDB-PS3 ingestion/distribution model is approved?**
   - What we know: GameDB-PS3 offers the required serial-title JSON and declares GPL-3.0; the parent project requests attribution. [CITED: https://github.com/niemasd/GameDB-PS3; CITED: https://raw.githubusercontent.com/niemasd/GameDB-PS3/master/LICENSE; CITED: https://github.com/niemasd/GameDB]
   - What's unclear: Whether fetching/caching the dataset in a self-hosted ZA deployment satisfies the project's legal and provenance policy.
   - Recommendation: Make approval a blocking checkpoint before Component 3, and document the approved immutable revision/update/attribution policy.
2. **Which SFO parser contract is valid for every supported PS3 folder layout?**
   - What we know: Phase fixtures include `PS3_GAME/PARAM.SFO`, but no PS3 SFO parser exists in the repository. [VERIFIED: `backend/tools/ps3_folder_download_fixture.py`; VERIFIED: `rg` audit]
   - What's unclear: The complete supported binary-field and malformed-input corpus.
   - Recommendation: Define a bounded parser contract and validate it against synthetic fixtures before use; malformed/missing content is absence of evidence, never an inferred serial.
3. **Where does durable negative-cache state belong?**
   - What we know: scan-level ScreenScraper rate-limit state already exists, and the phase requires bounded negative caching. [VERIFIED: `backend/handler/metadata/ss_handler.py`; VERIFIED: `57-CONTEXT.md`]
   - What's unclear: Whether the established provider-result persistence is sufficient for serial-specific negative outcomes.
   - Recommendation: Reuse the existing provider-result/cache policy if it has a serial-safe key; otherwise add the smallest bounded server-side entry, not a new client cache.

## Environment Availability

| Dependency | Required by | Available | Version | Fallback |
|---|---|---|---|---|
| Python runtime | Backend implementation | ✓ | 3.13+ project requirement | None. [VERIFIED: `CLAUDE.md`] |
| Node/npm | v2 typecheck/build | ✓ | Not probed because no build is authorized during research | Run the repository commands in the implementation phase. [VERIFIED: `CLAUDE.md`; ASSUMED] |
| ScreenScraper account/configuration | Existing exact metadata request | Not inspected | Secret-dependent | Existing no-provider/fuzzy/manual failure paths. [VERIFIED: `backend/handler/metadata/ss_handler.py`] |
| GameDB-PS3 dataset approval | Optional local index | ✗, not approved | N/A | Do not ingest; retain existing fallback/manual path. [VERIFIED: `57-CONTEXT.md`] |

## Validation Architecture

### Test Framework

| Property | Value |
|---|---|
| Backend framework | pytest, existing repository infrastructure. [VERIFIED: `CLAUDE.md`; VERIFIED: `backend/tests/`] |
| Frontend framework | Vitest, existing repository infrastructure. [VERIFIED: `CLAUDE.md`; VERIFIED: `frontend/src/v2/**/*.test.ts`] |
| Allowed pre-UAT commands | Relevant typecheck, lint, and build only. [VERIFIED: `57-CONTEXT.md`; VERIFIED: `CLAUDE.md`] |
| Prohibited pre-UAT activity | No tests and no browser harness. [VERIFIED: `57-CONTEXT.md`] |

### Phase Behaviors to Evidence Map

| Behavior | Evidence type before UAT | Command / method | New automated file |
|---|---|---|---|
| Title-ID precedence and conflict preservation | Code inspection plus synthetic/manual evidence only | Focused lint/typecheck; record fixture evidence honestly. [VERIFIED: `57-CONTEXT.md`] | Deferred |
| Exact ScreenScraper routing | Code inspection, no provider loop | Inspect service call path and sanitized logs; at most one necessary live lookup. [VERIFIED: `57-CONTEXT.md`] | Deferred |
| Rename reconciliation | Focused code inspection | Confirm it follows existing mapping/hash proof rather than metadata merge. [VERIFIED: `57-CONTEXT.md`] | Deferred |
| `4 GB OR >20` predicate | Typecheck/lint/build only | Backend/frontend relevant gates, no test execution. [VERIFIED: `57-CONTEXT.md`] | Deferred |
| Standard ZIP truthful states | Typecheck/lint/build only | No browser claim before human UAT. [VERIFIED: `57-CONTEXT.md`] | Deferred |

### Wave 0 Gaps

No test or Storybook additions are allowed before explicit post-UAT instruction. [VERIFIED: `57-CONTEXT.md`]

## Security Domain

### Applicable ASVS Categories

| ASVS category | Applies | Standard control |
|---|---|---|
| V2 Authentication | Yes | Retain existing protected manifest routes and account-bound manifests. [VERIFIED: `backend/endpoints/download_manifests.py`] |
| V3 Session Management | Yes | Preserve existing request user/session ownership checks. [VERIFIED: `backend/endpoints/download_manifests.py`] |
| V4 Access Control | Yes | Server-owned inventory eligibility and existing visibility guard, never UI authorization. [VERIFIED: `backend/endpoints/download_manifests.py`; VERIFIED: `57-CONTEXT.md`] |
| V5 Input Validation | Yes | Strict recognized serial forms, bounded SFO parsing, and existing request schema validation. [VERIFIED: `backend/handler/metadata/sony_serials.py`; VERIFIED: `backend/endpoints/responses/download_manifest.py`; ASSUMED] |
| V6 Cryptography | Yes | Reuse existing SHA-256 member evidence; do not introduce cryptographic code. [VERIFIED: `backend/handler/filesystem/folder_download.py`] |

### Known Threat Patterns

| Pattern | STRIDE | Standard mitigation |
|---|---|---|
| Malformed or oversized local SFO | Tampering / Denial of service | Mapping-authorized, bounded read; reject malformed data as absent evidence. [ASSUMED] |
| Serial/title-driven catalog merge | Tampering | Separate metadata matching from reconciliation and require existing exact mapping/hash evidence. [VERIFIED: `57-CONTEXT.md`; VERIFIED: `backend/handler/scan_mapping_identity_recovery.py`] |
| Provider credential leakage | Information disclosure | Continue sensitive query sanitization and do not log/store credentials. [VERIFIED: `backend/handler/metadata/base_handler.py`; VERIFIED: `backend/handler/metadata/ss_handler.py`] |
| Frontend-forged count eligibility | Elevation of privilege | Recompute and authorize from server-side verified component members at the manifest endpoint. [VERIFIED: `backend/endpoints/download_manifests.py`; VERIFIED: `backend/endpoints/responses/folder_download.py`] |

## Sources

### Primary (HIGH confidence)

- [GameDB-PS3 repository](https://github.com/niemasd/GameDB-PS3) - structured downloads, source declaration, and GPL-3.0 repository notice.
- [GameDB-PS3 LICENSE](https://raw.githubusercontent.com/niemasd/GameDB-PS3/master/LICENSE) - GPL-3.0 text.
- [GameDB parent repository](https://github.com/niemasd/GameDB) - structured-download intent and attribution request.
- [GameTDB FAQ](https://www.gametdb.com/Main/FAQ) - software backlink and website-permission statements.
- [GameTDB PS3 database](https://www.gametdb.com/PS3/HomePage) - PS3 database existence.
- [RPCS3 Game Compatibility](https://github.com/RPCS3/rpcs3/wiki/Game-Compatibility) - Game ID and game-media granularity.
- [RPCS3 repository](https://github.com/RPCS3/rpcs3) - project purpose and GPL-2.0-only notice.

### Repository evidence (HIGH confidence)

- `backend/handler/metadata/sony_serials.py`, `base_handler.py`, `ss_handler.py`, and `adapters/services/screenscraper.py` - current serial, local-index, provider, quota, and sanitization seams.
- `backend/handler/scan_folder_download.py`, `handler/filesystem/folder_download.py`, `endpoints/responses/folder_download.py`, and `endpoints/download_manifests.py` - complete-inventory, capability, and authorization seams.
- `backend/handler/scan_mapping_identity_recovery.py` - exact mapping transition recovery boundary.
- `frontend/src/v2/components/GameDetails/PcComponents.vue`, `DownloadSelectionDialog.vue`, and `DownloadManager.vue` - existing standard ZIP preparation and handoff UI.

### Research limitation

- `tasks/za-20261202-ps3-title-id-analysis.md` is absent from this checkout. It was not substituted with guessed provider behavior. [VERIFIED: filesystem check]
- No live metadata provider, GameDB payload, GameTDB payload, RPCS3 compatibility API, or secret was accessed. [VERIFIED: research activity]

## Metadata

**Confidence breakdown:**

- Standard stack: HIGH for reuse of existing code, MEDIUM for the SFO parser contract because no current repository implementation exists.
- Architecture: HIGH for provider/download/reconciliation ownership boundaries because they are locked and already represented in code.
- Licensing/data: MEDIUM because official project licensing/source statements are verified, but their application to ZA's chosen distribution/cache model requires an owner/legal decision.

**Research date:** 2026-12-03
**Valid until:** 2027-01-02, except provider terms and licensing approval should be rechecked immediately before activation.
