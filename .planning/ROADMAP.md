# Roadmap: RomM PC Library

## Overview

Milestone v1.2 adds a cross-platform Tauri/Rust downloader to the existing
immutable PC-library model. It delivers selected original files directly to a
user-chosen Windows or Linux/Bazzite destination, resumes safely, verifies every
file, and never creates a whole-game ZIP or changes the NAS library.

## Phases

- [x] **Phase 1: Immutable Storage Foundation** - Establish portable root and mapping identity plus canonical, adversarially tested path resolution. (completed 2026-08-05)
- [x] **Phase 2: Read-only Policy Boundary** - Enforce one server-side operation policy and separate source storage from every writable RomM location. (completed 2026-08-10)
- [x] **Phase 3: Mapping Administration Contracts** - Provide authorized, audited APIs for roots, safe browsing, and mapping lifecycle operations. (completed 2026-08-11)
- [x] **Phase 4: V2 Storage Design Specification** - Derive a RomM-native design contract for the new storage surfaces from read-only Team4s principles. (completed 2026-08-12)
- [x] **Phase 5: Preview and Read-path Cutover** - Make preview, scanning, watching, hashing, streaming, and downloading mapping-aware and non-mutating. (completed 2026-08-12)
- [ ] **Phase 6: Safe Lifecycle and Legacy Migration** - Make catalog removal and legacy-layout migration explicit, reversible, and source-safe.
- [ ] **Phase 7: V2 Storage Administration Experience** - Deliver accessible root, browser, mapping, and preview workflows in the sole active UI.
- [x] **Phase 8: Bounded V1 Removal** - Remove the frozen frontend and compatibility paths behind a dedicated v2 regression gate. (completed 2026-08-27)
- [x] **Phase 9: Operational Immutability Proof** - Functionally accepted after completed isolated UAT (2026-08-31). The optional synthetic-harness replacement is deferred from this milestone.
- [ ] **Phase 10: PC Integration Model** - Model immutable PC game components and manifests, then enrich recognized games through safe metadata sources.
- [x] **Phase 14: Immutable Download Manifests** - Turn selected existing PC components into stable, hash-backed download manifests. (completed 2026-09-16)
- [x] **Phase 15: Direct Resumable Transfer** - Serve manifest files directly with snapshot-bound HTTP Range resume and no ZIP packaging. (completed 2026-09-16)
- [ ] **Phase 16: Cross-platform Desktop Client** - Retain the Tauri/Rust Windows and Linux/Bazzite prototype for later cleanup; mandatory installers and desktop distribution are cancelled product scope.
- [x] **Phase 17: Browser Download Manager** - Deliver browser-only direct downloads from v2 with server-validated component or allowed-file selection, one immutable manifest, original direct member downloads, a standard attachment baseline, an optional capability-detected File System Access enhancement, controlled queues, and read-only source safety. Phase 16 installer UAT does not block this phase. (completed 2026-09-18)

## Phase Details

### Phase 1: Immutable Storage Foundation

**Goal**: Operators have a portable storage model whose roots and relative mappings cannot resolve outside the approved immutable library.
**Depends on**: Nothing (first phase)
**Requirements**: ROOT-01, ROOT-02, ROOT-03, ROOT-04, PATH-01, PATH-02, PATH-03, PATH-04, PATH-05, TEST-01
**Success Criteria** (what must be TRUE):

1. An operator can register the deployment-mounted library as an active `external_read_only` root and see its safe health state without any probe creating content.
2. A platform location is stored only as a normalized relative path, separate from the deployment-owned container root and without a NAS host path.
3. Valid nested and Unicode directories resolve inside the root, while absolute, drive, UNC, traversal, missing, file-target, disabled-root, and symlink cases fail closed.
4. The storage schema upgrades across MariaDB, MySQL, and PostgreSQL without changing any source-library content.

**Plans:** 7/7 plans complete

Plans:

- [x] `01-01-PLAN.md` - Immutable storage models and portable 0108 migration
- [x] `01-02-PLAN.md` - Pure lexical normalization and bounded errors
- [x] `01-03-PLAN.md` - Non-mutating health and canonical resolution
- [x] `01-04-PLAN.md` - Atomic root registration and mapping persistence
- [x] `01-05-PLAN.md` - Adversarial matrix and cross-dialect evidence
- [x] `01-06-PLAN.md` - PostgreSQL-safe mapping locks and bounded persistence errors
- [x] 01-07-PLAN.md - MariaDB/MySQL errno-gated duplicate diagnostic classification

### Phase 2: Read-only Policy Boundary

**Goal**: Every operation addressing an external root is authorized by one deny-by-default policy before filesystem access.
**Depends on**: Phase 1
**Requirements**: ROOT-05, SAFE-01, SAFE-02, SAFE-03, SAFE-04, SAFE-05, SAFE-06, TEST-03
**Success Criteria** (what must be TRUE):

1. Users can list, stat, read, scan, hash, stream, and download external content while all RomM-owned output remains outside the root.
2. Direct API and internal workflow attempts to create, upload, write, overwrite, rename, move, copy, delete, extract, patch, or create directories are rejected before filesystem access.
3. The same denials hold on a writable test fixture and on a container-mounted `:ro` fixture, proving that application policy does not depend on mount errors.
4. Every existing filesystem mutation path is either governed by the central policy or demonstrably unable to address an external root.

**Plans:** 11/11 plans complete

Plans:

**Wave 1: Policy contract**

- [x] 02-01-PLAN.md - Closed policy kernel and denial matrix

**Wave 2: Operation-bound access**

- [x] 02-02-PLAN.md - Descriptor-relative operation capabilities

**Wave 3: Trusted storage composition**

- [x] 02-03-PLAN.md - Trusted legacy external-root provider, singleton overlap validation, and owned-storage mutation boundary

**Wave 4: Read consumers**

- [x] 02-04-PLAN.md - Complete external read-consumer enforcement

**Wave 5: Mutation consumers (parallel after Waves 3 and 4)**

- [x] 02-05-PLAN.md - Existing endpoint and mixed ROM enforcement
- [x] 02-06-PLAN.md - Archive, ZIP, exporter, audio, and patch enforcement
- [x] 02-07-PLAN.md - Sync, watcher, platform, cleanup, and task enforcement

**Wave 6: Closed inventory**

- [x] 02-08-PLAN.md - Closed post-enforcement inventory gate

**Wave 7: Deployment and final evidence**

- [x] 02-09-PLAN.md - Dual-mount and canonical final gate

**Wave 8: Verification gap closure**

- [x] 02-10-PLAN.md - Close external identity authority and fail-closed inventory discovery

**Wave 9: Independent discovery gap closure**

- [x] 02-11-PLAN.md - Close alias-aware and typed raw-root AST authority discovery

**Cross-cutting constraints**

- Authorization is deny-by-default, uses trusted storage classification, and occurs before any filesystem observation or mutation.
- External reads and RomM-owned writes require separate operation-bound grants; caller path text cannot forge storage authority.
- Direct API denials use the stable bounded HTTP 403 contract, while job and internal denials fail visibly and terminally without fallback or partial success.
- The mutation inventory is closed: every seam is policy-governed or structurally and testably RomM-owned-only, and any unclassified seam blocks completion.
- Writable and container-mounted read-only fixtures must produce identical denial results without path disclosure.

### Phase 3: Mapping Administration Contracts

**Goal**: Authorized administrators can safely inspect roots and manage one audited, non-overlapping relative mapping per platform.
**Depends on**: Phase 2
**Requirements**: MAP-01, MAP-02, MAP-03, MAP-04, MAP-05, MAP-06, API-01, API-02, API-03, API-04, AUD-01, AUD-02, TEST-02
**Success Criteria** (what must be TRUE):

1. An administrator can list safe root status and browse only directories contained within a selected root using relative paths.
2. An administrator can create, change, test, inspect, and remove a platform mapping through typed APIs without source mutation.
3. Multiple platforms can use distinct directories under one root, while duplicate or ancestor/descendant overlaps and second active mappings are rejected clearly.
4. Unauthenticated callers cannot enumerate library structure, non-administrators cannot mutate mappings, and missing mappings never fall back silently.
5. Mapping changes produce an audit record with actor, timestamp, platform, action, and old/new relative values without leaking host or unrelated filesystem paths.

**Plans:** 6/8 plans complete

Plans:

- [x] 03-01-PLAN.md - Portable mapping lifecycle and immutable audit schema
- [x] 03-02-PLAN.md - Pure live health and bounded contained directory browsing
- [x] 03-03-PLAN.md - Transactional optimistic mapping lifecycle and audit service
- [x] 03-04-PLAN.md - Authorized safe root and browser API contracts
- [x] 03-05-PLAN.md - Typed audited mapping administration API lifecycle
- [x] 03-06-PLAN.md - Non-mutating preview, OpenAPI generation, and final evidence

### Phase 4: V2 Storage Design Specification

**Goal**: The new storage workflows have an implementation-ready RomM v2 design contract informed by Team4s principles without copying its code, assets, or identity.
**Depends on**: Phase 3
**Requirements**: UI-05
**Success Criteria** (what must be TRUE):

1. A reviewed specification defines hierarchy, spacing, typography, navigation, card, and state-presentation rules for storage roots, folder browsing, and platform mappings.
2. The specification maps every proposed pattern to RomM's Vue v2 tokens, primitives, responsive system, and universal input conventions.
3. Reviewers can verify that Team4s was inspected read-only and that no React component, source file, asset, branding, or runtime dependency was copied or modified.

**Plans:** 3/3 plans complete
**UI hint**: yes

Plans:

- [x] 04-01-PLAN.md - Backend, route, workflow, deep folder selection, and scalability contract
- [x] 04-02-PLAN.md - Accessible states, v2 system mapping, provenance, traceability, and validation
- [x] 04-03-PLAN.md - Universal input fidelity gap closure and objective live-architecture gates

### Phase 5: Preview and Read-path Cutover

**Goal**: All discovery and content-read workflows use stable mappings and preserve the external archive byte-for-byte.
**Depends on**: Phase 3
**Requirements**: SCAN-01, SCAN-02, SCAN-03, SCAN-04, SCAN-05, SCAN-06
**Success Criteria** (what must be TRUE):

1. An administrator can request a bounded preview showing safe health, file and directory counts, estimated size, and clear partial or pending status without creating catalog records.
2. Manual, scheduled, and watcher-driven scans resolve the active platform mapping and persist discoveries only to RomM-owned storage.
3. Hashing, streaming, playing, downloading, worker, and redirect paths read the mapped source without writing beside it or using the legacy fixed layout.
4. Queued work detects a changed or missing mapping identity and fails clearly instead of being silently redirected.

**Plans**: 8/8 plans complete

Plans:

- [x] `05-01-PLAN.md` - Integration contract and executable storage inventory
- [x] `05-02-PLAN.md` - Mapping-bound scan context and pipeline cutover
- [x] `05-03-PLAN.md` - Manual, scheduled, and watcher scan orchestration
- [x] `05-04-PLAN.md` - Bounded durable scan preview
- [x] `05-05-PLAN.md` - Hashing and single-file delivery cutover
- [x] `05-06-PLAN.md` - Multi-file download preflight and immutable delivery
- [x] `05-07-PLAN.md` - Complete mapped read cutover gates
- [x] `05-08-PLAN.md` - Metadata export destination hardening

### Phase 6: Safe Lifecycle and Legacy Migration

**Goal**: Operators can remove catalog state and bridge existing layouts without restructuring or deleting source content.
**Depends on**: Phase 5
**Requirements**: CAT-01, CAT-02, CAT-03, CAT-04, MIG-01, MIG-02, MIG-03, MIG-04, MIG-05
**Success Criteria** (what must be TRUE):

1. A user can remove a game from the catalog while every original source file and directory remains unchanged.
2. An administrator can remove a mapping without deleting indexed games or source content, and external-root mutation actions remain absent and server-blocked.
3. Existing supported layouts can be represented as roots and relative mappings without moving, renaming, copying, or creating library content.
4. Ambiguous legacy layouts require an explicit manual mapping rather than a guess, and any compatibility fallback is visible and time-bounded.
5. Mappings survive restarts and normal deployment operations, with portable and practically reversible database migration behavior.

**Plans**: 54/54 plans complete, manually accepted on 2026-09-15.

**Closure note**: The product and targeted acceptance checks were accepted after UAT. The final disposable full-run evidence publisher did not replace its historical JSON record, despite cleanup, stopped-service, generated-tree, and baseline audits passing. This was explicitly accepted for closure to unblock the next phase.

Plans:

- [x] `06-01-PLAN.md` - Durable ownership and lifecycle schema
- [x] `06-02-PLAN.md` - Catalog-only game removal
- [x] `06-03-PLAN.md` - Mapping removal, cancellation, and reconnection
- [x] `06-04-PLAN.md` - Exact bounded legacy detection
- [x] `06-05-PLAN.md` - Typed impact preview and manual outcomes
- [x] `06-06-PLAN.md` - Atomic per-platform migration
- [x] `06-07-PLAN.md` - Productive first-use CAS integration
- [x] `06-08-PLAN.md` - Typed rollback API and durable persistence
- [x] `06-09-PLAN.md` - Integration immutability and contract closure
- [x] `06-10-PLAN.md` - Close the detached user-value and retained-identity reconnection gap.
- [x] `06-11-PLAN.md` - Remove forbidden source-file deletion affordances and language from the active v2 ROM removal flow.
- [x] `06-12-PLAN.md` - Bind migration confirmation to the current canonical source and exact catalog identity set.
- [x] `06-13-PLAN.md` - Replace blanket platform rollback with exact prior catalog restoration.
- [x] `06-14-PLAN.md` - Close the three bounded robustness warnings from Phase 6 review.
- [x] `06-15-PLAN.md` - Re-run Phase 6 as a complete, adversarial closure and correct its validation evidence.
- [x] `06-16-PLAN.md` - Establish the source locale contract and first bounded translation batch for catalog-only ROM removal.
- [x] `06-17-PLAN.md` - Complete the bounded catalog-only translation rollout and prove repository-wide locale parity.
- [x] `06-18-PLAN.md` - Remove active-v2 mutation of generic and sidecar/shared files under the external source root.
- [x] `06-19-PLAN.md` - Make retained identity reconnection durable, idempotent, and retry-safe.
- [x] `06-20-PLAN.md` - Repair seeded-0111 portability and the aggregate HASH budget race.
- [x] `06-21-PLAN.md` - Bind rollback to immutable migration-time row lineage.
- [x] `06-22-PLAN.md` - Make harness cleanup retry-safe and correct screenshot lifecycle contracts.
- [x] `06-23-PLAN.md` - Run final Phase 6 integration and adversarial closure. (completed 2026-08-20)
- [x] `06-24-PLAN.md` - Remove firmware external mutation authority and prove backend denial.
- [x] `06-25-PLAN.md` - Remove active-v2 external upload and source-directory creation.
- [x] `06-26-PLAN.md` - Close source rename and install the final v2 mutation inventory.
- [x] `06-27-PLAN.md` - Authorize changed source names before every database, owned-resource, or filesystem effect.
- [x] `06-28-PLAN.md` - Enforce immutable rollback lineage across supported bulk ORM mutation paths.
- [x] `06-29-PLAN.md` - Make the active-v2 external-mutation inventory complete and fail closed.
- [x] `06-30-PLAN.md` - Correct lower-bound semantics for budget-limited legacy observations.
- [x] `06-31-PLAN.md` - Make owned create and replace writes complete and failure-atomic.
- [x] `06-32-PLAN.md` - Re-run complete Phase 6 integration and adversarial verification.

**Wave 1 — Gap closure: independent safety foundations**

Dependency note: Plans 06-33, 06-34, 06-35, 06-36, 06-37, 06-38, 06-40, and 06-41 have no new-plan dependencies and can execute in parallel.

- [x] `06-33-PLAN.md` - Make OwnedCreate a complete-durable-content-or-no-final-publication primitive.
- [x] `06-34-PLAN.md` - Mask hidden screenshot-upload targets before every owned filesystem or database effect.
- [x] `06-35-PLAN.md` - Separate metadata-only HEAD validation from productive GET use and encode download filenames safely.
- [x] `06-36-PLAN.md` - Close every remaining transport-form blind spot in the active-v2 semantic mutation inventory.
- [x] `06-37-PLAN.md` - Define exact private source-observed identity evidence at the detector boundary.
- [x] `06-38-PLAN.md` - Install the approved primary-manual copy contract in en_US and the first locale batch.
- [x] `06-40-PLAN.md` - Create the singular request and progress contract consumed by the safe manual UI.
- [x] `06-41-PLAN.md` - Add the viewer control contract needed to keep the existing manual visible but non-racing while replacement is pending.

**Wave 2 — Gap closure: dependent persistence and replacement**

Dependency note: Plan 06-39 depends on 06-38; Plan 06-42 depends on 06-37; Plan 06-43 depends on 06-33.

- [x] `06-39-PLAN.md` - Complete the approved primary-manual translations and global locale parity.
- [x] `06-42-PLAN.md` - Persist only bounded digests of exact source-observed identities and invalidate rows that lack that evidence.
- [x] `06-43-PLAN.md` - Make primary-manual replacement single-file, serialized by compare-and-swap, and failure-atomic.

**Wave 3 — Gap closure: migration and active-v2 integration**

Dependency note: Plan 06-44 depends on 06-35 and 06-42; Plan 06-45 depends on 06-38, 06-39, 06-40, 06-41, and 06-43.

- [x] `06-44-PLAN.md` - Bind legacy preview and migration reconnection to the exact private source-observed identity set.
- [x] `06-45-PLAN.md` - Implement the approved single-file primary-manual interaction without redesigning Game Details or Phase 7 storage administration.

**Wave 4 — Gap closure: dialect authority**

Dependency note: Plan 06-46 depends on 06-44.

- [x] `06-46-PLAN.md` - Extend the authoritative migration verifier for the private source-identity revision and exact reconnection behavior.

**Wave 5 — Gap closure: final adversarial integration**

Dependency note: Plan 06-47 depends on every new implementation plan, 06-33 through 06-46.

- [x] `06-47-PLAN.md` - Run the complete adversarial Phase 6 closure and update evidence only after exact cleanup.

### Phase 7: V2 Storage Administration Experience

**Goal**: Administrators can complete the safe storage-root and platform-mapping workflow end to end in accessible UI v2 surfaces.
**Depends on**: Phase 4, Phase 5, Phase 6
**Requirements**: UI-01, UI-02, UI-03, UI-04, UI-06
**Success Criteria** (what must be TRUE):

1. An administrator can see each root's identity, immutable mode, activity, health, last check, and safe errors without host-path leakage.
2. An administrator can navigate and select nested or Unicode directories only within the chosen root.
3. An administrator can select a root and directory, test it, preview the scan, save the mapping, and remove it from one coherent v2 workflow.
4. The interface explains that RomM indexes but never changes original files and presents accessible loading, empty, error, forbidden, unreachable, and pending states.
5. The complete workflow is usable with mouse, touch, keyboard, and gamepad across supported responsive layouts.

**Plans**: 4/4 complete
**UI hint**: yes

### Phase 8: Bounded V1 Removal

**Goal**: The fork boots only UI v2, with every supported route and shared dependency proven intact after the frozen frontend is removed.
**Depends on**: Phase 7
**Requirements**: V2-01, V2-02, V2-03, V2-04, V2-05
**Success Criteria** (what must be TRUE):

1. Users enter UI v2 directly with no UI-version preference, switch, named-view fallback, or `NotReady` handoff to v1.
2. Every supported route renders a real v2 view, while deliberately retired routes fail or redirect according to an explicit route inventory.
3. Pairing, authentication, theme, router, shared stores, API services, generated types, and overlays required by v2 pass a dedicated regression suite after v1 files are deleted.
4. Frozen v1 views, components, layouts, console surfaces, banners, fallbacks, and v1-only compatibility code are absent from the shipped frontend.

**Plans**: Closed by manual live-UAT acceptance on 2026-09-15.

**Closure note**: The remaining production-like proof is intentionally delegated to the user's live UAT. Keep the fast automated safety tests; do not require the expensive full temporary-stack gate for ordinary development changes.

### Phase 9: Operational Immutability Proof

**Goal**: Operators have production-like evidence and guidance showing that supported NAS workflows preserve the archive and do not disrupt Team4s.
**Depends on**: Phase 8
**Requirements**: TEST-04, TEST-05, TEST-06, DOC-01, DOC-02, DOC-03
**Success Criteria** (what must be TRUE):

1. Integration evidence covers read-only mounting, multiple mappings, mapping changes, scanning, streaming, downloading, restart persistence, legacy migration, nginx, and worker paths.
2. Before/after evidence shows source content, names, structure, sizes, hashes, and non-access timestamps unchanged across every supported workflow.
3. An operator can deploy one `:ro` root with separate writable storage and follow documented mapping, browsing, migration, catalog-removal, security, troubleshooting, limitation, and atime guidance.
4. Operational instructions require an approved maintenance window for a real NAS mount and prohibit Team4s source, service, restart, or active-encode changes.

**Plans**: Manual UAT closure

### Phase 10: PC Integration Model

**Goal**: Operators can model existing PC games as immutable component sets and enrich recognized games without changing any source library.
**Depends on**: Phase 9
**Requirements**: PCMOD-01, PCMOD-02, PCMOD-03, PCMOD-04, PCMETA-01, PCMETA-02, PCLB-01, PCLB-02, PCRP-01, PCSAFE-01, PCTEST-01
**Success Criteria** (what must be TRUE):

1. An operator can inspect one PC game as a base game with explicitly classified updates, DLCs, hotfixes, language packs, and extras.
2. Each component has a stable manifest of contained relative files, byte sizes, and strong digests, while the read-only source root remains unchanged.
3. A recognized PC game can be matched against configured IGDB, SteamGridDB, MobyGames, and a read-only local LaunchBox library, with the selected metadata and eligible media visible in v2.
4. Ambiguous component layouts, unavailable providers, and unsupported media sources fail clearly and never create, rename, move, or modify source files.
5. RiotPixels is only enabled after documented API, rights, and operational constraints have passed a dedicated provider evaluation.

**Plans**: 3/3 plans executed
**UI hint**: yes

## Progress

| Phase                                   | Plans Complete | Status      | Completed  |
| --------------------------------------- | -------------- | ----------- | ---------- |
| 1. Immutable Storage Foundation         | 7/7            | Complete    | 2026-08-05 |
| 2. Read-only Policy Boundary            | 11/11          | Complete    | 2026-08-10 |
| 3. Mapping Administration Contracts     | 6/6            | Complete    | 2026-08-11 |
| 4. V2 Storage Design Specification      | 3/3            | Complete    | 2026-08-12 |
| 5. Preview and Read-path Cutover        | 8/8            | Complete    | 2026-08-12 |
| 6. Safe Lifecycle and Legacy Migration  | 52/54          | In Progress |            |
| 7. V2 Storage Administration Experience | 3/3            | Complete    | 2026-08-26 |
| 8. Bounded V1 Removal                   | 4/4            | Complete    | 2026-08-27 |
| 9. Operational Immutability Proof       | Manual UAT     | Complete    | 2026-09-15 |
| 10. PC Integration Model                | 3/3            | Complete    | 2026-09-15 |
| 14. Immutable Download Manifests        | 4/4            | Complete    | 2026-09-16 |
| 15. Direct Resumable Transfer           | 3/3            | Complete    | 2026-09-16 |
| 16. Cross-platform Desktop Client       | 5/6            | In Progress |            |
| 17. Browser Download Manager            | 13/13          | Complete    | 2026-09-24 |

### Phase 11: Local PC Media and DLC Navigation

**Goal:** Let an operator select safe local PC artwork, match DLC independently,
and open locally owned DLC files from Overview without leaving RomM.
**Requirements**: PCLM-01, PCLM-02, PCDLC-01, PCDLC-02, PCSAFE-01, PCTEST-01
**Depends on:** Phase 10
**Plans:** 3/3 plans executed

Plans:

- [x] 11-01-PLAN.md: Persist and reconcile manifest-bound local media safely.
- [x] 11-02-PLAN.md: Add independent DLC review and internal v2 navigation.
- [x] 11-03-PLAN.md: Prove the isolated end-to-end flow and record UAT.

### Phase 12: DLC detail pages for local PC components

**Goal:** Each locally present, independently matched PC DLC has a dedicated, parent-owned v2 detail page that presents its selected local identity, media, and immutable files without changing the source library.
**Requirements**: TBD
**Depends on:** Phase 11
**Plans:** 12/12 plans executed

Plans:

- [x] 12-02-PLAN.md: Register the canonical route and strict parent-owned resolver.
- [x] 12-04-PLAN.md: Localize the first bounded DLC-detail locale batch.
- [x] 12-05-PLAN.md: Complete DLC-detail locale parity.
- [x] 12-01-PLAN.md: Route both parent-detail DLC entry points to the canonical page.
- [x] 12-03-PLAN.md: Render selected component detail evidence and immutable files.
- [x] 12-06-PLAN.md: Prove source safety and complete visual and input validation.
- [x] 12-07-PLAN.md: Persist component-owned media and notes.
- [x] 12-08-PLAN.md: Add target-aware PC matcher APIs.
- [x] 12-09-PLAN.md: Expose contained DLC resources and downloads.
- [x] 12-10-PLAN.md: Route PC metadata actions through the shared matcher.
- [x] 12-11-PLAN.md: Deliver the DLC detail experience.
- [x] 12-12-PLAN.md: Record automated acceptance and user UAT.

### Phase 13: PC IGDB metadata and DLC media

**Goal:** Enrich Windows PC parent ROMs and unambiguously linked DLCs with
normalized IGDB metadata and RomM-owned media, then present it in their v2
detail views without mutating the source library.
**Requirements**: PC-specific developer, publishers, themes, Windows release
date, owned cover/screenshots/artwork, and parent/DLC detail presentation.
**Depends on:** Phase 12
**Plans:** 5/5 plans executed

Plans:

- [x] 13-01-PLAN.md: Normalize and persist structured PC IGDB metadata.
- [x] 13-02-PLAN.md: Enrich scan-time parents and unambiguous DLCs with owned media.
- [x] 13-03-PLAN.md: Expose and render PC metadata/media in v2 parent and DLC details.
- [x] 13-04-PLAN.md: Verify safety, metadata, media, and focused UAT.
- [x] 13-05-PLAN.md: Close accepted DLC media and notes UX gaps. (completed 2026-09-14)

### Phase 14: Immutable Download Manifests

**Goal:** A selected whole PC game or component set has one immutable,
hash-backed download manifest without changing the source library.
**Depends on:** Phase 13
**Requirements:** DLMT-01, DLMT-02, DLMT-03

**Success Criteria:**

1. A user can select a whole game or exact components and receive a stable,
   server-authorized manifest.

2. Every manifest member has a safe relative destination path, exact byte size,
   and SHA-256 snapshot.

3. Changed, expired, or unsafe snapshots fail clearly and never authorize a
   mixed source version.

**Plans:** 4/4 plans complete

Plans:

- [ ] `14-01-PLAN.md` - Persist the immutable, owner-scoped download-manifest aggregate and portable 0119 migration.
- [ ] `14-02-PLAN.md` - Capture trusted current evidence and create all-or-nothing selected manifests with explicit lifecycle states.
- [ ] `14-03-PLAN.md` - Expose protected JSON manifest creation and retrieval APIs, then regenerate the additive OpenAPI contract.

### Phase 15: Direct Resumable Transfer

**Goal:** The server transfers each manifest file directly and safely resumes
large partial files without packaging or extracting content.
**Depends on:** Phase 14
**Requirements:** XFER-01, XFER-02, XFER-03, XFER-04

**Success Criteria:**

1. A 100-GB-class original file is delivered as itself, never as a whole-game
   ZIP or ZIP part.

2. A valid Range request resumes exactly at the verified partial byte offset.
3. A changed source snapshot fails rather than mixing data from two versions.
4. Sizes and offsets above 4 GiB remain correct and concurrency is bounded.

**Plans:** 3/3 plans complete

### Phase 16: Cross-platform Desktop Client

**Goal:** Retain a Tauri/Rust prototype for Windows and Linux/Bazzite download
recovery while deferring desktop cleanup. Mandatory installers, desktop handoff,
and distribution are cancelled product scope.
**Depends on:** Phase 15
**Requirements:** CLNT-01, CLNT-02, CLNT-03, CLNT-04, CLNT-05

**Success Criteria:**

1. The client resumes interrupted downloads after restart without re-downloading
   verified bytes.

2. It validates SHA-256 and atomically completes each original file.
3. It creates only manifest-authorized paths below the selected destination and
   clearly handles disk-full and permission failures.

**Plans:** 5/6 plans executed, with installer UAT blocked and non-blocking for Phase 17

### Phase 17: Browser Download Manager

**Goal:** RomM v2 lets users select PC game components or allowed individual files
and download the original immutable manifest files directly in the browser, with
a standard browser attachment baseline, an optional capability-detected File
System Access enhancement, and verified read-only source safety. Desktop handoff,
installers, and distribution are not part of this phase.
**Depends on:** Phase 14, Phase 15
**Requirements:** UXDL-01, SAFE-01, TEST-01

**Success Criteria:**

1. v2 creates an immutable manifest for a valid component or allowed file
   selection and downloads its original files without desktop software or ZIP
   packaging.

2. Standard browser downloads work as the compatible baseline; File System
   Access is capability-detected and never required.

3. The queue, transfer history, source-change handling, range protocol, and
   terminology distinguish browser handoff from a server-served response and
   enhanced-mode local verification.

4. The complete flow leaves the NAS and source library unchanged, does not
   expose source paths, and covers large-file and multi-file evidence.

**Plans:** 13/13 plans complete. Chromium live UAT completed; Firefox and Edge explicitly waived by product decision.

### Phase 18: Steam Metadata Integration für PC Games und DLCs

**Goal:** Add the official Steam Storefront provider to eligible PC games and safely identified DLC components, with German-first text while preserving IGDB relationships, manual data, and SteamGridDB's artwork-only role.
**Requirements**: [STEAM-01, STEAM-02, STEAM-03, STEAM-04, STEAM-05]
**Depends on:** Phase 17
**Plans:** 15/15 plans complete

Plans:

- [x] 18-01-PLAN.md — Harden the localized upstream-close Steam service, handler, and no-key configuration.
- [x] 18-02-PLAN.md — Repair the migration graph, persist Steam IDs/provenance, and prove migrations against disposable PostgreSQL.
- [x] 18-03-PLAN.md — Complete provider priority, heartbeat, distinct responsive/accessibility-verified v2 Steam presentation, and production build.
- [x] 18-04-PLAN.md — Integrate Steam PC candidates through one manual-safe merge policy.
- [x] 18-05-PLAN.md — Add IGDB-first safe Steam DLC enrichment.
- [x] 18-06-PLAN.md — Expose the stable API schema and regenerate TypeScript contracts separately from model migrations.
- [x] 18-07-PLAN.md — Add stored-ID-first PC automatic Steam scans without classic-ROM regressions.
- [x] 18-08-PLAN.md — Run phase-wide evidence gates and record the upstream/fork compatibility boundary.
- [x] 18-09-PLAN.md — Persist Steam provenance only on existing PC components without duplication or IGDB-field loss.
- [x] 18-10-PLAN.md — Fail closed when IGDB DLC hydration cannot establish an authoritative identity.
- [x] 18-11-PLAN.md — Run focused backend and MariaDB/PostgreSQL migration evidence in canonical Compose context.
- [x] 18-12-PLAN.md — Correct the generated detailed-ROM contract key link and audit closure coverage.
- [x] 18-13-PLAN.md — Diagnose and correct the two remaining parent-selection and component-persistence suite failures.
- [x] 18-14-PLAN.md — Make the historical PostgreSQL 0118 metadata view replacement type-stable and portable.
- [x] 18-15-PLAN.md — Re-run the 186-test Compose suite and full PostgreSQL cycle, then record final closure evidence.

### Phase 19: Fix PC quick-scan IGDB matching and safe DLC/expansion enrichment

**Goal:** Repair automatic Windows PC scans so compact names resolve with IGDB as reliably as Steam; repair existing Steam-only Windows PC records on IGDB-selected metadata refresh without duplicates; preserve fail-closed IGDB-first DLC/expansion enrichment and explicit manual component selection.
**Requirements**: D-01, D-02, D-03, D-04, D-05, D-06
**Depends on:** Phase 18
**Plans:** 2/2 plans complete

Plans:
**Wave 1**

- [x] 19-01-PLAN.md — Normalize compact Windows lookup titles only at the automatic IGDB name-search boundary.

**Wave 2** _(blocked on Wave 1 completion)_

- [x] 19-02-PLAN.md — Recover Steam-only Windows metadata in place and prove safe DLC/expansion enrichment.

### Phase 20: Media management and owned soundtrack uploads

**Goal:** Let operators manage provider and RomM-owned game media, select ordered overview/background assets, and upload/order/play owned soundtracks without any write to the external source library.
**Requirements**: MEDIA-01, MEDIA-02, MEDIA-03, MEDIA-04, MEDIA-05, MEDIA-06, MEDIA-07
**Depends on:** Phase 19
**Plans:** 10/10 plans complete

Plans:
**Wave 1**

- [x] 20-01-PLAN.md — Persist parent-ROM owned-media candidates, tombstones, placements, and safe ordering.

**Wave 2**

- [x] 20-09-PLAN.md — Add parent-owned media role and safe display-label contracts.

**Wave 3**

- [x] 20-10-PLAN.md — Backfill existing RomM-owned legacy media into manageable candidates.

**Wave 4**

- [x] 20-02-PLAN.md — Expose protected owned-media storage and API contracts.

**Wave 5**

- [x] 20-03-PLAN.md — Deliver provider screenshot management in v2 Media.

**Wave 6**

- [x] 20-04-PLAN.md — Deliver artwork/background ordering and reduced-motion-aware rotation.
- [x] 20-05-PLAN.md — Deliver owned soundtrack queue/player behavior.

**Wave 7**

- [x] 20-06-PLAN.md — Translate the first bounded Media locale batch.

**Wave 8**

- [x] 20-07-PLAN.md — Complete locale parity for all supported languages.

**Wave 9**

- [x] 20-08-PLAN.md — Record cross-dialect, cross-stack, and browser UAT evidence.

### Phase 21: Unify admin PC scans with German Steam metadata and media

**Goal:** Administrator scans for eligible Windows, Linux, and macOS PC games share targeted Steam enrichment: German-first same-App-ID text, non-destructive provenance/manual protection, and idempotent RomM-owned Steam-media reconciliation without source-library writes.
**Requirements**: STEAM-02, STEAM-05 (reused and extended for administrator-scan parity)
**Depends on:** Phase 20
**Plans:** 4 plans

Plans:

**Wave 1**

- [ ] 21-01-PLAN.md — Create the shared pure Steam PC patch and selected-candidate parity.
- [ ] 21-02-PLAN.md — Add durable safe Steam provider-media inventory reconciliation.

**Wave 2**

- [ ] 21-03-PLAN.md — Reconcile validated Steam media through RomM-owned storage.

**Wave 3**

- [ ] 21-04-PLAN.md — Wire new/update/complete scans, source-boundary tests, and Witcher-only UAT evidence.

### Phase 22: Bulk-automatisierung für PC-Spiel- und DLC-Zuordnung

**Goal:** Automatically discover newly added, correctly named PC game folders on a safe periodic schedule, apply only unambiguous Steam/IGDB/DLC metadata and media, and route every uncertain case to one protected, efficient administrator review queue.
**Requirements**: D-01, D-02, D-03, D-04, D-05, D-06, D-07, D-08
**Depends on:** Phase 21
**Plans:** 8 plans

Plans:

**Wave 1**

- [x] 22-01-PLAN.md — Persist an idempotent, version-bound PC automation review queue and guarded state machine.

**Wave 2**

- [x] 22-02-PLAN.md — Add fail-closed automatic PC matching and scheduled mapped discovery with Steam coverage and a tested UAT override.

**Wave 3**

- [x] 22-03-PLAN.md — Expose protected generated queue APIs with server-side candidate revalidation and safe batch application.

**Wave 4**

- [x] 22-04-PLAN.md — Deliver the v2 centralized review queue and manual-match reuse.

**Wave 5**

- [x] 22-05-PLAN.md — Translate the centralized queue through the full locale set and prove locale parity.

**Wave 6**

- [x] 22-06-PLAN.md — Prove isolated source immutability and complete browser UAT for scheduled bulk automation.

### Phase 23: Mehrsprachige Steam-Metadaten: deutsche, englische und weitere verfügbare Beschreibungstexte je Steam-App dauerhaft speichern und nach UI-Sprache anzeigen. (accepted 2026-10-05)

**Goal:** Persist German, English, and further configured Steam text variants per app, then display the stored variant that matches the selected UI language while preserving manual and non-Steam display authority.
**Requirements**: STEAM-02, STEAM-04, STEAM-05
**Depends on:** Phase 22
**Cross-cutting constraints:** Use only bounded server-side Steam language configuration and the existing `steam_metadata` JSON ownership boundary. Keep enrichment non-destructive and same-App-ID validated, expose variants only on detailed responses, resolve UI locale selection locally with English fallback, and use only isolated synthetic fixtures for UAT. No browser-to-Steam requests, database migration, NAS, Team4s, real library, or production data access is permitted.
**Plans:** 3/3 plans complete, awaiting Root UAT

Plans:

**Wave 1**

- [x] 23-01-PLAN.md: Acquire bounded, validated Steam text variants for the same app ID.

**Wave 2** (depends on 23-01)

- [x] 23-02-PLAN.md: Persist guarded parent and DLC Steam text variants through all enrichment paths.

**Wave 3** (depends on 23-02)

- [x] 23-03-PLAN.md: Publish typed detail metadata, resolve the selected UI language, and prove isolated browser UAT.

### Phase 24: V2 quality stabilization and legacy boundary cleanup

**Goal:** Make direct-v2 reliable and maintainable by fixing the observed test, router, i18n, prop-type, accessibility, and token issues, then establish and execute a typed data-access boundary that removes direct v2 dependence on legacy stores and services. Split oversized components and finish with production build and browser verification without changing read-only source-library guarantees.
**Requirements**: QA-01, QA-02, QA-03, QA-04, QA-05, QA-06, QA-07, QA-08
**Depends on:** Phase 23
**Cross-cutting constraints:** Preserve direct-v2 boot and all supported routes. Do not restore v1. Do not modify external libraries or use NAS, Team4s, real library data, or production credentials. Keep API contracts backend-owned, regenerate generated types after schema changes, preserve manual/provider ownership rules, and keep source-mutation controls fail-closed.
**Plans:** 14/14 plans executed

**Wave 1**

- [x] 24-01-PLAN.md: Repair current v2 test failures and runtime contract warnings.

**Wave 2** (depends on 24-01)

- [x] 24-02-PLAN.md: Close i18n parity, accessibility, and design-token governance gaps.
- [x] 24-03-PLAN.md: Harden router parameters, bootstrap behavior, and stale compatibility remnants.

**Wave 3** (depends on 24-02 and 24-03)

- [x] 24-04-PLAN.md: Introduce the v2 typed data-access boundary without behavior changes.

**Wave 4** (depends on 24-04)

- [x] 24-05-PLAN.md: Migrate v2 domains from legacy stores and services in bounded slices.
- [x] 24-06-PLAN.md: Decompose oversized v2 components and remove presentation coupling.

**Wave 5** (depends on 24-05 and 24-06)

- [x] 24-07-PLAN.md: Establish storage-aware operation contracts and compatibility translation.
- [x] 24-08-PLAN.md: Centralize provider resolution and operation lifecycle.
- [x] 24-09-PLAN.md: Define metadata/media ownership and per-item result policies.
- [x] 24-10-PLAN.md: Migrate every scan, refresh, matching, cover, and PC/DLC entry point.
- [ ] 24-11-PLAN.md: Run final Linux gates, preservation matrix, browser UAT, and document the handoff.

**Wave 9** (depends on 24-08, 24-09, and 24-10)

- [x] 24-12-PLAN.md: Inventory and decompose oversized runtime files without duplicating existing domain logic.

**Wave 10** (depends on 24-12)

### Phase 25: Scan-/Medien-Integration härten

**Goal:** Complete the end-to-end scan and media contract for mapped PC and classic-platform libraries by resolving provider authority, isolating per-item media failures, classifying OST as source-backed soundtrack audio with an existing download-to-owned-upload flow, and proving metadata, media, DLC, expansion, localization, and source immutability without duplicating existing storage, mapping, PC, provider, or socket logic.
**Depends on:** Phase 24
**Cross-cutting constraints:** Reuse PlatformStorageMapping, the v2 operation contract, the shared socket lifecycle, existing provider resolution, PC component ownership, and owned-media persistence. New production files target at most 500 logical lines; files above 500 require a decomposition decision; new files above 1,000 are prohibited except approved generated artifacts.
**Plans:** 4 plans

Plans:

**Wave 1**

- [ ] 25-01-PLAN.md: Repair provider-aware media reconciliation and per-item scan failure isolation.

**Wave 2** (depends on 25-01)

- [ ] 25-02-PLAN.md: Complete PC classification for OST, DLC, Expansion, archives, and NFO sidecars.

**Wave 3** (depends on 25-01 and 25-02)

- [ ] 25-03-PLAN.md: Run focused gates and blocking Linux Dev/browser UAT.
- [ ] 25-04-PLAN.md: Close correlated item outcomes, component isolation, and MariaDB evidence gaps.

### Phase 26: UI-UX Abschluss und manuelle, mehrsprachige Metadatenpflege

**Goal:** Close the remaining UI/UX gaps from live Linux Dev UAT and provide a
language-scoped manual description editor that preserves provider data and
works consistently for parent games, DLCs, and expansions.
**Depends on:** Phase 25
**Cross-cutting constraints:** Reuse the existing metadata, provider,
permission, locale, detail-surface, query invalidation, and v2 component
abstractions. Do not create a parallel storage, mapping, scan, or metadata
ownership model. Existing animation, sharp-background, soundtrack-role,
Steam, and scan fixes are regression scope only.
**Plans:** 3/3 plans complete

Plans:

**Wave 1**

- [x] 26-01-PLAN.md: Add the canonical locale-scoped manual description contract and lifecycle tests.

**Wave 2** (depends on 26-01)

- [x] 26-02-PLAN.md: Add the v2 detail-surface editor with provenance, reset, locale parity, and accessible states.

**Wave 3** (depends on 26-01 and 26-02)

- [x] 26-03-PLAN.md: Run automated regression gates and live Linux Dev/browser UAT for the complete UI scope.

### Phase 27: Reproduzierbare Portainer-/Docker-Installation für die RomM-Version

**Goal:** Publish a sanitized, reproducible Portainer/Docker installation path
for the GitHub main branch so another user supplies only their own storage
paths, secrets, and optional metadata-provider credentials while ROMs, media,
database contents, and real secrets remain outside Git.
**Requirements**: DEPLOY-27-01, DEPLOY-27-02, DEPLOY-27-03, DEPLOY-27-04
**Depends on:** Phase 26
**Cross-cutting constraints:** Reuse examples/docker-compose.example.yml,
docker/init_scripts/docker-entrypoint.sh, existing storage/media mounts, and
the existing migration/bootstrap path. Keep dev compose separate. Do not add a
parallel storage, mapping, metadata, media, or database architecture. Never
commit .env files, secrets, ROMs, images, database dumps, or runtime artifacts.
**Plans:** 3/3 plans complete

Plans:

**Wave 1**

- [x] 27-01-PLAN.md: Define the sanitized Portainer stack, operator env contract, and secret-safety checks.

**Wave 2** (depends on 27-01)

- [x] 27-02-PLAN.md: Close startup, migration, persistence, health, and secret-file behavior gaps.

**Wave 3** (depends on 27-01 and 27-02)

- [x] 27-03-PLAN.md: Publish installation documentation and run clean-clone Portainer/Docker UAT.

### Phase 28: YouTube preview, Steam app ID, and PC save/media management

**Goal:** Extend PC metadata and save/media handling while preserving existing storage and ownership boundaries.
**Depends on:** Phase 27
**Plans:** 4 plans

- [ ] 28-01-PLAN.md
- [ ] 28-02-PLAN.md
- [ ] 28-03-PLAN.md
- [ ] 28-04-PLAN.md

### Phase 29: Role-aware metadata, clickable themes, and multilingual behavior

**Goal:** Complete role-aware metadata, theme navigation, and multilingual behavior.
**Depends on:** Phase 28
**Plans:** 4/4 plans complete

- [x] 29-01-PLAN.md
- [x] 29-02-PLAN.md
- [x] 29-03-PLAN.md
- [x] 29-04-PLAN.md

### Phase 30: User-friendly Portainer installation documentation

**Goal:** Improve the user-facing Portainer installation documentation and verification path.
**Depends on:** Phase 29
**Plans:** 3 plans

- [ ] 30-01-PLAN.md
- [ ] 30-02-PLAN.md
- [ ] 30-03-PLAN.md

### Phase 31: Consistent multilingual game descriptions

**Goal:** Provide consistent multilingual game descriptions across supported detail surfaces.
**Depends on:** Phase 30
**Plans:** 1 plan

- [ ] 31-01-PLAN.md

### Phase 32: PGDP naming/Fresh Installation

**Goal:** Establish a clean PGDP deployment identity for fresh installs while retaining canonical RomM runtime contracts and protecting existing storage from mutation.
**Requirements:** PGDP-32-01
**Depends on:** Phase 31
**Plans:** 1/3 plans complete

- [x] 32-01-PLAN.md: Create the naming inventory and align fresh-install Compose/runtime/backend fixtures.
- [ ] 32-02-PLAN.md
- [ ] 32-03-PLAN.md

### Phase 33: Fresh-install first-run PC storage mapping before library scan

**Goal:** On a fresh installation, setup discovers direct folders under the mounted `Games` directory, auto-associates known names, lets the administrator assign unknown folders to PGDP platforms inline, persists safe internal mappings, and continues to normal administration only after the server confirms those mappings are ready for later scan/read flows.
**Requirements**: PGDP-33-01
**Depends on:** Phase 32
**Plans:** 10/10 plans executed; live-UAT collection correction added

Plans:

- [x] 33-01-PLAN.md - Historical storage primitives retained as internal mapping foundation
- [x] 33-02-PLAN.md - Implement server-owned direct Games-folder discovery and assignment API
- [x] 33-03-PLAN.md - Historical Home/Scan readiness gate retained for integration updates
- [x] 33-04-PLAN.md - Replace first-run summary with inline PGDP folder assignment
- [x] 33-05-PLAN.md - Connect saved assignments to backend scan and mapped read readiness
- [x] 33-07-PLAN.md - Complete mandatory locale parity for inline assignment
- [x] 33-08-PLAN.md - Gate Home and Scan on all-mapping readiness
- [x] 33-06-PLAN.md - Run fresh Linux stack and in-app browser UAT (tested live scope accepted 2026-10-20; gamepad and deep review remain open)
- [x] 33-09-PLAN.md - Complete dependent locale batch for inline assignment
- [x] 33-10-PLAN.md - Persist explicit collection folders, retire mistaken parent games safely and discover future children through normal and scheduled scans

### Phase 34: Reliable fresh installation and scan lifecycle

**Goal:** A fresh PGDP installation recovers incomplete setup and reaches a completed first library scan. First and normal scans expose confirmed durable state, bounded actionable failures and safe restart/cancellation recovery while preserving source storage.
**Requirements**: D-01, D-02, D-03, D-04, D-05, D-06, D-07, D-08, D-09, D-10, D-11, D-12, D-13, D-14, D-15, D-16
**Depends on:** Phase 33 implementation foundation; its open 33-06 browser acceptance is repeated after stabilization.
**Plans:** 5/16 plans executed; media corrective acceptance remains open

Plans:

**Wave 1**

- [x] 34-01-PLAN.md - Safe isolated test harness and executable defect reproductions

**Wave 2** *(blocked on Wave 1 completion)*

- [x] 34-02-PLAN.md - Durable acceptance, operation persistence and authorized lookup
- [x] 34-05-PLAN.md - Authenticated setup recovery and completion state

**Wave 3** *(blocked on Wave 2 completion)*

- [x] 34-15-PLAN.md - Attempt-owned media publication, exact recovery and shared transaction fence

**Wave 4** *(34-16 is the next isolated feasibility experiment; 34-07 needs completed 02/05)*

- [ ] 34-16-PLAN.md - Bounded test-only content-proof feasibility and mandatory decision checkpoint
- [x] 34-07-PLAN.md - Generated contracts and typed scan operation adapter

**Worker corrective prerequisite** *(after 34-16 decision and accepted media correction)*

- [ ] 34-03-PLAN.md - Recoverable dispatch, job recognition and worker fencing

The 34-16 experiment does not close CR05 or release 03 by SUMMARY existence. Production integration needs a subsequent explicit planning decision, unchanged regression evidence and independent review. CR10, CR09 and WR02 remain open. Historical 34-15 completion does not constitute media quality acceptance.

**Wave 5** *(blocked on Wave 4 completion)*

- [ ] 34-04-PLAN.md - Trusted checkpoints, safe restart and targeted metadata retry
- [ ] 34-06-PLAN.md - Resumable setup interface and explicit first-scan action
- [ ] 34-11-PLAN.md - Scope-safe lifecycle listeners and status reconciliation

**Wave 6** *(blocked on Wave 5 completion)*

- [ ] 34-09-PLAN.md - Setup recovery translations, first locale batch
- [ ] 34-12-PLAN.md - Server-confirmed scan states and persistent recovery actions

**Wave 7** *(blocked on Wave 6 completion)*

- [ ] 34-10-PLAN.md - Setup recovery translations, remaining locales
- [ ] 34-13-PLAN.md - Scan recovery translations, first locale batch

**Wave 8** *(blocked on Wave 7 completion)*

- [ ] 34-14-PLAN.md - Scan recovery translations, remaining locales

**Wave 9** *(blocked on Wave 8 completion)*

- [ ] 34-08-PLAN.md - Cross-process faults, production-like installation and Phase 33 reacceptance

**Cross-cutting constraints:**

- PGDP terminology, accessibility labels and interpolation semantics remain consistent.

### Phase 35: Incremental Windows quick scans and unidentified game status

**Goal:** Reuse unchanged identified Windows games during quick scans while reliably discovering new games, collection children and changed DLC/update content. Unidentified games remain visible with truthful retry status.
**Requirements**: D-01, D-02, D-03, D-04, D-05, D-06, D-07, D-08, D-09, D-10, D-11, SCAN-01, SCAN-02, SCAN-06, PCSAFE-01, PCTEST-01, UI-06, QA-04, QA-05, QA-06, QA-07. Phase-local decisions are delivery requirements; global IDs are regression/support mappings and do not change historical completion status.
**Depends on:** The implemented Phase 33/34 scan and collection lifecycle merged through PR #1. Historical independent review, physical gamepad and production Portainer acceptance remain separate open items.
**Status:** Complete, 14/14 plans implemented; live UAT explicitly accepted by the user on 2026-10-21. Independent verification confirms 24/24 functional truths. The legacy summary/localized-description defect is captured for a separate follow-up phase. Historical gates and global requirement acceptance remain unchanged.
**Plans:** 14/14 plans executed

**Success Criteria** (what must be TRUE):

1. Unchanged identified Windows games avoid repeated expensive component hashing, enrichment and media publication during manual and scheduled quick scans.
2. New games, new direct collection children and new or changed nested DLC/update content are found even when the parent directory timestamp is unchanged.
3. Unidentified games remain visible, and status distinguishes inventory reuse, unresolved identification and actual provider retry.
4. One shared implementation preserves mapping revisions, worker ownership, cancellation, source immutability and publication safety; existing scan modes and other platforms keep their semantics.
5. Regression and end-to-end evidence covers unchanged, changed, new and unidentified cases through manual and 15-minute scheduled entry points.

Plans:

**Wave 1**

- [x] 35-01-PLAN.md - Shared bounded PC inventory and contracts
- [x] 35-02-PLAN.md - Portable durable baseline and retry storage
- [x] 35-03-PLAN.md - Windows identity, scope and bounded retry policy
- [x] 35-04-PLAN.md - Actual provider request and logical execution observations
- [x] 35-09-PLAN.md - Incremental-scan copy in the first nine locales

**Wave 2** *(blocked on Wave 1 completion)*

- [x] 35-05-PLAN.md - Shared quick-scan reuse and safe changed-file reconciliation
- [x] 35-13-PLAN.md - Remaining nine locales and mandatory combined parity gate

**Wave 3** *(blocked on Wave 2 completion)*

- [x] 35-06-PLAN.md - Fenced baseline completion and bounded metadata-only retries

**Wave 4** *(blocked on Wave 3 completion)*

- [x] 35-07-PLAN.md - Durable orthogonal inventory, identity and retry status

**Wave 5** *(blocked on Wave 4 completion)*

- [x] 35-08-PLAN.md - Isolated generated contracts and typed status transport

**Wave 6** *(blocked on Wave 5 completion)*

- [x] 35-14-PLAN.md - Monotonic frontend status projection and bounded pages

**Wave 7** *(blocked on Wave 6 completion)*

- [x] 35-10-PLAN.md - Accessible v2 status summary and persistent unresolved rows

**Wave 8** *(blocked on Wave 7 completion)*

- [x] 35-11-PLAN.md - Actual isolated manual and scheduled worker proof

**Wave 9** *(blocked on Wave 8 completion)*

- [x] 35-12-PLAN.md - Isolated browser, security and final exact-source verification

**Cross-cutting constraints:**

- All scan status labels use actual translations and preserve interpolation

### Phase 36: Localized provider descriptions without legacy summary

**Goal:** Fetch, persist and display descriptions in the selected system language for Steam PC/Windows games and ScreenScraper console ROMs. Cover manual search, matching, confirmation, metadata refresh and all scan entry points, including scheduled scans. Use explicit English fallback, preserve manual text and Phase35 quick-scan performance, and retire legacy summary presentation.
**Requirements:** DESC-01, DESC-02, DESC-03, DESC-04, DESC-05, DESC-06, DESC-07, DESC-08, DESC-09, DESC-10, DESC-11.
**Depends on:** Phase35, merged to main through PR2 at b0d3f6ad61fdb5a502349fa449e5458e77de25d4 and accepted in live UAT.
**Status:** Complete, accepted by the user on 2026-10-23 after authorized Dev deployment and joint live UAT. All 17 plans and 35 tasks implemented; 24/24 technical truths verified. Cancellation workaround, unavailable controller/zoom and unexecuted live subcases remain documented exceptions. Historical obligations are unchanged.
**Plans:** 17/17 plans complete

**Success Criteria:**

1. No v2 description surface displays the obsolete unlocalized summary as a description fallback or silently stores it under a locale.
2. German/English provider text and any explicit fallback preserve their language and source; manual text remains protected.
3. A newly identified game and a game with an existing Steam identity but missing variants can acquire configured languages using the same bounded provider/merge owners, without repeating expensive inventory/media work for unchanged games.
4. Isolated regression and connected UI/worker evidence reproduce the Elden Ring failure and prove repair, empty/failure/backoff behavior, manual protection, concurrency and request accounting.
5. Existing data, auth, Games/media and15-minute schedule remain intact; no automatic deployment or historical acceptance closure.

Plans:

**Wave 1**

- [x] 36-01-PLAN.md - Establish conservative pure completeness/slot contracts and non-destructive field-wise provider merge. No DDL.
- [x] 36-14-PLAN.md - Make the existing global scan language priority the authorized administrative default and freeze one effective metadata_locale in every accepted operation request.

**Wave 2** *(blocked on assigned prior dependency waves)*

- [x] 36-11-PLAN.md - Expose canonical bounded text-only Steam retrieval and additive typed provenance through existing enrichment/schema owners.
- [x] 36-13-PLAN.md - Fetch and normalize ScreenScraper console descriptions in explicit DE/FR/EN slots through the existing provider, preserving non-destructive merge and text-only work.

**Wave 3** *(blocked on assigned prior dependency waves)*

- [x] 36-02-PLAN.md - Extend the existing operation-wide retry owner with description-purpose selection, durable cooldown and a narrow checked text patch. Preserve the unidentified retry policy.

Purpose: Deliver the approved description-language correction through existing owners.
Output: Tested behavior and explicit task verification receipts.

- [x] 36-04-PLAN.md - Add a provenance-bearing typed resolution seam and generate backend contracts while preserving existing callers until their atomic migration.

**Wave 4** *(blocked on assigned prior dependency waves)*

- [x] 36-03-PLAN.md - Wire warm identified QUICK reuse and newly persisted IGDB-derived Steam IDs into the same bounded coordinator, for manual and scheduled operations.

Purpose: Deliver the approved description-language correction through existing owners.
Output: Tested behavior and explicit task verification receipts.

- [x] 36-08-PLAN.md - Translate approved source/fallback and Cancel editing wording for en_US, en_GB, bg_BG, cs_CZ, de_DE, es_ES.
- [x] 36-09-PLAN.md - Translate approved source/fallback and Cancel editing wording for fr_FR, hu_HU, it_IT, ja_JP, ko_KR, pl_PL.
- [x] 36-15-PLAN.md - Connect administrative interface-language selection to authorized global scan preference and remove stale browser metadata language as a manual scan override.
- [x] 36-16-PLAN.md - Propagate one captured language through console and PC search/confirmation and same-ID missing-description repair at existing interactive boundaries.

**Wave 5** *(blocked on assigned prior dependency waves)*

- [x] 36-10-PLAN.md - Translate approved source/fallback and Cancel editing wording for pt_BR, ro_RO, ru_RU, tr_TR, zh_CN, zh_TW.
- [x] 36-17-PLAN.md - Capture selected interface language for manual ROM matching search, choice and confirmation and verify durable localized results after reload.

**Wave 6** *(blocked on assigned prior dependency waves)*

- [x] 36-05-PLAN.md - Wire game and component overview surfaces to typed locale/source results after all18locale parity, keeping empty edit access and existing controls.

**Wave 7** *(blocked on assigned prior dependency waves)*

- [x] 36-12-PLAN.md - Protect exact-locale editor draft ownership and atomically finish caller migration by removing the transitional string/legacy seam.

**Wave 8** *(blocked on assigned prior dependency waves)*

- [x] 36-06-PLAN.md - Prove real description repair through authenticated HTTP/RQ and scheduled execution, plus revoked authority, in token-owned disposable MariaDB and PostgreSQL fixtures.

Purpose: Deliver the approved description-language correction through existing owners.
Output: Tested behavior and explicit task verification receipts.

**Wave 9** *(blocked on assigned prior dependency waves)*

- [x] 36-07-PLAN.md - Complete actual connected browser acceptance and frozen-source SQL/frontend/security/receipt validation. Produce reviewable evidence without automatic deployment.

Purpose: Deliver the approved description-language correction through existing owners.
Output: Tested behavior and explicit task verification receipts.

**Cross-cutting constraints:** PreferredDE/FRprovidertext precedesEnglishfallback whileallmanualstorage isprotected. Reuseexistingauthorizedglobalpriority,immutableoperationlocale,provider/merge/retry/fenceowners. CoveractualSteamPC/ScreenScraperROMfetch/persistence,manualsearch/confirmation/refreshandallscanpaths. Preservewarmreuse,18locales,andisolateddual-SQL/worker/browserproof. No livechanges/deploymentfromplanning.

### Phase 37: ZockArchive screenshot management UI redesign

**Goal:** Make screenshot upload reachable while browsing large collections and compact the existing screenshot management UI, preserving loaded data, multi-placement order, ownership, visibility, lightboxes and permissions through existing frontend handlers and APIs.
**Depends on:** Phase36, merged and user-accepted on 2026-10-23 at b58945bbffe472e65dba441cf9fc82e9c244348e.
**Requirements:** ZA-SHOT-01, ZA-SHOT-02, ZA-SHOT-03, ZA-SHOT-04, ZA-SHOT-05, ZA-SHOT-06, ZA-SHOT-07, ZA-SHOT-08, ZA-SHOT-09, ZA-SHOT-10, ZA-SHOT-11, ZA-SHOT-12.
**Status:** Complete:4/4 plans implemented; user accepted the observed Dev UAT scope on2026-10-24. Merged via PR6 at2a2789775c3cc645fa4a8a86efa277912035b78c after all GitHub checks passed, including16 backend shards. Final local frontend1,669/1,669 and38 assembled non-controller browser cases passed. Physical controller and separate production Portainer acceptance remain outside this accepted scope.
**Plans:**4 plans,8 tasks,3 waves

**Success Criteria:**

1. Upload remains reachable at the top and after long scrolling without duplicate upload logic or overlapping navigation.
2. Compact responsive cards expose truthful source, placement and permission-aware actions; multiple placements and ordering survive.
3. Provider, owner and community behavior remains faithful to current backend semantics, with no invented hide/delete or sort behavior.
4. Existing APIs, storage, permissions and other media surfaces remain intact; no backend or schema change is included.
5. Existing behavior tests, real-scroll browser checks, both themes and desktop/mobile evidence verify the redesign; architecture descriptions accompany it.

Plans:

**Wave1**

- [x] 37-01-PLAN.md: Existing action/upload owner and safe entity-bound completion.
- [x] 37-03-PLAN.md: All18 localized screenshot action and outcome contracts.

**Wave2 (depends on Wave1)**

- [x] 37-02-PLAN.md: Compact cards, sticky upload, scroll anchoring and architecture documentation.

**Wave3 (depends on Wave2)**

- [x] 37-04-PLAN.md: Isolated real-browser regressions, desktop/mobile captures and final frontend quality.

Cross-cutting constraints: Existing provider/personal/community ownership and placement order remain authoritative. One upload owner, no backend/schema/permission/storage change, all18 locales, existing design/input/scroll mechanisms and preserved local data.

### Phase 38: ZockArchive product and repository rebranding

**Goal:** Rebrand visible product identity and active repository/release/install references to ZockArchive and rename the same GitHub repository, preserving history, upstream attribution and installed storage/auth/API compatibility.
**Requirements**: ZA-BRAND-01, ZA-BRAND-02, ZA-BRAND-03, ZA-BRAND-04, ZA-BRAND-05, ZA-BRAND-06, ZA-BRAND-07, ZA-BRAND-08, ZA-BRAND-09, ZA-BRAND-10
**Depends on:** Phase 37
**Plans:** 9/9 plans complete
**Status:** Complete with accepted limitations (2026-10-26). Browser UAT passed; physical controller unavailable and installed-native limitation explicitly accepted. No broader milestone or production closure.

Plans:

- [x] 38-01-PLAN.md: Centralize browser identity, titles and real PWA outputs
- [x] 38-02-PLAN.md: Render shared text identity in active auth, navigation and release surfaces
- [x] 38-03-PLAN.md: Complete all eighteen localized product identities and remaining active copy
- [x] 38-04-PLAN.md: Update backend product metadata while preserving protocols and overrides
- [x] 38-05-PLAN.md: Rebrand desktop display and project metadata without renaming persisted identities
- [x] 38-06-PLAN.md: Update current operator documentation and product-owned release automation
- [x] 38-07-PLAN.md: Adapt exact repository guards and current naming/install verifiers
- [x] 38-08-PLAN.md: Prove compatible identity on owned browser, SQL and populated-install targets
- [x] 38-09-PLAN.md: Perform verified same-repository rename and deliver reviewed feature integration (source implemented; external acceptance recorded in ignored cutover/summary receipts)

### Phase 39: ZockArchive approved logo integration

**Goal:** Integrate the supplied approved ZockArchive wordmark and gamepad mark into relevant active product branding and favicon/PWA icon surfaces while preserving Phase 38 compatibility boundaries.
**Requirements**: TBD
**Depends on:** Phase 38
**Plans:** 1/1 plans complete
**Status:** Implementation complete, human UAT pending (2026-10-27). No deployment or Phase 38 compatibility change.

Plans:
- [x] 39-01-PLAN.md: Approved identity assets, blue-glass tokens, static login backdrop, UAT animation variants and frontend documentation.

### Phase 40: Unify PC media surfaces and complete Storybook coverage

**Goal:** Complete the already implemented PC game and DLC media unification by repairing the Storybook language ledger and recording focused, reproducible technical verification without altering persisted media, APIs, or unrelated surfaces.
**Requirements**: ZA-MEDIA-40-01, ZA-MEDIA-40-02, ZA-MEDIA-40-03
**Depends on:** Phase 39
**Status:** Implementation complete; Wave 15 targeted technical verification passed (2026-11-05). Human UAT remains pending before any full regression.
**Plans:** 14 plans

Plans:
- [x] 40-01-PLAN.md - Repair the Storybook language-ledger locations and verify the implemented PC media scope with focused frontend checks.
- [x] 40-02-PLAN.md - Repair deterministic-gate migration/API findings and verify the affected media implementation in dependency waves.
- [x] 40-03-PLAN.md - Resolve the three remaining isolated MariaDB test failures and record exact evidence.
- [x] 40-04-PLAN.md - Restore read-only committed PC fixtures to the disposable runner and repeat the exact MariaDB selection.
- [x] 40-05-PLAN.md - Restore Config authority after failed YAML serialization or atomic replacement and repeat CI shard 5.
- [x] 40-06-PLAN.md - Extract DLC-owned filesystem storage from the legacy resource handler.
- [x] 40-07-PLAN.md - Extract component-only response, ORM, and database mutation seams from legacy ROM modules.
- [x] 40-08-PLAN.md - Close reviewed media-composite, audio filtering, and localization gaps.
- [x] 40-09-PLAN.md - Render real background comparison states and localize media carousel closing.
- [x] 40-10-PLAN.md - Reuse accessible tab navigation to keep DLC media below the source-size limit.
- [x] 40-11-PLAN.md - Complete tab/panel semantics, universal input, and legacy subtab canonicalization.
- [x] 40-12-PLAN.md - Split the reusable tab keyboard-target resolver to restore the primitive source-size limit.
- [x] 40-13-PLAN.md - Document DLC-owned media boundaries and align main-game media navigation with the shared tab primitive.
- [x] 40-14-PLAN.md - Provide playable and downloadable component-owned DLC soundtrack tracks.

### Phase 41: ZA: Scan-Übersicht für große Bibliotheken

**Goal:** Make the v2 scan overview understandable and responsive for running and completed large library scans without loading the full result set into the browser.
**Requirements**: ZA-SCAN-41-01, ZA-SCAN-41-02, ZA-SCAN-41-03, ZA-SCAN-41-04, ZA-SCAN-41-05, ZA-SCAN-41-06
**Depends on:** Phase 40
**Plans:** 5/5 plans complete
**Status:** Implementation complete and technically verified on 2026-11-07. Human live UAT is pending; no deployment, push, merge, or live scan was performed.

**Success Criteria:**

1. A running scan clearly shows truthful progress and the current platform whenever the existing operation data supports it; a completed scan presents one compact, localized result summary with distinct scan-total and Windows file-inventory labels.
2. Unidentified games, errors, and other actionable outcomes are prominent, bounded to representative examples, and link to the complete filtered result set.
3. Results are closed by default, fetched only on demand in pages, and remain bounded after page changes; name search plus platform and outcome filters apply to the complete operation, not merely the current page.
4. The existing scan execution and settings workflows remain unchanged. Desktop and mobile controls remain accessible through mouse, touch, keyboard, and gamepad input.
5. Typecheck and production build pass, and agent browser inspection with synthetic running/completed 1,000-game fixtures confirms the progress, compact summary, remote search beyond page one, filtering, pagination, and mobile layout without preloading a mass list.

Plans:

**Wave 1**

- [x] 41-01-PLAN.md - Bounded, attempt-scoped operation snapshot and truthful current-platform projection.

**Wave 2**

- [x] 41-02-PLAN.md - URL-backed, one-page remote result queries.
- [x] 41-03-PLAN.md - Compact localized running and completed operation overview.

**Wave 3**

- [x] 41-04-PLAN.md - Closed responsive result explorer, filters, pagination, and localized copy.

**Wave 4**

- [x] 41-05-PLAN.md - Architecture documentation, typecheck, temporary production build, and synthetic browser inspection.

### Phase 42: Ähnliche Spiele ausserhalb der Bibliothek ein- oder ausblenden

**Goal:** Let each user decide whether the related-games section may include recommendations outside their accessible ZA library, while preserving provider order, bounded lookups, safe asynchronous resolution, and the existing local navigation behavior.
**Requirements**: ZA-RELATED-42-01, ZA-RELATED-42-02, ZA-RELATED-42-03, ZA-RELATED-42-04, ZA-RELATED-42-05, ZA-RELATED-42-06
**Depends on:** Phase 41
**Plans:** 6 plans

Plans:
- [ ] 42-01-PLAN.md - Account-authoritative persisted setting and existing settings switch.
- [ ] 42-02-PLAN.md - Async authorized Similar-games resolver with scoped cache and stale-result safety.
- [ ] 42-03-PLAN.md - Resolver integration from full provider list to overview/grid/card navigation.
- [ ] 42-04-PLAN.md - First file-exclusive settings locale batch.
- [ ] 42-07-PLAN.md - Second file-exclusive settings and ROM locale batch.
- [ ] 42-08-PLAN.md - Final ROM locale batch and parity/sort validation.
- [ ] 42-05-PLAN.md - Real-component Storybook compositions and catalogue registrations.
- [ ] 42-06-PLAN.md - Frontend architecture, allowed build/catalog checks, and desktop/mobile sight inspection.

### Phase 43: ZA: Beta-Release für unabhängige Portainer-Installation

**Goal:** Operators can prepare and locally prove an independent, image-based ZockArchive beta installation in Portainer without publishing, tagging, pushing, or touching permanent development resources.
**Requirements**: ZA-REL-43-01, ZA-REL-43-02, ZA-REL-43-03, ZA-REL-43-04, ZA-REL-43-05, ZA-REL-43-06, ZA-REL-43-07, ZA-REL-43-08
**Depends on:** Phase 42
**Success Criteria** (what must be TRUE):

1. A published prerelease named `v0.1.0-beta.1` would build linux/amd64 and linux/arm64 images, publish required GHCR tags `0.1.0-beta.1` and `beta`, never emit `latest`, and use Docker Hub only when both credentials exist.
2. The documented GHCR image contract is `ghcr.io/d1skanime/pc-game-download-portal`; ScreenScraper developer arguments come from GitHub Secrets and the embedded-image disclosure is documented without exposing their values.
3. An operator can deploy the image-only Portainer stack with ZA, MariaDB, and Valkey, required variables fail before partial startup, migrations and first-user setup use the established application entrypoint, and no Git checkout or manual database command is required.
4. The release stack preserves MariaDB, resources, and Valkey through named volumes, mounts operator configuration and assets as explicit writable bind paths, mounts the game library read-only, and describes safe update persistence.
5. Documentation distinguishes the retained Git-source stack from the release-image stack, describes the later human release sequence and limitations, and never presents this preparation as a published release.
6. Before human UAT, a locally built isolated amd64 image has typecheck/build evidence, an empty-database first install, migration/setup, sample-library browser inspection, and ZA-container recreation persistence evidence without tests, test additions, registry login, publishing, or permanent `pgdp-*` changes.
7. A separately ported temporary Portainer CE environment is prepared for human UAT with a secret-free handoff that records only the local tag, stack file, variable names, test-library path, and access route.

**Status:** Implementation and technical verification complete (7/7 must-haves). Human Portainer deployment UAT remains pending; no tag, release, registry publication, push, merge, or permanent deployment was performed.
**Plans:** 4 plans in 3 waves

Plans:
- [x] 43-01-PLAN.md - Harden prerelease tag validation, registry routing, and OCI beta metadata.
- [x] 43-02-PLAN.md - Add the independent image-only ZA, MariaDB, and Valkey Portainer release stack.
- [x] 43-03-PLAN.md - Document the release-image operator contract, persistence boundaries, and later release procedure.
- [x] 43-04-PLAN.md - Produce isolated local installation evidence and prepare temporary Portainer CE human UAT.

**Wave 1:** 43-01, 43-02
**Wave 2:** 43-03
**Wave 3:** 43-04

### Phase 44: ZA: Einrichtungsassistent – Ordner ausschließen und Plattformen suchen

**Goal:** Administrators can complete setup with every direct Games folder either mapped to a platform or explicitly excluded, while the existing picker supports accessible text search and the Docker init output consistently identifies ZockArchive.
**Requirements**: ZA-SETUP-44-01, ZA-SETUP-44-02, ZA-SETUP-44-03, ZA-SETUP-44-04, ZA-INIT-44-01
**Depends on:** Phase 43
**Success Criteria** (what must be TRUE):

1. A discovered direct Games subfolder has exactly one durable disposition, an active platform mapping or a root-relative explicit exclusion. An exclusion is visible after recovery, can be replaced by selecting a platform, does not mutate source content, and has no mapping-backed first or later scan command.
2. Setup may continue when every discovered folder is mapped or excluded, but continues to reject any unresolved folder.
3. The existing ZASelect-based platform picker exposes a visible case-insensitive text search, so `win` finds Windows, and keeps the visibly separated fixed `Nicht scannen` action above filtered platform results, including empty result sets, for pointer and keyboard activation.
4. The Docker init banner and all init log prefixes identify ZockArchive while the version output and startup control flow stay unchanged.
5. Before live UAT, validation consists only of static inspection, typecheck/build and truthful browser evidence when an isolated authentic environment is available. No new tests or test suite run is performed.

**Status:** Integrated on current banner baseline and technically re-verified. Human UAT is pending in a separate fresh setup instance.
**Plans:** 2 plans in 2 waves

Plans:
- [x] 44-01-PLAN.md - Inventory existing delivery, perform pre-UAT non-test verification, and record Phase 44 evidence.
- [x] 44-02-PLAN.md - Integrate the verified branch, re-run permitted gates, and retain a fresh untouched UAT setup.

**Wave 1:** 44-01
**Wave 2:** 44-02

### Phase 45: ZA Hotfix für Beta 4: Scan-Start mit sicherer UUID unter HTTP-LAN

**Goal:** Scan initiation and all scan-operation mutation paths generate secure,
API-compatible UUIDs when the page is served over a LAN HTTP origin where
`crypto.randomUUID` is unavailable.
**Requirements**: ZA-SCAN-45-01, ZA-SCAN-45-02, ZA-SCAN-45-03
**Depends on:** Phase 44
**Plans:** 1 plan

Plans:
- [x] `45-01-PLAN.md` - Secure UUID compatibility for scan workflow and HTTP LAN browser proof

### Phase 46: ZA Beta 5 NAS-UAT: Diagnose und Härtung der terminalen Owned-content-Prüfung bei langsamen oder abbrechenden Archiven, mit isolierter Reproduktion, verständlichen Fehlern und bestätigtem Schnellscan-Verhalten ohne NAS-Änderung

**Goal:** Diagnose and harden independently bounded archive-member and terminal
owned-content proof failures with disposable local reproduction, while keeping
incomplete evidence and unproven publication as explicit failures and proving
normal quick-scan behavior in the browser without NAS changes.
**Requirements**: ZA-SCAN-46-01, ZA-SCAN-46-02, ZA-SCAN-46-03, ZA-SCAN-46-04
**Depends on:** Phase 45
**Plans:** 1 plan

Plans:
- [ ] `46-01-PLAN.md` - Interrupt archive reads, calibrate and classify owned proofs, then document and browser-verify the safe scan outcome

### Phase 47: ZA: Game-Download-Ansicht bereinigen und vorhandenen PC-Downloader für PS3 nutzen

**Goal:** Keep the Game Download panel focused on transfer work and let eligible
PS3 folder games reuse the existing bounded, manifest-backed browser download
manager without exposing source paths or changing ISO/single-file behavior.
**Requirements**: ZA-DOWNLOAD-47-01, ZA-DOWNLOAD-47-02, ZA-DOWNLOAD-47-03,
ZA-DOWNLOAD-47-04, ZA-DOWNLOAD-47-05
**Depends on:** Phase 46
**Status:** Implementation and pre-UAT technical gates complete. Human Dev UAT
is pending; no browser inspection, deployment, test suite, merge, or push was
performed.
**Plans:** 5 plans in 4 waves

Plans:
- [x] `47-01-PLAN.md` - Persist a neutral, complete-inventory folder group for PS3 scans.
- [x] `47-02-PLAN.md` - Expose the safe capability and server-resolved whole-folder manifests.
- [x] `47-03-PLAN.md` - Reuse the existing v2 queue and remove misplaced Game Download actions.
- [x] `47-04-PLAN.md` - Add isolated fixture evidence and update the architecture documentation.
- [x] `47-05-PLAN.md` - Run the permitted pre-UAT technical gates and prepare human UAT.

**Wave 1:** 47-01
**Wave 2:** 47-02
**Wave 3:** 47-03, 47-04
**Wave 4:** 47-05

### Phase 48: ZA: Technische Beschreibungshinweise entfernen und gemeinsamen Downloader ab 4 GB plattformübergreifend erweitern

**Goal:** Remove automatic technical description provenance from normal game-detail surfaces without changing their selected description or fallback behavior. Extend the existing safe shared browser downloader to authorized games on every platform when the authoritative known size is at least 4,000,000,000 bytes, while retaining ordinary smaller downloads and all current permission, inventory, manifest, progress, cancellation, and browser-fallback safeguards.
**Requirements**: UI-48-01, UI-48-02, DL-48-01, DL-48-02, DL-48-03, SAFE-48-01, DOC-48-01
**Depends on:** Phase 47
**Success Criteria**:

1. Normal game and PC-DLC detail views retain German, fallback-language, and empty-description content without any automatic technical language, provider, or fallback notice; explicit metadata editing retains its provenance and operational states.
2. An authorized known single-file or complete folder inventory at 4,000,000,000 bytes or more uses the existing shared Game Download flow regardless of platform, while smaller or unknown-size games retain their established ordinary path.
3. The server enforces the threshold and existing visibility, inventory completeness, stale-source, and storage-policy checks even when the manifest endpoint is called directly.
4. Existing PC and PS3 Game Download, small-ROM direct download, Patcher, queue progress, cancellation, retry, and browser fallback remain available.
5. The affected frontend and backend architecture documentation identifies the normal-view description boundary and platform-neutral known-size eligibility; typecheck, scoped lint, and production build pass before human UAT.

**Plans:** 3/3 plans complete

Plans:
- [ ] `48-01-PLAN.md` - Remove normal-view technical description notices and update frontend architecture documentation.
- [ ] `48-02-PLAN.md` - Generalize exact known-size shared-download eligibility and preserve manifest safety boundaries.
- [ ] `48-03-PLAN.md` - Consume the generated capability in the existing v2 downloader and prepare technical/UAT handoff.

**Wave 1:** 48-01, 48-02
**Wave 2:** 48-03

### Phase 49: ZA: Beta14-Upgrade ohne Downloadinventur reparieren

**Goal:** Safely restore the existing shared Game Download lifecycle for eligible Beta14-upgraded libraries that retain ordinary `RomFile` records but lack the later verified FOLDER inventory, without a rescan, storage bypass, new downloader, or detail-read mutation.
**Requirements**: UPG-49-01, UPG-49-02, UPG-49-03, SAFE-49-01, DOC-49-01
**Depends on:** Phase 48
**Plans:** 3 plans in 3 waves

**Requirement mapping:** UPG-49-01 restores a reachable preparable legacy
folder flow; UPG-49-02 preserves threshold and ordinary-download boundaries;
UPG-49-03 preserves the existing dialog, queue, transfer, retry, cancellation,
and fallback lifecycle after preparation. SAFE-49-01 preserves authorization,
mapping, path, and source-integrity failure boundaries. DOC-49-01 documents
the backend and frontend lifecycle and human UAT path.

Plans:
- [ ] `49-01-PLAN.md` - Reproduce the exact release upgrade condition in a disposable no-FOLDER fixture.
- [ ] `49-02-PLAN.md` - Add safe preparable state and mapping-bound authorized inventory preparation to the shared manifest lifecycle.
- [ ] `49-03-PLAN.md` - Reuse the existing v2 downloader surface, document the lifecycle, and prepare the non-browser UAT handoff.

**Wave 1:** 49-01
**Wave 2:** 49-02
**Wave 3:** 49-03

### Phase 50: ZA: Gemeinsame PC-Dateiauswahl für große Spiele korrekt wiederverwenden

**Goal:** Reuse the existing PC member-selection, manifest, and browser queue contract for every verified eligible shared FOLDER inventory, including upgraded console folders, while retaining the inclusive 4 GB game-total gate, safe bounded selection transport, and ordinary small direct downloads.
**Requirements**: SEL-50-01, SEL-50-02, SEL-50-03, UPG-50-01, SAFE-50-01, DOC-50-01
**Depends on:** Phase 49
**Plans:** 4 plans

Plans:
- [ ] `50-01-PLAN.md` - Reproduce the accepted Beta15 selection bypass and inventory/API limits in isolated fixtures.
- [ ] `50-02-PLAN.md` - Bind verified neutral FOLDER members to the bounded shared manifest-selection contract.
- [ ] `50-03-PLAN.md` - Render neutral verified members through the existing dialog and queue without a parallel downloader.
- [ ] `50-04-PLAN.md` - Update architecture documentation and produce permitted technical handoff evidence.

**Wave 1:** 50-01
**Wave 2:** 50-02
**Wave 3:** 50-03
**Wave 4:** 50-04

### Phase 51: ZA: Medien bei bestehender Zuordnung nachladen und bewusste Löschungen erhalten

**Goal:** On an explicit same-provider reassignment or media refresh, reconcile the current provider catalog additively so missing and newly offered provider media is imported while durable explicit deletions and all manual media choices remain authoritative.
**Requirements**: MEDIA-51-01, MEDIA-51-02, MEDIA-51-03, MEDIA-51-04, MEDIA-51-05, DOC-51-01
**Depends on:** Phase 50
**Plans:** 4 plans

Plans:
- [x] 51-01-PLAN.md — Reproduce the legacy path and repair shared additive provider-media reconciliation.
- [x] 51-02-PLAN.md — Wire same-ID assignment and truthful refresh outcomes through protected endpoints.
- [x] 51-03-PLAN.md — Await the existing v2 refresh call and preserve retryable failure feedback.
- [x] 51-04-PLAN.md — Capture isolated evidence, update architecture documentation and prepare UAT quality gates.

### Phase 52: ZA: Scan-UX, Serienkennungen, sauberer Neuimport, Zuordnung, Firefox-Download und Markenplatzhalter

**Goal:** Make scanning and catalog recovery understandable and reliable: show a legible responsive scan configuration, recognize PS3 serial-suffixed titles, support clean exclusion-aware catalog removal and fresh reimport, recover valid manual matches from stale versions, preserve selected PS3/PC folder structure for standard browser downloads, and replace active generic cover art with stable ZockArchive brand placeholders.
**Requirements**: SCAN-UX-52, SERIAL-52, CATALOG-52, MATCH-52, DOWNLOAD-52, PLACEHOLDER-52
**Depends on:** Phase 51
**Plans:** 8/8 plans complete

Plans:
- [x] 52-01-PLAN.md — Make scan configuration readable, responsive, and localized.
- [x] 52-02-PLAN.md — Add platform-gated Sony serial title preparation for PS3 matching.
- [x] 52-03-PLAN.md — Commit exact exclusion-aware catalog removal and safe reimport cleanup.
- [x] 52-04-PLAN.md — Bind the catalog-removal response to the v2 destructive confirmation.
- [x] 52-05-PLAN.md — Classify safe stale-version manual-match recovery at the API boundary.
- [x] 52-06-PLAN.md — Preserve manual-match selections during one safe stale-version retry.
- [x] 52-07-PLAN.md — Deliver standard folder selections as authorized path-preserving ZIPs.
- [x] 52-08-PLAN.md — Wire browser delivery, branded placeholders, architecture notes, and UAT evidence.

### Phase 53: ZA: Large-file decomposition without behavior changes

**Goal:** Decompose the four named oversized production modules along coherent
responsibility boundaries without changing behavior, public contracts, storage
policy, or v2 presentation.
**Requirements**: DEC-53-01, DEC-53-02, DEC-53-03, DEC-53-04, DEC-53-05, DOC-53-01, VERIFY-53-01
**Depends on:** Phase 52
**Plans:** 7 plans in 4 waves

Plans:
- [x] `53-01-PLAN.md` - Archive compatibility facade and format-specific helpers.
- [x] `53-02-PLAN.md` - ROM scan/category boundary without import cycles.
- [x] `53-03-PLAN.md` - ROM manifest and PC-source operation boundary.
- [x] `53-04-PLAN.md` - Private ZAComboboxField state and presentation split.
- [x] `53-05-PLAN.md` - Typed ZATable state composable split.
- [x] `53-06-PLAN.md` - Architecture documentation and permitted static gates.
- [x] `53-07-PLAN.md` - Independent final review, remediation and re-review gate.

**Wave 1:** 53-01, 53-02, 53-04, 53-05
**Wave 2:** 53-03
**Wave 3:** 53-06
**Wave 4:** 53-07

### Phase 54: ZA: UAT-expanded large production module decomposition

**Goal:** Decompose the 20-file expanded UAT inventory by coherent responsibility without changing behavior; record any remaining work as a follow-on.
**Requirements**: REFAC-54
**Depends on:** Phase 53
**Plans:** 54-01 (ROM model package fully split; roms_handler.py 2/3 mixin extractions done), 54-03 (TGDB/Hasheous) complete. 54-02, 54-04, 54-05, 54-06, and the remaining roms_handler.py/scan_handler.py extractions are follow-on work, recorded in Phase 54 verification.

Plans:
- [x] `54-01-PLAN.md` - ROM aggregate package split (Task 3, done for real this pass) and two of three `roms_handler.py` mixin extractions (`roms_media.py`, `roms_components.py`; Task 1). Catalog-query extraction (Task 1 remainder) and scan_handler.py (Task 2) are not done.
- [x] `54-03-PLAN.md` - TGDB and Hasheous platform-data extraction.
- [ ] `54-02-PLAN.md` - IGDB adapter decomposition. Not started.
- [ ] `54-04-PLAN.md` - IGDB/MobyGames/ScreenScraper handlers and ConfigManager. Not started.
- [ ] `54-05-PLAN.md` - ROM API router and response schema. Not started.
- [ ] `54-06-PLAN.md` - Storage/feeds/legacy-migration handler. Not started.
- [ ] Follow-on: roms_handler.py catalog-query/filter extraction (~1200 of 3231 remaining lines), scan_handler.py, and the four frontend files from the expanded UAT inventory (no plan authored yet).

### Phase 55: ZA: Wiederholte Katalogentfernung, Medienbereinigung und Katalog-Dubletten sicher reparieren

**Goal:** Make repeated catalog removal safe across reconnect generations, establish evidence that the existing scan identity lifecycle does not create catalog duplicates when a single mapped source is renamed or rescanned, and stream standard folder-download ZIPs without materializing full archives on the server.
**Requirements**: CLEANUP-55, SCAN-IDENTITY-55, STREAM-ZIP-55, DOWNLOAD-UX-55, DOC-55, VERIFY-55
**Depends on:** Phase 52, Phase 54
**Plans:** 7/7 plans complete

Plans:
- [x] `55-01-PLAN.md` - Record lifecycle evidence, invariants, and the bounded generation-key design.
- [x] `55-02-PLAN.md` - Make cleanup intent deduplication generation-aware without changing cleanup ownership or fencing.
- [x] `55-03-PLAN.md` - Update architecture documentation and perform permitted static verification for the repaired lifecycle.
- [x] `55-04-PLAN.md` - Record the manifest-cache delivery evidence and bounded streaming ZIP design.
- [x] `55-05-PLAN.md` - Stream authorized manifest ZIP64 attachments without cache materialization.
- [x] `55-06-PLAN.md` - Preserve streaming behavior through the proxy and correct standard-download guidance.
- [x] `55-07-PLAN.md` - Update architecture evidence and run only permitted pre-UAT static verification.

**Wave 1:** 55-01
**Wave 2:** 55-02
**Wave 3:** 55-03
**Wave 4:** 55-04
**Wave 5:** 55-05
**Wave 6:** 55-06
**Wave 7:** 55-07

### Phase 56: ZA: Fortsetzbare ZIP-Downloads ohne Vollarchiv-Cache

**Goal:** Extend the existing immutable manifest and standard browser ZIP delivery path with a deterministic, range-addressable ZIP/ZIP64 representation, so interrupted downloads can safely resume without materializing a whole archive or replaying its prefix. Preserve existing downloader selection and the inclusive large-game eligibility gate, and keep browser behavior claims limited to evidence actually obtained.
**Requirements**: D-01, D-02, D-03, D-04, D-05, D-06, D-07, D-08, D-09, D-10, D-11, D-12
**Depends on:** Phase 55
**Success Criteria** (what must be TRUE):

1. The standard attachment can represent one immutable selected manifest as a deterministic, uncompressed ZIP/ZIP64 with a strong representation validator and known length, without storing a whole ZIP or replaying bytes before a requested range.
2. An authenticated range request handles `Range` and `If-Range` safely, gives controlled 200, 206, 412 and 416 outcomes, and never joins bytes from changed, expired, revoked, hidden or foreign source revisions.
3. The current enhanced folder downloader and inclusive 4 GB shared-folder eligibility behavior remain unchanged; unsupported browsers continue to receive a normal ZIP attachment rather than automatic folder output.
4. Isolated synthetic technical evidence covers a nested PS3 fixture with a non-zero-content member over 4 GB, offset resume past 4 GB, layout/extraction hashes, resource bounds, changed/expired/concurrent source outcomes and no server-side archive cache. Browser results remain pending until real human UAT.

**Plans:** 7/8 plans executed

Plans:
- [ ] `56-01-PLAN.md` - Resolve deterministic ZIP64 feasibility and representation contract
- [ ] `56-02-PLAN.md` - Build deterministic ZIP64 layout and interval streaming primitives
- [ ] `56-03-PLAN.md` - Persist manifest-bound representation evidence and lifecycle binding
- [ ] `56-04-PLAN.md` - Extend the existing attachment endpoint with strict HTTP ranges
- [ ] `56-05-PLAN.md` - Produce isolated technical evidence and update architecture documentation
- [ ] `56-06-PLAN.md` - Prepare separate end-of-phase Firefox and Chromium human UAT
- [ ] `56-07-PLAN.md` - Verify mutable local/NAS source chunks, bound descriptors and isolate blocking I/O
- [ ] `56-08-PLAN.md` - Replace historical receipts with fresh post-change isolated runtime evidence

### Phase 57: ZA: PS3 Title-ID identification, scanner reconciliation and shared download eligibility

**Goal:** Prefer validated PS3 Title-ID evidence and exact ScreenScraper serial matching without merging catalog identities; use an attributable local GameDB-PS3 index; correctly group proven Dreamcast multi-disc releases; and make the existing shared download flow available for complete inventories above the existing size boundary or with more than twenty downloadable files.
**Requirements**: PS3-57, SCAN-57, DISC-57, FILES-57, DL-57, UX-57, DOC-57
**Depends on:** Phase 56
**Plans:** 8 plans in 5 waves

Plans:
- [x] `57-01-PLAN.md` - PS3 Title-ID normalization and exact ScreenScraper matching.
- [x] `57-02-PLAN.md` - Conservative scanner reconciliation and provider/license documentation.
- [x] `57-03-PLAN.md` - Complete-inventory size-or-member-count eligibility.
- [x] `57-04-PLAN.md` - Truthful aggregate ZIP preparation and handoff UI plus static gates.
- [x] `57-05-PLAN.md` - PARAM.SFO Title-ID evidence and attributable GameDB-PS3 index lifecycle.
- [x] `57-06-PLAN.md` - Deterministic Dreamcast multi-disc grouping through existing scan and component ownership.
- [x] `57-07-PLAN.md` - Non-redundant files view and human-readable root navigation.
- [x] `57-08-PLAN.md` - Cross-feature documentation, static verification, and UAT guide.

**Wave 1:** 57-01, 57-02, 57-03
**Wave 2:** 57-04
**Wave 3:** 57-05
**Wave 4:** 57-06, 57-07
**Wave 5:** 57-08

### Phase 58: ZA: PS3-Scanabbrüche und doppelte Katalogeinträge nach Umbenennen beheben

**Goal:** A mapped PS3 scan safely treats an absent optional PARAM.SFO as no evidence, and a uniquely proven directory rename retains one catalog identity without merging ambiguous entries.
**Requirements**: SCAN-01, SCAN-02, SCAN-06, SAFE-06, CAT-02
**Depends on:** Phase 57
**Plans:** 4/4 plans complete

Plans:
- [ ] `58-01-PLAN.md` - Repair the bounded, typed optional PS3 PARAM.SFO read.
- [ ] `58-02-PLAN.md` - Persist root-scoped descriptor identity needed to prove future directory renames.
- [ ] `58-03-PLAN.md` - Rebind only unique recorded directory identity and preserve variant/history projection.
- [ ] `58-04-PLAN.md` - Document contracts and run constrained Dev/UAT verification.

### Phase 59: ZA: Artwork-Übernahme und veraltete Plattform im Scanner

**Goal:** Operators can select only current mapping-backed scan targets, while normal scans preserve role-correct provider media and games retain managed logo candidates with one optional active detail-header logo.
**Requirements**: SCAN-59-01, MEDIA-59-01, MEDIA-59-02, MEDIA-59-03, LOGO-59-01, LOGO-59-02, LOGO-59-03, TEST-59-01, DOC-59-01
**Depends on:** Phase 58
**Success Criteria** (what must be TRUE):

1. A corrected mapping is reflected after reload/refresh across API, store and Scan without a name-specific CPS3 rule, while a valid mapped zero-ROM CPS3 remains selectable.
2. Normal scan preserves IGDB artwork separately from screenshots, and all approved provider roles use the existing owned-media, provenance, rights and suppression lifecycle without overwriting user choices.
3. A game can retain multiple uploaded or provider logo candidates, with exactly zero or one active logo chosen atomically; suppression, permissions and transparency remain preserved.
4. Only an active logo replaces the visible GameDetail header title; removing or clearing it restores an accessible textual fallback, and logos are never offered as artwork, screenshot or background placements.
5. The four approved existing scanner test mocks use the canonical extracted seam with unchanged assertions; before human UAT no new tests or suite runs are claimed.
6. Backend/frontend architecture documentation, existing Storybook media states and concise Dev-UAT instructions describe the implemented ownership, provenance and accessibility contracts.

**Plans:** 8/8 plans complete

Plans:
- [ ] `59-01-PLAN.md` - Verify provider API, role and licence boundaries and document the shared lifecycle.
- [ ] `59-02-PLAN.md` - Make backend scanner platform projection mapping-aware.
- [ ] `59-03-PLAN.md` - Refresh the platform cache and Scan selector after mapping changes.
- [ ] `59-04-PLAN.md` - Add owned logo candidates and atomic nullable active-logo API contract.
- [ ] `59-05-PLAN.md` - Retain role-correct IGDB artwork through normal scan reconciliation.
- [ ] `59-06-PLAN.md` - Add only officially supported provider roles to shared reconciliation.
- [ ] `59-07-PLAN.md` - Extend v2 media management and render the active detail-header logo.
- [ ] `59-08-PLAN.md` - Repair four existing mocks, document contracts and hand off to Dev-UAT.

### Phase 60: ZA: Provider-Medien vollständig und einzeln verifizieren

**Goal:** Explicit provider refreshes discover role-correct new media without discarding retained or user-managed choices, and each provider's actual capability/evidence boundary is documented separately.
**Requirements**: PMEDIA-60-01, PMEDIA-60-02, PMEDIA-60-03, PMEDIA-60-04, PMEDIA-60-05, DOC-60-01, UAT-60-01
**Depends on:** Phase 59
**Success Criteria** (what must be TRUE):

1. A selected eligible provider is consulted during explicit media refresh even when it has retained inventory; identity-confirmed returned media is additive, while empty, unconfirmed, unavailable, or failed results preserve retained data and isolate the affected origin.
2. ScreenScraper fanart/wheel roles and LaunchBox Fanart - Background/Clear Logo use the existing owned-media lifecycle with provenance, suppression, uploads, placements and active-logo invariants intact.
3. Libretro Named Snaps, Named Titles, and Named Logos follow distinct screenshot, title-screen, and logo lifecycles. Enabled matched title screens reach the existing dedicated title-screen persistence path and never enter screenshot, artwork, background, or logo candidates.
4. Provider identity-and-role suppression remains durable; refresh never replaces user uploads, active cover/background selections, or the one-or-none active logo.
5. Documentation lists IGDB, Steam, SteamGridDB, ScreenScraper, LaunchBox, MobyGames, RetroAchievements, Flashpoint, HowLongToBeat, Hasheous, Playmatch, ES-DE, Libretro, and TGDB with roles, source/configuration, evidence class, and limitations. It separates ScreenScraper infrastructure health from authenticated access and LaunchBox bulk/index/CDN evidence from live HTML.
6. Existing focused fixture tests, scoped type/lint/build evidence, independent review, and human browser UAT are recorded truthfully. No new pre-UAT tests, suite, browser automation, live provider request, deployment, production/NAS/Team4s access, merge, push, or release occurs.

**Plans:** 4 plans

Plans:
- [x] `60-01-PLAN.md` - Route Libretro title-screen metadata through the existing scan publication lifecycle without role conflation.
- [x] `60-02-PLAN.md` - Audit and complete explicit per-origin refresh and role projection invariants.
- [x] `60-03-PLAN.md` - Document the complete provider matrix and architecture boundaries after implementation.
- [x] `60-04-PLAN.md` - Run allowed focused technical evidence, independent review, and hand off blocking human UAT.

### Phase 61: ZA: Zufallsquote, Logos-Reiter, Provider-Loeschung und PS3-Serienabfrage

**Goal:** Provider-media refreshes admit a reproducible random role-wide sample without discarding protected owned media, operators manage logos in a dedicated role-correct tab and delete permitted provider artwork through the existing lifecycle, while the existing PS3 serial fallback guard is statically audited and preserved.
**Requirements**: CONTEXT-61 (locked Phase 61 decisions)
**Depends on:** Phase 60
**Success Criteria** (what must be TRUE):

1. Provider-owned adoption is role-local, reproducible for a refresh, sampled from the complete valid cross-provider role population, bounded to ten before download, and does not let an invalid or oversized role discard another valid role.
2. Retained inventories, uploads, active cover/background/logo selections, placements, suppression, version fencing and historic over-cap rows remain authoritative; historic excess is never bulk-deleted.
3. Logos are a dedicated MediaTab peer with multiple candidates and zero-or-one active selection, never artwork/background/overview placement; provider artwork deletion reuses the protected owned-media lifecycle.
4. The existing `tried_ps3_serial` handoff is preserved as a one-exact-probe local guard, with hash/name fallback intact and no PS3 refactor.
5. Documentation, independent review, only typecheck/lint/build evidence, and Root UAT handoff are truthful; tests, Storybook, browser, provider, database and container work need explicit post-UAT authorization.

**Plans:** 4 plans in 3 waves

Plans:
- [x] `61-00-PLAN.md` - Independent pre-implementation review gate.
- [x] `61-01-PLAN.md` - Backend role-wide provider-media admission and retention policy.
- [x] `61-02-PLAN.md` - Dedicated Logos subtab and existing provider-artwork deletion reuse.
- [x] `61-03-PLAN.md` - Static PS3 audit, allowed technical evidence, and Root UAT handoff.

**Wave 1:** 61-00
**Wave 2:** 61-01, 61-02
**Wave 3:** 61-03

### Phase 62: ZA: Heroes, kontrollierter Medienimport und LaunchBox-Zuordnung

**Goal:** Operators manage Heroes as a first-class, animated-capable owned-media role while automatic imports remain quota-bounded and provenance-safe, and provider associations, including LaunchBox, never retain unsafe matches.
**Requirements**: CONTEXT-62
**Depends on:** Phase 61
**Plans:** 8 plans in 6 waves

Plans:
- [x] `62-00-PLAN.md` - Independently review the role, admission, association, and UI boundaries before product work.
- [x] `62-01-PLAN.md` - Add the durable Hero role, regenerated OpenAPI contract, safe selected reference, and downgrade-safe evidence-backed legacy migration.
- [x] `62-02-PLAN.md` - Extend shared provider discovery and bounded admission to all five roles, with server-authoritative refresh outcomes.
- [x] `62-03-PLAN.md` - Project LaunchBox media completely and make association and unlink conservative.
- [x] `62-04-PLAN.md` - Deliver the v2 Hero management subtab against the generated contract and independent, accessible header banner.
- [x] `62-05-PLAN.md` - Render authoritative media refresh outcomes with locale coverage, and assess manual behavior read-only.
- [x] `62-06-PLAN.md` - Update architecture documentation, record allowed evidence, and hand off UAT.
- [x] `62-07-PLAN.md` - Regenerate and bridge the backend-owned media refresh outcome contract into existing frontend transports.

**Wave 1:** 62-00
**Wave 2:** 62-01
**Wave 3:** 62-02, 62-04
**Wave 4:** 62-03, 62-07
**Wave 5:** 62-05
**Wave 6:** 62-06

### Phase 63: ZA Abschlusslücken vor Version 1.0 gezielt schließen

**Goal:** Produce a human-reviewable release candidate by proving the bounded
image lifecycle, addressing the existing manual-viewer/action findings where
local evidence warrants it, assessing historical skips, and documenting the
actual release operating procedure without publishing anything.
**Requirements**: D-63-01, D-63-02, D-63-03, D-63-04
**Depends on:** Phase 62
**Success Criteria** (what must be TRUE):

1. D-63-01: Exact Beta25 full/slim lifecycle evidence differentiates image
   build availability from runtime proof and uses only isolated disposable
   resources for installation, upgrade, backup, and restore.
2. D-63-02: Each of the ten named historical skips has an accurate reason,
   replacement coverage where available, and release relevance without
   reviving obsolete expectations or adding pre-UAT tests.
3. D-63-03: The existing v2 manual path uses one viewer pipeline, communicates
   local download versus server source refresh accessibly, and changes viewer
   lifecycle only when a local fixture proves the need.
4. D-63-04: Release and closeout documentation reflects demonstrated facts,
   accepted limits, outstanding evidence, and human-only release authority.

**Plans:** 7/7 plans complete, human UAT pending

Plans:
- [x] `63-00-PLAN.md` - Independent plan review and validation contract
- [x] `63-01-PLAN.md` - Isolated image lifecycle harness and backup/restore evidence
- [x] `63-02-PLAN.md` - Exact Beta25 full/slim runtime evidence
- [x] `63-03-PLAN.md` - Historical skip assessment
- [x] `63-04-PLAN.md` - Bounded manual viewer and action semantics
- [x] `63-05-PLAN.md` - Release documentation, closeout matrix, and UAT guide
- [x] `63-06-PLAN.md` - Independent change review and restricted static verification

### Phase 64: ZA: SteamGridDB gezielt zuordnen und LaunchBox-Banner als Heldenbilder übernehmen

**Goal:** Let operators deliberately find and associate SteamGridDB matches independently, while mapping real LaunchBox Banner assets as optional Hero candidates through the existing protected provider-media lifecycle.
**Requirements**: SGDB-MATCH-64, LAUNCHBOX-HERO-64, MEDIA-RETENTION-64, DEMONS-SOULS-64, DOC-64, VERIFY-64
**Depends on:** Phase 63
**Plans:** 4/4 plans complete

Plans:
- [x] `64-01-PLAN.md` - Establish independent SteamGridDB match discovery and selection contracts.
- [x] `64-02-PLAN.md` - Add SteamGridDB filter and exact association preservation to the match dialog.
- [x] `64-03-PLAN.md` - Project LaunchBox Banners to optional Hero candidates and update architecture documentation.
- [x] `64-04-PLAN.md` - Run permitted static validation and prepare UAT handoff.

**Wave 1:** 64-01
**Wave 2:** 64-02, 64-03
**Wave 3:** 64-04

### Phase 65: ZA: Analyse der Fehlzuordnungen beim Crawlen (nur Analyse, kein Umbau)

**Goal:** Establish a measured, reproducible basis for improving crawler metadata
matching, using current source code and read-only permanent development-stack
data, without changing product behavior or durable data.
**Requirements**: MATCH-INVENTORY-65, MATCH-MEASURE-65, MATCH-CAUSES-65,
MATCH-CROSS-ID-65, MATCH-OPTIONS-65, MATCH-REPORT-65
**Depends on:** Phase 64
**Success Criteria** (what must be TRUE):

1. A German report inventories all current name-to-game decisions with source
   locations, scoring or exact-match rules, thresholds, and ambiguity behavior.
2. Read-only development-stack evidence quantifies observable missing and wrong
   associations, explains how manual corrections were identified, and assigns
   every observed case to a defined cause category or an explicit limitation.
3. The report measures possible cross-provider ID corroboration, documents
   current consumption, compares RapidFuzz to current matching on a local
   sample, and ranks the three requested follow-up approaches with a scoped,
   non-implementation proposal.

**Plans:** 2/2 plans complete

Plans:
- [x] `65-01-PLAN.md` - Read-only source, schema, and development-stack evidence inventory
- [x] `65-02-PLAN.md` - German mismatch analysis report, recommendation, and technical verification

**Wave 1:** 65-01
**Wave 2:** 65-02

### Phase 66: ZA: Heldenbild auf der Spielseite, Fokus und Kopf neu anordnen

**Goal:** Preserve each owned Hero artwork's composition with a durable per-medium focus point, while restoring a readable, responsive Game Details head with the cover/support rail on the left and tabs/content on the right.
**Requirements**: CONTEXT-66
**Depends on:** Phase 65
**Plans:** 5 plans in 4 waves

Plans:
- [x] `66-01-PLAN.md` - Add the per-owned-Hero focus persistence, protected versioned API, generated contract, and transport bridge.
- [x] `66-02-PLAN.md` - Deliver the permission-gated per-Hero focus editor and localized copy.
- [x] `66-03-PLAN.md` - Replace the cropped fixed Hero with a measured focus-aware image/WebM stage.
- [x] `66-04-PLAN.md` - Recompose desktop/mobile Game Details into aligned rails and remove competing visual layers.
- [x] `66-05-PLAN.md` - Update architecture/UAT documentation and run only permitted static verification.

**Wave 1:** 66-01
**Wave 2:** 66-02, 66-03
**Wave 3:** 66-04
**Wave 4:** 66-05

### Phase 67: ZA: Spielkopf auf Tablet und Mobil, Reiterzeile und Navigation bei Breitbild

**Goal:** Make the v2 Game Details head match the approved responsive design across desktop, tablet, and mobile, including non-clipping tabs/neighbour navigation and the shared wide-screen navigation frame.
**Requirements**: CONTEXT-67
**Depends on:** Phase 66
**Plans:** 5/5 plans complete, human UAT pending

Plans:
- [x] `67-01-PLAN.md` - Central responsive vocabulary and semantic detail-frame tokens
- [x] `67-02-PLAN.md` - Shared centered AppNav frame for every v2 route
- [x] `67-03-PLAN.md` - Reachable tab rail and breakpoint-mounted neighbour controls
- [x] `67-04-PLAN.md` - Local Game Details scale, responsive head, and focused wide Hero
- [x] `67-05-PLAN.md` - Fixed logo/cover frames, architecture documentation, and UAT handoff

**Wave 1:** 67-01
**Wave 2:** 67-02, 67-03, 67-04
**Wave 3:** 67-05

### Phase 68: ZA: Weiche Hero-Seitenübergänge auf Breitbild wiederherstellen

**Goal:** Restore the approved soft horizontal Hero edge transitions when an intrinsic contained Hero is narrower than the height-qualified wide content frame, without changing media selection, cropping, focus behavior, or the established header composition.
**Requirements**: HTRANS-01, HTRANS-02, HTRANS-03
**Depends on:** Phase 67
**Plans:** 1/1 plans complete

Plans:
- [x] `68-01-PLAN.md` - Bind the side fade to the intrinsic visible Hero frame while retaining the qualified wide composition frame.

### Phase 69: ZA: Lernende Spielzuordnung aus manuellen Korrekturen

**Goal:** Complete the reviewed manual learning lifecycle and its compact settings UI after the required endpoint and database decomposition.
**Requirements**: learned corrections, A-to-B evidence, retraction, transparent settings links, original source-context protection
**Depends on:** Phase 71
**Plans:** Existing implementation plus final integration

Plans:
- [ ] Human UAT: fresh retained synthetic environment on port 3314; original
  source context, evidence explanation and stable multi-candidate fixture are
  implemented, but human acceptance remains open

### Phase 72: ZA: Lernwissen sicher in Schnellscan und Identifikation anwenden

**Goal:** Consume proven manual-learning knowledge during scan/identification without learning from automatic results or overriding manual IDs.
**Requirements**: platform-scoped exact reuse, conservative unseen-variant suggestions/open outcomes, protected serial/sequel/edition/region context, bounded candidates for large libraries, isolated scan UAT
**Depends on:** Phase 69
**Plans:** 5 plans executed — pre-UAT ready

- [ ] Human UAT: retained isolated scanner-learning environment on port 3314;
  technical gates and synthetic scale evidence pass, but human acceptance and
  post-acceptance tests remain open.

The human explicitly deferred this scanner integration on 2026-12-11. Its plan
must cover provider limits/media quotas, no mass reassignment, deterministic
isolated scan evidence, and the 100,000-entry bounded-index design before any
implementation starts.

### Phase 70: ZA: ROM-Endpunkt fachlich zerlegen für Lern-Lifecycle

**Goal:** Deliver a separately versioned, multilingual local metadata-catalog layer with safe curation, import/export, conservative existing-game links and resolved provenance, without creating personal games or publishing data.
**Requirements**: CATALOG-81, IMPORT-81, RESOLUTION-81, CURATION-81, UAT-81
**Depends on:** Phase 68
**Plans:** 1 plan

Plans:
- [ ] TBD (run /gsd-plan-phase 70 to break down)

### Phase 71: ZA: ROM-Datenbank-Handler fachlich zerlegen für Lern-Lifecycle

**Goal:** An independent, locally importable and safely curated metadata
catalog can enrich existing inventory without exporting or overwriting private
library data.
**Requirements**: CAT-01, CAT-02, CAT-03, CAT-04, CAT-05, CAT-06
**Depends on:** Phase 70
**Plans:** 1 plan

Plans:
- [ ] TBD (run /gsd-plan-phase 71 to break down)

### Phase 73: ZA: Übersicht-Metadaten nach freigegebenem Entwurf klar gruppieren

**Goal:** Reorganize only the existing Game Details Overview metadata into the approved clear, responsive grouping without changing data, feature boundaries, or any other Detail surface.
**Requirements**: CONTEXT-73
**Depends on:** None (independent, scoped UI follow-up)
**Plans:** 2/2 plans complete

**Success Criteria** (what must be TRUE):

1. Existing overview metadata is shown without loss in coherent Spielinformationen, Genre und Themen, Entwicklung und Spielwelt, and Altersfreigaben groups, with no empty group for absent data.
2. Desktop uses legible aligned label-value rows and tablet/mobile preserve the same order without clipped values or overlapping chips.
3. All existing regional age ratings remain accessible, with primary badges visible and additional regional ratings progressively disclosed when present.
4. The game header, hero, artwork and media surfaces, other tabs, navigation, downloads, providers, and data mutations remain unchanged.
5. The affected frontend architecture documentation, focused GSD evidence, typecheck, lint, and production build truthfully cover the delivered Overview-only change. No pre-UAT tests or browser automation are added or run.

Plans:
- [x] 73-01-PLAN.md — Compose the existing non-rating Overview metadata into the approved responsive groups.
- [x] 73-02-PLAN.md — Add accessible age-rating disclosure using existing localized keys, architecture documentation, and the final static gate.

**Wave 1:** 73-01
**Wave 2:** 73-02

### Phase 75: ZA: Standarddownload unveränderter Originaldateien, HTTP-Wiederaufnahme und ehrlicher Status

**Goal:** Complete the approved metadata catalog operator flow with an owned-storage background import and a minimal protected v2 interface for staging, inspection, activation, curation, rights preview, and local export while preserving the Phase 81 data and runtime safety guarantees.
**Requirements**: CATALOG-IMPORT-ASYNC, CATALOG-UI-PROTECTED, CATALOG-CURATION-UI, CATALOG-UAT-HANDOFF
**Depends on:** Phase 74
**Plans:** 4/4 plans complete

Plans:
- [x] TBD (run /gsd-plan-phase 75 to break down) (completed 2026-12-14)

### Phase 76: ZA: Downloadstatus entdoppeln und einzelne Historieneinträge entfernen

**Goal:** Keep browser-download history truthful and concise by showing a single-file handoff state once and letting the owning user permanently dismiss eligible individual history entries from either existing projection.
**Requirements**: CONTEXT-76
**Depends on:** Phase 75
**Plans:** 2/2 plans complete

**Success Criteria** (what must be TRUE):

1. A single-file standard order presents its browser-handoff state once, while a multi-file order retains a useful order grouping and each file's distinct state without repeating an identical aggregate state.
2. The owner can dismiss one inactive download-order entry from the game Download tab and the global overview; the persisted projection stays consistent after reload and navigation and does not affect another user.
3. Active server-side entry claims cannot be dismissed, and dismissal neither changes source files nor attempts to cancel a native browser download.
4. The existing list-clear behavior remains an order-level convenience, continues to preserve active claims, and shares the same persisted audit-retention model.
5. Affected download architecture documentation, TypeScript checking, lint, and production build truthfully cover the result. No pre-UAT tests or browser automation are added or run.

Plans:
- [x] 76-01-PLAN.md - Persist and authorize individual inactive order-entry dismissal.
- [x] 76-02-PLAN.md - Project concise status and individual dismissal through the existing download UI.

**Wave 1:** 76-01
**Wave 2:** 76-02

### Phase 77: ZA: Downloadvorbereitung, Dateigruppen und Warteschlange

**Goal:** Prepare changed source files before download, classify them persistently, and expose a truthful grouped file selection and browser-download queue without creating a second scanner or transfer engine.
**Requirements**: DL-PREP-01, DL-PREP-02, DL-CLASS-01, DL-SELECT-01, DL-QUEUE-01, DL-MANUAL-01
**Depends on:** Phase 76
**Plans:** 7/7 plans complete

Plans:
- [x] 77-01-PLAN.md - Persistent classification and readiness.
- [x] 77-02-PLAN.md - Delta scan preparation.
- [x] 77-03-PLAN.md - Prepared selection and manifest contract.
- [x] 77-04-PLAN.md - File and manual consistency.
- [x] 77-05-PLAN.md - Prepared selection dialog.
- [x] 77-06-PLAN.md - Grouped queue.
- [x] 77-07-PLAN.md - Documentation and permitted static verification.

**Wave 1:** 77-01
**Wave 2:** 77-02
**Wave 3:** 77-03
**Wave 4:** 77-04, 77-05, 77-06
**Wave 5:** 77-07

### Phase 78: ZA: Dateikategorie manuell korrigieren

**Goal:** Authorized users can correct the persisted download category of one or more scanned files from the Files tab, with a direct non-mutating route from download selection, while the existing scanner-owned classification and manual workflow remain authoritative.
**Requirements**: Reuse the existing category-override API and persistence; expose single and batch correction in Files; link download selection to the relevant Files row; preserve scan persistence, permissions, manual PDF behavior, source bytes, and download queue state.
**Depends on:** Phase 77
**Plans:** 3 plans

**Success Criteria** (what must be TRUE):

1. A user with ROM write permission can set every supported download category, explicitly set Unassigned, or reset a selected file to scanner detection through one compact Files-tab editor, without changing source paths or bytes.
2. The Files tab supports the same controlled update for its current checkbox selection, reports mixed prior categories and per-file failures honestly, and leaves download and link actions separate.
3. The download-selection dialog has no competing editor and instead links a member to its Files-tab row without adding it to the queue or changing selection.
4. The existing persisted override remains authoritative through reload and ordinary scans, and Files plus a newly opened download selection agree on category groups, counts, and sizes.
5. Existing manual assignment, PDF opening and removal/reassignment continue to use the same category persistence and permission/error patterns.

Plans:
- [x] 78-01-PLAN.md - Files-tab single and batch category editor
- [x] 78-02-PLAN.md - Direct download-member route to Files
- [x] 78-03-PLAN.md - Architecture documentation and pre-UAT evidence

**Wave 1:** 78-01
**Wave 2:** 78-02
**Wave 3:** 78-03

### Phase 79: ZA: Sitzungen bei Passwortaenderungen widerrufen und Passwortversuche begrenzen

**Goal:** Revoke every affected Redis-backed browser session after a successful local password change, and bound repeated failed local password authentication across browser login, OAuth password grant, and HTTP Basic without affecting bearer, client-token, or OIDC credentials.
**Requirements**: Session revocation, shared Redis password-attempt limiting, safe client-source handling, operational documentation, and pre-UAT static verification.
**Depends on:** Phase 78
**Plans:** 1/1 plans complete

Plans:
- [x] `79-01-PLAN.md` - Redis session revocation epoch and bounded local password attempts

**Wave 1:** 79-01

### Phase 80: ZA: Stabile Verbindungsueberwachung und langsame Antworten untersuchen

**Goal:** Distinguish confirmed backend outages from isolated slow or failed requests, preserve SPA state through transient recovery, and use bounded Dev-only evidence before changing media delivery.
**Requirements**: D-01, D-02, D-03, D-04
**Depends on:** Phase 79
**Plans:** 4/4 plans complete

Plans:
- [x] `80-01-PLAN.md` - Make Axios evidence-only and coordinate one generation-guarded heartbeat recovery path.
- [x] `80-02-PLAN.md` - Capture a bounded, sanitized Dev latency baseline and classification.
- [x] `80-03-PLAN.md` - Apply only an evidence-gated media delivery refinement, or record the no-change operational boundary.
- [x] `80-04-PLAN.md` - Update architecture documentation, run permitted static gates, and hand Root the live-UAT scenarios.

### Phase 81: ZA: Community Metadata Catalog – technisches Fundament

**Goal:** The publisher alone can release officially trusted community catalog packages through external Ed25519 signing, while recipients independently verify, inspect, activate and roll back them without local packages impersonating official authority.
**Requirements**: ZA-OFFICIAL-86-TRUST, ZA-OFFICIAL-86-AUTHORITY, ZA-OFFICIAL-86-UI, ZA-OFFICIAL-86-DOCS, ZA-OFFICIAL-86-UAT
**Depends on:** Phase 80
**Plans:** 8/8 plans complete

Plans:
- [x] `81-01-PLAN.md` - Catalog persistence and cross-dialect migration.
- [x] `81-02-PLAN.md` - Strict package model, trust, staging, and streaming validation.
- [x] `81-03-PLAN.md` - Atomic generation activation, rollback, and background import lifecycle.
- [x] `81-04-PLAN.md` - Local catalog links and one shared metadata-resolution contract.
- [x] `81-05-PLAN.md` - Positive-list curation drafts and deterministic local export.
- [x] `81-06-PLAN.md` - Protected catalog API and generated frontend contract.
- [x] `81-07-PLAN.md` - Minimal admin catalog and curation UI.
- [x] `81-08-PLAN.md` - Architecture, operations, fixture/UAT material, and permitted static evidence.

**Wave 1:** 81-01, 81-02
**Wave 2:** 81-03, 81-04, 81-05
**Wave 3:** 81-06
**Wave 4:** 81-07
**Wave 5:** 81-08

### Phase 82: ZA: Community-Metadatenkatalog – asynchroner Import und geschützte Bedienung (Auftrag 261221-5ec6)

**Goal:** [To be planned]
**Requirements**: TBD
**Depends on:** Phase 81
**Plans:** 4/4 plans complete

Plans:
- [x] `82-01-PLAN.md` - Owned-storage asynchronous package import and durable status
- [x] `82-02-PLAN.md` - Protected import, staging, inspection and activation UI
- [x] `82-03-PLAN.md` - Protected curation selection, rights preview and local export UI
- [x] `82-04-PLAN.md` - Documentation, safe fixture handoff and permitted technical evidence

**Wave 1:** 82-01
**Wave 2:** 82-02, 82-03
**Wave 3:** 82-04

### Phase 83: ZA catalog developer seed cleanup and realistic Root UAT fixtures

**Goal:** Provide a safe, reproducible developer-only catalog fixture basis for Root UAT.
**Requirements**: DEV-SEEDS, CATALOG-UAT
**Depends on:** Phase 82
**Plans:** 3 plans

Plans:
- [x] 83-01-PLAN.md - Remove only the approved legacy Dev fixtures safely
- [x] 83-02-PLAN.md - Add idempotent developer fixture preparation
- [x] 83-03-PLAN.md - Generate all safe catalog variants and Root handoff

### Phase 84: ZA: Automatische Erst-Auswahl vorhandener Spielmedien

**Goal:** On the first valid game identification or first confirmed manual mapping, activate bounded, role-correct existing owned media while preserving every manual selection or deliberate clear through later scan and provider lifecycle activity.
**Requirements**: ZA-MEDIA-AUTO-84-INTENT, ZA-MEDIA-AUTO-84-SELECTION, ZA-MEDIA-AUTO-84-LIFECYCLE, ZA-MEDIA-AUTO-84-DOCS
**Depends on:** Phase 83
**Plans:** 3/3 plans complete

Plans:
- [x] 84-01-PLAN.md - Persist independent automatic/manual initialization intent through the existing media setters.
- [x] 84-02-PLAN.md - Select bounded existing media and invoke it only on confirmed first-identity transitions.
- [x] 84-03-PLAN.md - Document the lifecycle, run permitted static checks and prepare Root UAT.

**Wave 1:** 84-01
**Wave 2:** 84-02
**Wave 3:** 84-03

### Phase 85: ZA: Lerntransfer, reale GB-Befunde und Community-Lernwissen

**Goal:** Confirmed personal corrections and approved community evidence improve safe metadata lookup for genuinely unseen names while preserving provider-qualified evidence, hash and platform boundaries, source provenance, and revocation.
**Requirements**: LRN-01, LRN-02, GB-01, META-01, CAT-01, MEDIA-01, DOC-01
**Depends on:** Phase 84
**Plans:** 7/7 plans complete

Plans:
- [x] `85-01-PLAN.md` - Provider-qualified personal learning evidence and safe lifecycle migration
- [x] `85-02-PLAN.md` - Bounded transferable query transformations in the scan path
- [x] `85-03-PLAN.md` - Game Boy-aware ScreenScraper hash candidate policy
- [x] `85-04-PLAN.md` - Explicit provider mutation, aliases, and source-conflict handling
- [x] `85-05-PLAN.md` - Versioned community evidence schema and staged generation projection
- [x] `85-06-PLAN.md` - Community export/import operator contract and portable-data UI
- [x] `85-07-PLAN.md` - Deterministic automatic animated-Hero selection and provenance completion

**Wave 1:** 85-01, 85-03
**Wave 2:** 85-05
**Wave 3:** 85-02
**Wave 4:** 85-04
**Wave 5:** 85-06, 85-07

### Phase 86: ZA: Anbieter-IDs aus Community-Paket im Schnellscan verwenden

**Goal:** New unassigned Game Boy ROMs can conservatively use active approved Community provider references through the existing validated provider and bounded media lifecycle, while ambiguous, revoked, unsupported, conflicting, or provider-failing evidence remains an attributable open outcome.
**Requirements**: LRN-01, LRN-02, GB-01, META-01, CAT-01, MEDIA-01, DOC-01
**Depends on:** Phase 85
**Plans:** 4/4 plans complete

Plans:
- [ ] `86-01-PLAN.md` - Read-only Community exact-reference projection and precedence-safe evidence merger.
- [ ] `86-02-PLAN.md` - Conservative Community decision ordering at the existing scan resolver.
- [ ] `86-03-PLAN.md` - Existing provider validation, bounded media lifecycle, and URL-free operation attribution.
- [ ] `86-04-PLAN.md` - Architecture documentation, deferred UAT contract, and final static verification.

**Wave 1:** 86-01
**Wave 2:** 86-02
**Wave 3:** 86-03
**Wave 4:** 86-04

### Phase 87: ZA: Official community packages publisher approval and verification

**Goal:** The publisher alone can release officially trusted community catalog packages through external Ed25519 signing, while recipients independently verify, inspect, activate and roll back them without local packages impersonating official authority.
**Requirements**: ZA-OFFICIAL-87-TRUST, ZA-OFFICIAL-87-AUTHORITY, ZA-OFFICIAL-87-UI, ZA-OFFICIAL-87-DOCS, ZA-OFFICIAL-87-UAT
**Depends on:** Phase 86
**Plans:** 3/3 plans complete, awaiting Root UAT

Plans:
**Wave 1:** 87-01 complete
**Wave 2:** 87-02 complete
**Wave 3:** 87-03 complete

### Phase 88: ZA: Messbasis und reproduzierbare Evaluation fuer skalierbare Spielerkennung

**Goal:** Provide a versioned, reproducible and privacy-safe evaluation foundation for learning-assisted game identification. It separates game identities across train, calibration and untouched test sets, establishes comparable quality and operational baselines, and records bounded synthetic scale evidence without scanning the NAS, contacting metadata providers, or treating automatic proposals as ground truth.
**Requirements**: ZA-SCALE-A-DATASET, ZA-SCALE-A-LABELS, ZA-SCALE-A-EVALUATION, ZA-SCALE-A-BASELINE, ZA-SCALE-A-SCALE, ZA-SCALE-A-DOCS
**Depends on:** Phase 87
**Plans:** 3/3 plans complete, awaiting Root UAT

Plans:
- [x] `88-01-PLAN.md` - Versioned safe fixture and deterministic identity-safe evaluation.
- [x] `88-02-PLAN.md` - Bounded 100k/500k scale profiles and baseline conditions.
- [x] `88-03-PLAN.md` - Architecture documentation and allowed technical verification.

**Wave 1:** 88-01 complete
**Wave 2:** 88-02 complete
**Wave 3:** 88-03 complete

### Phase 89: ZA: Lernpfad stabilisieren und skalieren

**Goal:** Stabilize the existing learning-assisted scan path with bounded, version-consistent resolver caches and evidence-gated query or lifecycle changes, while supplying an honest isolated-service measurement and Root-UAT handoff.
**Requirements**: ZA-SCALE-B-PROFILE, ZA-SCALE-B-CACHE, ZA-SCALE-B-CONSISTENCY, ZA-SCALE-B-LIFECYCLE, ZA-SCALE-B-UAT
**Depends on:** Phase 88
**Plans:** 5/5 plans complete, awaiting Root UAT

Plans:
- [x] `89-01-PLAN.md` - Isolated main-before profile and Root service-evidence handoff.
- [x] `89-02-PLAN.md` - Bounded full-identity resolver caches and observable lifecycle.
- [x] `89-03-PLAN.md` - Evidence-gated read-path and query optimization decision.
- [x] `89-04-PLAN.md` - Lifecycle and rebuild isolation boundary.
- [x] `89-05-PLAN.md` - Architecture, Root UAT and Phase C NAS-pilot handoff.

**Wave 1:** 89-01 complete
**Wave 2:** 89-02, 89-03 complete
**Wave 3:** 89-04 complete
**Wave 4:** 89-05 complete

### Phase 90: ZA: Probabilistische Spielerkennung

**Goal:** Evaluate an evidence-aware probabilistic candidate-ranking path against the frozen LocalLearningRanker without changing scanner activation, using an identity-safe offline four-arm comparison, revocable provenance, conflict vetoes, calibrated-decision reporting and a Root-owned Dev UAT handoff.
**Requirements**: ZA-SCALE-C-REFERENCE, ZA-SCALE-C-EVIDENCE, ZA-SCALE-C-EVALUATION, ZA-SCALE-C-CALIBRATION, ZA-SCALE-C-ACTIVE-LEARNING, ZA-SCALE-C-DOCS, ZA-SCALE-C-UAT
**Depends on:** Phase 89
**Plans:** 6/6 plans complete

Plans:
- [x] `90-01-PLAN.md` - Freeze the reference contract and identity-safe fixture conditions.
- [x] `90-02-PLAN.md` - Implement evidence eligibility, revocation and protected conflict gates.
- [x] `90-03-PLAN.md` - Produce the offline four-arm comparison with separate exact and alias reporting.
- [x] `90-04-PLAN.md` - Add report-only calibration safety and privacy-safe Active Learning inputs.
- [x] `90-05-PLAN.md` - Document ownership, comparison limits and the no-activation contract.
- [x] `90-06-PLAN.md` - Complete allowed static verification and the Root Dev UAT handoff.

**Wave 1:** 90-01
**Wave 2:** 90-02
**Wave 3:** 90-03
**Wave 4:** 90-04
**Wave 5:** 90-05
**Wave 6:** 90-06

### Phase 91: ZA: Intelligence Center

**Goal:** Deliver the Intelligence Center review queue: durable, identity-safe consolidated cases, case details and server-bound bulk review reservation, following the approved sketch.
**Requirements**: Phase D review queue and case workflows from the approved task and overall plan.
**Depends on:** Phase 90
**Plans:** 7 plans; implementation and static verification complete, human Dev UAT pending.

Plans:
- [x] 91-01: Durable case and observation projection (wave 1).
- [x] 91-02: Bounded authorized case reads (wave 2, after 01).
- [x] 91-03: Revision-bound bulk reservation (wave 2, after 01).
- [x] 91-04: Queue, filters and navigation (wave 3, after 02 and 03).
- [x] 91-05: Details and reservation UI (wave 3, after 02 and 03).
- [x] 91-06: Small measurements and documentation (wave 4, after 04 and 05).
- [x] 91-07: Static verification and human UAT handoff (wave 5, after 06).

**Later Phase D implementation stages:**
- Scan history, coverage, quality metrics and same-cohort model comparison; depends on durable event and version contracts established by the review queue.
- Isolated, resource-bounded training and model administration; depends on validated evaluation and model lifecycle contracts. No automatic activation.
- Active Learning grouping/validation: investigate recurring filename additions as hypotheses across additional independent games with confirmed provider identities. Preserve region tags, edition and game identities; require independent confirmations and counterexamples before proposing any rule. Three `-d1sk` names and one confirmed assignment in the current Dev sample do not justify suppression, training or community release.

The later stages remain part of the approved Phase D scope and retain their original acceptance criteria. They are not implemented or accepted by Phase 91.

**Later Training & Modelle: Erlerntes Wissen.** Provide a read-only view of each fact's scope, lifecycle status and independent evidence, keeping local knowledge distinct from reviewed Community knowledge. A confirmed complete filename is not an independently confirmed title alias; recurring additions remain hypotheses until validated across independent identities and counterexamples. This view depends on the later model-management and evidence contracts and is not part of Phase 91.

### Phase 92: ZA Community Management

**Goal:** Deliver the approved Community Management workflows on existing catalog, trust, and learning contracts, with bounded server-side operations and traceable revisions.
**Requirements**: Job 261229-3c52, Phase E and additions E1-E4.
**Depends on:** Phase 91
**Plans:** Eight plans in sequential waves. The technical implementation and
small review observations and reproducible isolated recipient are recorded. Root
owns the Dev deployment and human UAT; the persistent Dev catalog remains untouched.

Plans:
- [x] `92-01-PLAN.md` - Catalog search and language coverage contracts.
- [x] `92-02-PLAN.md` - Editorial queue and conflict contracts.
- [x] `92-03-PLAN.md` - Community catalog and editorial lists.
- [x] `92-04-PLAN.md` - Durable editorial selection and preview.
- [x] `92-05-PLAN.md` - Asynchronous batch execution and reversal.
- [x] `92-06-PLAN.md` - Conflict consequences, risk prioritization and invalidation.
- [x] `92-07-PLAN.md` - Community evidence lifecycle and explicit categories.
- [x] `92-08-PLAN.md` - Revision-bound packages, history and technical handoff.

### Phase 93: ZA Schnellscan: hierarchische Sammlungserkennung und kontextbasiertes Lernen

**Goal:** Safely recognize hierarchical collection folders in the existing quick scan, review ambiguous structures and reuse confirmed decisions while protecting existing entries and source archives. Reversible correction and contextual learning follow in separate tasks after acceptance.
**Requirements**: Job 261230-4d35, approved first-scope split
**Depends on:** Phase 92
**Plans:** 7 plans in 6 waves
**Status:** Plans and bounded Wave 6 UAT complete; central regression and final approval remain with ki-run.

Plans:
- [x] `93-01-PLAN.md` - Conservative structural classification.
- [x] `93-02-PLAN.md` - Mapping-bound structure decisions.
- [x] `93-03-PLAN.md` - Bounded resumable inventory.
- [x] `93-04-PLAN.md` - Shared preview and scan identities with legacy protection.
- [x] `93-05-PLAN.md` - Protected review API.
- [x] `93-06-PLAN.md` - Structural review component and stories.
- [x] `93-07-PLAN.md` - Scan integration, page story and documentation.

### Phase 94: ZA reversible correction of misclassified collection entries

**Goal:** Establish bounded catalog visibility and transactional protection for ROMs and affected user, media and file relationships needed by a later reversible correction, without changing existing behavior or user data.
**Requirements**: Job 261231-021c
**Depends on:** Phase 93
**Plans:** 7 plans with technical evidence; scoped human Dev UAT passed; central regression and final approval pending

Plans:
- [ ] 94-01: Inventory boundaries.
- [ ] 94-02: Dormant visibility boundary.
- [ ] 94-03: Transaction fence and isolation.
- [ ] 94-04: ROM and scan writers.
- [ ] 94-05: User, collection and file writers.
- [ ] 94-06: Media and component writers.
- [ ] 94-07: Isolated concurrency evidence and follow-up contract.

**Status:** Scoped human Dev UAT passed on 4d1b811029322f53f34bea5a5057d2be738ba172, with runtime matching independently verified code revision 468377d110e2233fc1670c3c593b02e0a5c576fc. Central regression and final approval remain pending. Future correction activation remains blocked until its own complete coverage is verified.

### Phase 95: ZA Schutzabdeckung für rücknehmbare Altbestandskorrektur

**Goal:** Die für spätere reversible Korrektur benötigten Leser und Caches auf Grundlage von Phase 94 erfassen, abdecken und mit kleinen isolierten Daten nachweisen. Reguläre Sichtbarkeit bleibt erhalten, beide Guards bleiben geschlossen; Bestand und Quelldateien bleiben unverändert.
**Requirements**: 270101-ac35-FOUNDATION
**Depends on:** Phase 94
**Plans:** 8 plans executed and independently verified for the bounded reader/cache package; central regression and human approval remain pending.

Plans:
- [x] 95-01-PLAN.md: Reader and cache inventory and evidence mapping
- [x] 95-02-PLAN.md: Core catalog and cache boundary
- [x] 95-03-PLAN.md: Collection and statistics readers
- [x] 95-04-PLAN.md: Asset reads and permission boundary
- [x] 95-05-PLAN.md: Manifest, transfer, media and streaming session reads
- [x] 95-06-PLAN.md: Detailed loading, play history and netplay rooms
- [x] 95-07-PLAN.md: Redis activity, REST and socket visibility
- [x] 95-08-PLAN.md: Cross-path evidence and handoff

**Follow-up protection packages:** (2) ROM/scan/source/insert fences, (3) collections/user relationships, (4) files/components/media, (5) assets/operational history, (6) cross-database integration/handoff. Then separate assignments implement revision-bound correction API and v2 interface with isolated UAT. None is started here.

### Phase 96: ZA Katalogschutz Paket 2 Spieleinträge Scan Quellen und Inserts absichern

**Goal:** Protect participating game entry, quick scan, retry, finalization, source identity and missing-row inserts using the catalog transaction contract, with isolated concurrency evidence and guards closed.
**Requirements**: CAT2-01, CAT2-02, CAT2-03 (job 270102-22d4)
**Depends on:** Phase 95
**Plans:** 3 plans in 3 dependent waves

Plans:
- [x] 96-01: Source identity and missing-row coordination.
- [x] 96-02: Quick scan, retry and finalization coverage.
- [x] 96-03: Isolated deterministic UAT fixture and handoff.

**Phase 96 status:** Technical verification reports 6/6 evidenced; human UAT and central regression remain pending. Both coverage guards remain closed.
