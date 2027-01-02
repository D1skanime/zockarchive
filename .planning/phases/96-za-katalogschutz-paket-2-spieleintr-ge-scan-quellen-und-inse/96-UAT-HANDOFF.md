# Catalog source protection: UAT handoff (incomplete)

This is not an acceptance result. Plan 02 remains open and the collection
scenario required by plan 03 has not passed. Do not enable either catalog
correction guard or use the shared dev
catalog, a NAS, a full scan, or production data for this work.

## Evidence available

The isolated MariaDB probe recorded in `96-02-PARTIAL.md` ran a real RQ quick
scan against a controlled source correction. The scan reached its source lock,
an InnoDB lock wait was observed, and the transaction then changed the source
identity and committed. The scan reported `inventory_conflict_unresolved` and
did not recreate the old source key. The temporary probe was not a reusable
UAT fixture and did not retain a complete before/after report of physical and
logical identities. Its result does not prove the missing-row race.

The new `backend/tools/za_catalog_source_uat.py` fixture separately exercised
two real RQ quick-scan races on an isolated synthetic single file. In each,
the scan reached the instrumented source boundary and an InnoDB lock wait was
observed before the competing transaction committed. The earlier fixture
version did not identify the waiting transaction or lock object, so that
observation alone does not prove the source lock. The scan reported
`inventory_conflict_unresolved`. In the overwrite case ROM 1 retained its ID,
changed from `Phase34-Synthetic.bin` to `corrected.bin`, and retained the
corrected name; the old key had zero rows. In the missing-row case the contested
key had zero rows before the transaction and exactly one afterward, with the
new ROM ID 2 and the corrected name. Both physical identity lists were empty;
these runs do not establish physical directory coverage.

Quick 270102-7of repeated both cases with a stricter observer. It matched the
scan connection and holder connection to their InnoDB transaction IDs, then
checked that both requested and held records refer to the same PRIMARY key of
`catalog_source_locks` and to the expected canonical logical identity digest.
Both cases passed; the bounded transaction identifiers and digests are in
`WAVE-3-CHECKS.md`. This remains a synthetic single-file proof.

The opt-in `--collection` variant creates `GB GameBoy/DE - Version` with
three synthetic files and an existing individual ROM. Its existing collection
ROM has a physical root/device/inode identity taken from the real directory
stat. The initial fixture used the wrong Genesis platform slug and stopped with
`inventory_review_required`. With the real GB slug, the normal inventory
classified the three files as individual flat games without a review decision.
The existing parent then made the real scan stop with
`inventory_historical_conflict` before the source lock. The missing-parent case
did not reach its barrier before the deadline; neither collection race proves a
lock wait or after-state. No classification or overlap guard was bypassed.

## Running the isolated probe

From the canonical Linux checkout, run `python3 backend/tools/za_catalog_source_uat.py`.
It requires the existing local Phase 34 runner image, MariaDB and Redis images,
Docker, and the disposable profile. It creates a separate internal network,
database, Redis, snapshot and read-only synthetic source under `$TMPDIR`.
Provider calls are replaced or denied and DNS is limited to the isolated
services and loopback. The temporary target manifest is passed in memory;
resolved Compose, inspection and command output are not written to files.
It emits bounded `ZA_UAT` JSON events with IDs, mappings, row counts, keys,
values and observed physical identities. All temporary Docker resources are
removed after the probe. No resources or addresses are retained for UAT.

The optional `python3 backend/tools/za_catalog_source_uat.py --inventory`
inspects normal GB inventory classification independently. The `--collection`
race remains a diagnostic, not a passing collection UAT: historical overlap
admission and the missing-parent barrier still need to be resolved without
weakening the existing protection.

The isolated PostgreSQL probes in `WAVE-1-CHECKS.md` covered competing
missing-row inserts, commit and rollback at the source fence and handler
boundaries. They did not run the real quick scan. A MariaDB checked-write
transaction for source B committed while source A was held; a complete
independent RQ scan remains unproven. Retry checkpoint creation and a restarted
worker were exercised separately with prepared or simulated evidence, not as
one uninterrupted discovery and restart scenario. See `WAVE-2-CHECKS.md` for
the precise scope and the one failed external DNS lookup; subsequent probes
blocked external DNS and substituted provider responses.

## Required reproducible fixture

Before human UAT, complete the disposable fixture so that it verifies its
database, Redis, network and library belong to the isolated run before making
any write. Use a read-only synthetic library under the run's temporary root,
including `GB GameBoy/DE - Version` with a few generated files and an existing
individual game. Explicitly deny all external DNS and connections and provide
fixed provider responses. Capture no resolved configuration, credentials,
container inspection output or Compose configuration as evidence.

Run the normal RQ quick scan restricted to the synthetic source. Use an explicit
signal at the source-lock attempt and a database-observed lock wait to establish
ordering; elapsed time alone is insufficient. In a separate controlled catalog
transaction acquire the canonical source fence and perform each mutation:

1. Change the existing entry's source identity and relevant value, commit,
   release the scan, and verify the scan reports the conflict without
   overwriting the changed entry or recreating the old identity.
2. Start with the contested identity absent, acquire its fence, insert that
   identity in the controlled transaction, commit, and verify the resumed scan
   rechecks current state and cannot insert a duplicate.
3. Repeat the relevant transaction with rollback and verify the scan sees only
   committed state. Exercise retry and verify that an independent real scan of
   source B progresses while A is held, without weakening the shared contract.

For every scenario retain ordered milestones and compare pre/post ROM IDs,
platform and mapping IDs, logical source keys, physical root/device/inode
identity when applicable, row counts and relevant values. Clearly distinguish
absent physical identity from a measured identity. Record the revision, exact
safe invocation, result and any substitutions. A successful lower-level lock
probe is not a substitute for the real scan. Keep only the isolated resources
needed for human UAT in `$TMPDIR/ki-uat-keep.txt` and report their addresses if
such resources are actually prepared.

## Human UAT

The collection fixture and its instructions are not ready, so there is no
complete safe live procedure to hand to the human yet. Once the fixture is complete,
the human should compare the recorded before/after identities and values for
both races and confirm the scan's conflict outcome and observed lock ordering.
Human UAT does not authorize release, correction guard activation, packages
3-6, or changes to production.
