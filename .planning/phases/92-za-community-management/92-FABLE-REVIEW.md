# Fable review disposition for job 261229-3c52

The review examined plan artifacts rather than the later implementation; its
omitted `92-SEARCH-CONTRACT.md` is retained as the search baseline. The four
approved work packages remain in the same phase. This record distinguishes
implemented paths, observations and outstanding acceptance; it does not add
human checkpoints or claim that Phase 92 is complete.

The plan-level disposition is recorded by the concrete tasks, files, migration
references and acceptance cases in Plans 01–08 and the companion contracts.
The findings below record the implemented contracts and small technical observations;
the explicitly gated large runs and the Dev handoff remain separate.
An artifact-structure check found `wave`, `depends_on`, and name/files/action/
verify/done fields for every task inside the task blocks of all eight plans;
this check does not establish that their acceptance criteria are complete.

- **F1, addressed:** `92-REVIEW-CONTRACTS.md` maps all ten scope boundaries to
  the existing tasks, files, migrations and acceptance. Each plan now has a
  concrete continuation task inside its GSD task block with files, verification
  and done criteria. The remaining Dev handoff is recorded separately.
- **F2, addressed:** selection records bind generation/projection and revisions;
  execution locks the generation before each batch. Undo now marks remaining
  items `generation_changed` after a switch without mutating tasks. Previously
  committed results survive. A dedicated mid-job swap and exhaustive remainder
  reporting were observed on MariaDB and PostgreSQL: 100 committed items and
  130 explicit stale remainders. Undo after a switch marked the remaining
  128 as conflicts; repeat undo did not change them. IDs remain generation-local.
  A generation switch immediately before package finalization made the job stale
  on both engines; no manifest or shard remained available.
- **F3, addressed:** `(selection_id, preview_attempt)` and `(job_id, source_key)`
  are unique; mutation, result and cursor share a transaction, with job locking
  and lease for validation. Existing small measurements exercised duplicate
  confirmation, changed item, guarded undo and duplicate undo. Rights revocation
  after 100 applied items stopped later changes and reported all 230 outcomes on
  both engines. Both resumed after one committed batch without duplicate
  results. Two concurrent confirmations on both engines returned the same job
  and created one job row. Two concurrently started workers completed that job
  with 230 unique results and 230 processed members on both engines.
  Batch actions create or undo editorial tasks rather than mutate published catalog
  content; published evidence uses the existing withdrawal and package lifecycle.
- **F4, addressed:** publisher checks authority, revisions, base, global and
  namespace token before finalization and artifact access. An isolated recipient
  application/database staged and activated the signed base and withdrawal,
  recognized identical reimport, rejected a changed shard and wrong base, and
  preserved a local correction and independent observation on rollback. The same
  frozen inputs produced identical manifest and shard digests on both engines.
  Missing owner authority was rejected. Two concurrently started publication
  workers finished one unsigned package with 235 changes and one shard on both
  engines; the human Dev handoff remains separate.
- **F5, addressed:** new deltas bind base/sequence and semantic retraction survives
  rollback in the existing projection. Unknown offline reach is explicit. The
  separate recipient rejected a signed later delta after skipping the withdrawal.
  The snapshot base guard rejected a known retraction and treated a missing
  withdrawal index as unknown on both engines. A later signed snapshot did not
  revive a known withdrawal, including a copy in another namespace. An offline
  recipient cannot know an unreceived withdrawal. A ready index with an unknown
  semantic withdrawal key now also fails closed, observed on both engines.
- **F6, addressed:** review contract now establishes provenance and semantic
  independence before consequences. Existing small MariaDB/PostgreSQL evidence
  observations deduplicated equivalent sources and guarded review. A fixture
  with three records and two independent sources confirmed selective withdrawal
  across namespaces, rollback and a later snapshot on both database engines;
  the other independent source remained active.
- **F7, addressed:** `92-SEARCH-CONTRACT.md` is included, and current 100-item
  batches, page and package limits and a proposed measurement protocol are
  documented. A 500,000-member per-selection limit is enforced and was checked
  with a deliberately smaller synthetic threshold. A resumable cleanup expires
  abandoned unlinked selections after seven days and removes at most 500 members
  per transaction. Small MariaDB/PostgreSQL observations preserved active work,
  linked jobs and publications, including concurrent job confirmation; migration
  0198 upgraded and downgraded on minimal schemas. A per-actor quota of five live
  and five cleanup-pending selections
  and protected bounded recovery are implemented; small observations on
  both engines checked concurrent creation, credential isolation and discard
  racing with job confirmation. Hard
  CPU/RSS limits are not enforced by the application; the latest comparison used
  17 SQL statements for both 50 and 100 rows
  on both engines, but broader EXPLAIN/query coverage is incomplete. Large runs need
  separate authorization and have not been performed. The learning projection's
  semantic withdrawal lookup now processes 100-candidate pages against indexed
  tombstones. Missing indexes fail closed with a visible unavailable state; a
  scheduled backfill resumes from its cursor and records failures. On both engines
  a 232-row example used 16 statements, preserved independent evidence, and
  invalidated caches when the index became ready; PostgreSQL chose a sequential
  scan for the one-row tombstone index. No large-capacity claim follows. Coverage
  batches now lock the active generation
  through completion; after a small sequential switch on both engines the old
  build paused and the new build completed. Migrations 0177–0199 upgraded and
  downgraded on minimal disposable MariaDB/PostgreSQL schemas; this is not a
  full existing-installation migration. Concurrent load remains unmeasured.
- **F8, addressed:** the authority/privacy matrix and create-versus-update revision
  contract are recorded. Draft creation serializes on its parent and the unique
  constraint protects field identity; an integrity collision now returns 409.
  Explicit public-context consent is separate from rights and review. Small
  observations rejected a disabled curation flag, disabled actor, missing client
  credential and missing publisher owner. Two concurrent creation attempts on
  both engines produced one field and one `catalog_revision_changed` rejection.
  Separate small observations on both engines also rejected another actor's
  selection read and preview, a mismatched credential, a changed configured
  owner and a disabled actor. Another actor could not read a job or its results
  or initiate undo; a mismatched credential could not read the job, and a
  disabled actor could not undo it. On both engines, another actor could not
  inspect publication details, changes or artifacts and saw no owner's history;
  artifact access also rejected a mismatched credential and disabled actor.
  The existing Quick 261229-wnf observation excluded evidence with rights alone
  or without editorial approval, and included it only after separate public
  context consent and review. Unauthenticated HTTP checks rejected six protected
  read boundaries in the separate application.

The reviewed sketches are the existing design authority. The separate
Intelligence-card correction is tracked as a quick task; visual review remains
with the human on Dev. Stories and tests remain deferred until the explicit
post-UAT instruction.
