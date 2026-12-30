# Community Metadata Catalog

The ZockArchive metadata catalog is an optional, installation-local projection
of curated, redistributable game metadata. It is not a ROM inventory, provider
cache, media store, or user-data export. Installing no catalog keeps the normal
library and scan behavior unchanged.

## Trust and package boundary

Catalog schema versions 1 and 2 accept only UTF-8 JSON manifests and
manifest-listed JSONL shards. Schema 2 additionally permits bounded,
declarative community-learning evidence. The importer rejects unsupported
schema versions and keeps the V1 entry contract unchanged.
The importer rejects duplicate JSON keys, unknown schema fields, path traversal,
invalid UTF-8, excessive nesting, and values beyond the documented version limits.
Packages are written to a bounded owned temporary job area and queued for
validation before activation. The request returns job status immediately; the
worker reports queued, running, staged, or failed state without a server path.
An active generation remains
available if a later import fails. Official packages must verify against an
operator-configured Ed25519 public key; a package never supplies its own trusted
key. Local/test packages remain visibly local and require an administrator's
explicit activation.

The deployment owns the three optional environment keys
`METADATA_CATALOG_CURATION_ENABLED` and
`METADATA_CATALOG_TRUSTED_PUBLIC_KEY`, plus the optional
`METADATA_CATALOG_CURATION_OWNER_USERNAME`. Their values are configured through
the runtime deployment, not through a checked-in environment file. Curation is
disabled by default. When an owner username is configured, only that
authenticated administrator can create, edit, review, or export curation drafts
on the publisher installation. The trusted key is public verification material
only; private signing material is never part of ZA.

The first production publication, publisher key, data licence, and external
source permissions remain decisions outside this repository. Fixtures must use
invented or otherwise explicitly redistributable data.

## Local ownership and resolution

Catalog identities consist of a namespace plus a stable catalog ID. Links point
only to already present ROMs or components and never create files, games, DLCs,
downloads, provider requests, or learning events. A link can be accepted,
rejected, or inactive. Identifier matching is platform-contextual and title
similarity alone does not create a link. Component lookup is independent from
its parent ROM and accepts only exact component metadata identifiers with a
compatible catalog kind, such as a DLC with an expansion entry.

Explicit local values win over catalog values, which win over provider values.
Missing catalog fields never clear lower-priority data. Local exact/base locale
text is selected before catalog exact/base text and then provider text; English
fallback uses the same source priority. Clearing an existing local description
continues to remove its override and allows fallback.

ROM detail responses expose this read-only effective projection with its source,
requested and resolved locale, plus the catalog revision when catalog text won.
They also carry the bounded localized catalog-description map for the accepted
active entry. This lets the description editor change its selected language
without treating a provider fallback from the initial UI locale as catalog
data. The same component projection is attached to each existing PC component
and never borrows the parent link. The projection reads only an accepted local
link and the active generation in the same namespace. It never writes local
metadata or provider payloads. The same bounded response also reports a
persisted accepted, rejected, or inactive link decision, which lets an
administrator reject a visible link without deleting its audit trail. The
initial ROM-detail request preserves a valid UI locale for catalog text instead
of applying a provider's coarser language mapping.

Delta packages are a declared package mode. An omitted identity is not a
deletion; a withdrawal has to be a tombstone for the same stable identity.
Neither a tombstone nor a rollback silently repoints a local link at another
identity. Newly exported deltas carry the SHA-256 digest of the exact base
manifest inside the signed manifest and increment its release sequence by one.
Import rejects a mismatched active base or sequence, and activation rechecks the
base under the generation lock; a retry of an already imported, verified package
is idempotent. Existing legacy delta manifests without a base digest remain
importable under their historical contract and do not acquire this assurance.
Base materialization reads catalog children in bounded pages rather than scanning
all community evidence once per entry. This does not by itself make an editorial
package preview or a publication approval.

The Community package history pages imported generations by descending internal
generation ID and can filter by namespace, release-name prefix and package type.
It reports the stored target and, for bound deltas, base manifest digests. An
official signature was verified at import; local packages have no known verified
publisher signature. The signer identity is not persisted by the existing import
contract and is displayed as unknown. From the generation-event migration onward,
explicit activation and rollback record the actor and previous generation in the
same transaction; events from earlier installations cannot be reconstructed.
A contribution selection can prepare an asynchronous, paginated comparison of
approved fields against its recorded base. Provider identifiers require an
individual decision against the current conflict groups. Learning evidence also
requires a public-context confirmation and review of the exact revision. A new
identity needs an approved title and kind. Conflicts, unsupported or uncertain
cases are excluded or reported as unknown. The preview does not sign a package.

The configured owner administrator can confirm the exact selection revision and
preview attempt, choose a delta or snapshot, and run a bounded background job to
prepare an unsigned manifest and shards. Publication history and change details
are owner-scoped and paginated. The active generation, projection and editorial
revisions are rechecked before completion and artifact download; expired
included evidence also makes artifacts unavailable. Delta publication requires
an official base. A snapshot from a local base containing evidence is refused
until that evidence has a suitable public review contract. Evidence withdrawals
use a separate individually reviewed delta, retaining independent observations.
A cross-namespace withdrawal index that is missing or incomplete makes affected
evidence unknown instead of silently republishing it. None of these operations
activates a package or grants signing authority.

A learning-evidence draft field is excluded from local export unless an editor
has separately confirmed that its original context is public and distributable,
and the exact field revision has been approved. Rights confirmation alone does
not establish either condition. Saving a changed field creates a new revision
and returns it to review; existing fields default to no public-context consent.
The confirmation and review are local editorial records, not a training label.
The separate publisher workflow must still bind the final checked revisions.
Publisher authority is distinct from ordinary editorial write access: it requires
an enabled curation installation, an explicitly configured owner, the matching
enabled administrator and a credential with the necessary write scope. A status
flag reports this authority only; it does not imply that a package is prepared.

## Portable community-learning evidence

Schema 2 evidence is a reviewable, generation-local suggestion substrate. Each
record has a stable platform/game identity, provider namespace and native ID,
bounded original naming signals, aliases, release provenance, revision,
validity and an explicit active, tombstoned, or conflicted state. A
`retracted_evidence_key` is valid only on a tombstoned record, so only a
tombstone can withdraw evidence. Conflicted records remain excluded from scan
use without suppressing another record. Its package
semantic key includes the release namespace, identity, provider target,
original-context digest, provenance, and revision. A separate independence key
excludes the package namespace while retaining the upstream provenance and
semantic fields, so copied packages cannot manufacture a second independent
learning example. Provider aliases use their scan-provider namespace in new
semantic keys. A schema-2 withdrawal keeps its supplied hash verbatim,
and lookup compares every accepted pre-normalization provider-spelling hash,
so either an older `screenscraper` withdrawal or a newer `ss` withdrawal
continues to suppress the same evidence after either provenance spelling is
published. This does not alter external provenance.

The package DTO is an allow-list. It excludes ROM and user IDs, source paths,
accounts, credentials, media bytes, provider payloads, arbitrary JSON
extensions, executable objects, and model coefficients. Provider IDs are only
references. A later ordinary provider policy may fetch media, but a catalog
package neither contains media nor acts as a backup of a library, DB, cache, or
learning ledger.

Evidence validity uses UTC RFC3339 timestamps with seconds and a trailing `Z`.
An active window includes `valid_from` and excludes `valid_until`; the snapshot
exposes its next validity boundary so callers invalidate cached suggestions when
the window changes. Provider namespaces are an allow-list of scan consumers:
`screenscraper` remains the package provenance spelling but maps to internal
`ss`; unsupported provider namespaces are rejected. Portable text is checked
after trimming, and absolute, drive-qualified, UNC, and `file:` URI paths are
rejected.

Evidence is projected only in the imported generation and is visible to scan
code through a read-only, namespace/platform/provider-qualified snapshot. The
snapshot returns the active generation and a projection version; callers must
also include the global catalog projection revision in their cache token, because
withdrawal indexes and other namespaces can change independently. Activation and rollback
advance the version. A valid withdrawal from any previously active generation
remains effective across namespaces, later snapshots and rollback, including
upstream-identical copies. A different independent revision remains eligible.
An offline installation cannot know about a withdrawal it has not received.
A scheduled worker prepares missing indexes for previously active generations
with recorded withdrawals, advancing at most 100 evidence rows per run. It
persists its cursor and leaves a failed build for explicit retry through the
existing evidence-index control; it does not silently treat an unavailable
index as evidence that no withdrawal exists. Until all applicable indexes are
ready, Community learning suggestions are paused and the evidence view reports
the unavailable state. Personal learning remains separate. Once ready, semantic
withdrawals are looked up against bounded candidate pages; finishing an index
advances the global projection revision so cached suggestions are rechecked.
Tombstones, retractions, conflicts,
and a failed staged generation never write or delete local links or personal
learning events.
Personal confirmations remain the higher-priority authority only when the same
provider and normalized source context select a different target. Community
facts outside that conflict remain available as lower-priority suggestions; they
never become a human confirmation or override a local correction.

Official publication is a human-controlled operational process. ZA has no public
contribution upload or distribution service: submissions remain external
proposals until the configured publisher curator exports approved fields. The
publisher signs the exact exported manifest bytes outside ZA with the owner-held
Ed25519 private key and publishes the manifest, detached Base64 signature, and
every manifest-named shard together. The signing key is never entered into ZA,
a deployment variable, a log, a package, or an asset.

Each recipient independently configures the publisher public key through its
deployment. An official import verifies received raw manifest bytes before
trusting its shard list, then validates every shard against that authenticated
manifest. Missing, malformed, changed, and wrong-key signatures fail before
staging and leave the active generation intact. A local package remains local
and may neither stage nor activate over an official namespace.

For an otherwise unassigned scan candidate, the read-only active-generation
projection may nominate one Community exact reference only after personal exact
links and exact hash authority. The reference must uniquely corroborate one
catalog identity and one supported, platform-qualified provider ID with the
complete protected context, including region, edition, serial, sequel, and
language. The scanner rechecks the generation, projection-version, and validity
token before consuming that reference. Ambiguity, revocation, conflict,
unsupported provider, protected-context mismatch, token change, or provider
error fails open with an attributable reason. A nominated reference still uses
the ordinary enabled provider-by-ID request and provider-response validation
before normal catalog linking. It is never a direct ROM assignment, personal
learning confirmation, media payload, or authorization to bypass a disabled
provider.

## Curation boundary

The curation endpoints are available only to an administrator on a developer
installation that enables the curation setting. If the publisher configures an
owner username, other administrators are deliberately restricted rather than
curation being disabled. A draft selects exactly one
existing ROM or component, receives a stable generated catalog identity, and
keeps each proposed field's provenance and rights confirmation separately.
Selecting the same namespace and exact local target again reuses that draft and
its catalog identity. A distinct namespace or ROM/component remains distinct.
Only rights-confirmed draft fields may be projected into the positive catalog
DTO. An unresolved field is excluded without blocking separately confirmed
fields in the same draft. Provider payloads, media, paths, user data, notes,
learning events, and unknown nested values have no projection.

For a ROM with active human-confirmed provider links, Metadata Sources also
shows private review proposals for its platform key, provider references,
aliases and schema-2 learning evidence. Each proposal needs its own explicit
rights confirmation before export. Proposal construction rejects path-shaped
context and never exports ROM IDs, event IDs, accounts, media, provider
payloads, or model state. Changing the selected draft target clears unsaved
form values, rights switches, and downloaded package data from the previous
draft.

An active generation exposes bounded community-evidence rows and can prepare a
local delta withdrawal package for one active row. Preparing that package does
not import, activate, publish, or delete anything. The normal protected import
and activation flow remains a separate operator decision. The tombstone uses
the evidence's stable key, so existing cross-package suppression, reimport,
rollback, and personal-learning precedence policies continue to apply.

Local draft export writes a schema-2 package only after the operator has
reviewed every projected field. The projection has a fixed allow-list: display
identity, platform key, aliases, stable identifiers, localized descriptions,
and declarative learning evidence. A learning-evidence field must itself pass
the schema-2 portable DTO validation, including its stable identity, provider
reference, original naming signals, provenance, revision, and lifecycle state.
An absolute or drive-qualified path in that original context is rejected.
Unrecognised draft fields and fields without confirmed rights remain visible to
the operator but are not exported. This prevents local mappings, automatic
matches, hidden model state, or an implicit confirmation from becoming a
community fact.

The V1 entry title is one required, language-neutral display identity. Draft
descriptions remain localized and retain their individual locale, provenance,
and publication-rights decision. Legacy private drafts that recorded the title
with a locale remain exportable when they contain exactly one confirmed title;
new title writes use the language-neutral field. A confirmed description alone
does not make an export package ready.

The Metadata Sources settings surface shows bounded generation state together
with release namespace, source label, and local-versus-official trust before a
deliberate activation. It does not expose package upload from an
untrusted browser, source credentials, or a public contribution flow.
It also states the personal-over-community precedence, the reversible local
learning-link action, the staged generation boundary, the absence of package
media bytes, and the absence of a public upload or distribution service.

## Operator workflow

1. Review a local curation draft and explicitly confirm publication rights for
   every portable field. Exporting creates a local schema-2 package only; it
   does not publish it or change a local ROM.
2. For a local package, import the manifest and every listed JSONL shard through
   Metadata Sources. For a publisher release, select **Official publisher
   package**, enter its detached signature, and select the same files. The
   package is staged and validated under the configured trust policy. A
   recipient obtains the public key independently and never obtains the private
   signing key from ZA.
3. Inspect the bounded generation state, namespace, source label, digest, and
   trust level. Activate a verified generation deliberately. Later updates use
   the same staging flow; rollback selects an intact retired generation.
4. Revoke a personal learning link only when that local confirmation should no
   longer influence suggestions. Community evidence remains generation-local,
   revocable by its own package lifecycle, and cannot delete or override a
   personal correction.

Provider IDs in a package are references only. Later media retrieval follows
the normal provider-media policy, if any, and is not performed by import or
export. Catalog packages contain no media bytes and are not a full backup of a
library, database, cache, personal learning ledger, or user data.

### Private recipient UAT setup

Use a second private ZA development installation with its own database, media,
cache, URL, and harmless fixture data. Configure a newly generated test public
key through the deployment interface, and keep its matching private test key
only in the external signing tool. Do not use a production key or access
production data, containers, NAS mounts, or a public service.

1. Export reviewed fixture fields from the publisher context, sign the exact
   manifest externally, and import the package as official in the recipient UI.
   Inspect the official trust state, then activate it.
2. Submit the same files after changing one shard, then after changing the
   manifest while retaining the original signature. Each import must fail and
   the earlier official active generation must remain active.
3. Repeat with a different test signer and with a local package. Neither may
   receive official status. Confirm unauthorised requests fail at protected
   endpoints.
4. Use the existing generation controls to confirm rollback selects only an
   intact verified generation. No signing or import path may alter local games,
   media, caches, or personal metadata.

## Operating boundary

Catalog status and generation switching are administrator routes. They expose
bounded status only, never package paths, raw provider payloads, private keys,
or local ROM paths. Normal activation accepts only verified generations. The
dedicated rollback route reactivates a retired generation only after confirming
its stored entry count remains complete, then retires the current generation in
the same namespace. It does not delete local links or metadata.

## Deferred isolated UAT for Community exact references

This procedure is deferred until an authorized later UAT. Before any migration
or scan, verify an empty isolated development database, a separate media path,
isolated cache, and a read-only source mount. Preserve the existing development
database, media inventory, and source contents. Import and activate the supplied
schema-2 package through the ordinary staging flow, then scan the same 52
folders. Do not seed expected provider IDs or copy package data into the result
database.

Capture per title the decision origin, selected or adopted provider ID, actual
providers invoked, saved-media outcome, open reason, and provider failure.
Compare a small identical sample without Community evidence, and retain the
Datenlogger as unassigned. Report a ScreenScraper HTTP 403 separately as a
provider failure. External provider calls must not be retried in loops. This
UAT is the only place to establish provider and media outcomes; package import,
static checks, and existing files are not evidence of a successful provider
lookup or media download.

## Developer-only Root UAT fixture

`backend/tools/seed_metadata_catalog_dev_fixture.py` and
`backend/tools/generate_metadata_catalog_fixture.py` are explicit developer
tools, not startup hooks or production seeds. The tracked developer fixture
contains only two small marker files, never game content. The seed tool copies
them only to an explicit developer target and creates only missing local
Cyberpunk 2077 (`1091500`) and Phantom Liberty component (`2138330`) seed rows.
It never replaces an existing ROM identity, provider payload, or manual
metadata. A normal installation does not invoke either command.

The package tool generates deterministic JSON manifests and JSONL shards with
those platform-scoped public identifiers. Its German and English descriptions
are original ZA fixture text, never copied provider content. Neither tool
contacts a provider or downloads media.

The stored seed tool remains available for deliberate developer fixture work;
it is not part of Dev or production startup. The current retained Dev library
contains the Windows Cyberpunk 2077 record and the Phantom Liberty component
used below. Its two tracked marker files are copied only into the existing,
ignored Dev source bind at `Games/win/roms/Cyberpunk 2077/`, so the read-only
container mount can scan the established `win/roms` layout. This is deliberate
UAT setup, not a bootstrap, scan configuration, or production-library write.

The versioned, ready-to-upload fixture packages are in the canonical checkout:

- `/home/d1sk/pc-game-download-portal/backend/romm_test/metadata_catalog_dev/catalog_packages/snapshot/`
- `/home/d1sk/pc-game-download-portal/backend/romm_test/metadata_catalog_dev/catalog_packages/update/`
- `/home/d1sk/pc-game-download-portal/backend/romm_test/metadata_catalog_dev/catalog_packages/tombstone/`
- `/home/d1sk/pc-game-download-portal/backend/romm_test/metadata_catalog_dev/catalog_packages/ambiguous/`

Each directory contains the explicitly named `manifest.json` and
`entries-00001.jsonl` pair. They are versioned fixture data with original ZA
texts, not provider exports or personal library data. The generator remains
available when a fresh copy of the same deterministic package bytes is needed:

```bash
cd backend
uv run python tools/generate_metadata_catalog_fixture.py "$TMPDIR/za-catalog-uat"
```

The output is for the protected Metadata Sources operator flow only. A catalog
link can appear only when an existing local Windows ROM already has the matching
Steam identifier, so importing it cannot create or mutate a personal game.

### Root live-UAT reproduction

Use the versioned directories above, rather than creating a personal-library
copy. The generator produces byte-equivalent package variants under an
approved temporary UAT area when required.

Root's browser sequence is:

1. Open **Account menu > Metadata sources** as an administrator. Select the
   clearly labelled manifest and JSONL shard from `snapshot`, then choose
   **Upload**. Wait for the visible staged and verified state and check that
   the source is local and `za.fixture`.
2. Choose **Activate** deliberately. Re-import the exact snapshot and confirm
   that the existing generation is not duplicated.
3. Open the existing Windows Cyberpunk 2077 record. It carries Steam ID
   `1091500`; its separate Phantom Liberty component carries `2138330`. Run
   the normal existing scan/refresh flow and confirm
   that the catalog is an optional source, not a newly created library game.
   Switch between German and English and inspect the displayed provenance.
4. Add a local German description, save it, then return to the resolved view.
   The local value must win. Clear it through the existing editor and confirm
   that the catalog fallback becomes available again.
5. In the visible developer curation area, select one existing target. Create
   a draft, explicitly choose original fixture provenance and rights for each
   included field, inspect excluded fields, and export locally. Download the
   visible `manifest.json` control and every visible JSONL shard control, then
   re-import those downloaded files to confirm a complete V1 package.
6. Import `update` only after `snapshot` is active. Inspect and activate it,
   then use the explicit rollback action to return to `snapshot`. The updated
   original text changes only after activation; a local override still wins.
7. For newly generated bound fixtures, activate `update` again before importing
   `tombstone`; that delta names `update` as its exact base. The explicit delta
   withdraws Phantom Liberty without treating an omitted delta identity as a
   deletion. Roll back to the verified snapshot before the next scenario.
8. Before the ambiguity case, explicitly remove or reject the existing local
   catalog link from the visible **Community metadata catalog** card on the
   Cyberpunk overview. Confirm the displayed namespace and catalog ID, choose
   **Remove**, and confirm the decision. Import and activate `ambiguous`, then
   run the ordinary local scan. It deliberately offers two platform-scoped
   catalog entries for Steam ID `1091500`; the overview must show **Not linked**
   and the cleared link must remain unassigned until an administrator makes an
   explicit choice. It must never silently select the Ultimate Edition
   candidate.
