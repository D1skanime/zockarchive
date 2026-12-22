# Community Metadata Catalog

The ZockArchive metadata catalog is an optional, installation-local projection
of curated, redistributable game metadata. It is not a ROM inventory, provider
cache, media store, or user-data export. Installing no catalog keeps the normal
library and scan behavior unchanged.

## Trust and package boundary

Version 1 accepts only UTF-8 JSON manifests and manifest-listed JSONL shards.
The importer rejects duplicate JSON keys, unknown schema fields, path traversal,
invalid UTF-8, excessive nesting, and values beyond the documented V1 limits.
Packages are written to a bounded owned temporary job area and queued for
validation before activation. The request returns job status immediately; the
worker reports queued, running, staged, or failed state without a server path.
An active generation remains
available if a later import fails. Official packages must verify against an
operator-configured Ed25519 public key; a package never supplies its own trusted
key. Local/test packages remain visibly local and require an administrator's
explicit activation.

The deployment owns the two optional environment keys
`METADATA_CATALOG_CURATION_ENABLED` and
`METADATA_CATALOG_TRUSTED_PUBLIC_KEY`. Their values are configured through the
runtime deployment, not through a checked-in environment file. The former is
disabled by default. The latter is public verification material only; private
signing material is never part of ZA.

The first production publication, publisher key, data licence, and external
source permissions remain decisions outside this repository. Fixtures must use
invented or otherwise explicitly redistributable data.

## Local ownership and resolution

Catalog identities consist of a namespace plus a stable catalog ID. Links point
only to already present ROMs or components and never create files, games, DLCs,
downloads, provider requests, or learning events. A link can be accepted,
rejected, or inactive. Identifier matching is platform-contextual and title
similarity alone does not create a link.

Explicit local values win over catalog values, which win over provider values.
Missing catalog fields never clear lower-priority data. Local exact/base locale
text is selected before catalog exact/base text and then provider text; English
fallback uses the same source priority. Clearing an existing local description
continues to remove its override and allows fallback.

ROM detail responses expose this read-only effective projection with its source,
requested and resolved locale, plus the catalog revision when catalog text won.
The projection reads only an accepted local link and the active generation in
the same namespace. It never writes local metadata or provider payloads.

Delta packages are a declared package mode. An omitted identity is not a
deletion; a withdrawal has to be a tombstone for the same stable identity.
Neither a tombstone nor a rollback silently repoints a local link at another
identity.

## Curation boundary

The curation endpoints are available only to an administrator on a developer
installation that enables the curation setting. A draft selects exactly one
existing ROM or component, receives a stable generated catalog identity, and
keeps each proposed field's provenance and rights confirmation separately.
Selecting the same namespace and exact local target again reuses that draft and
its catalog identity. A distinct namespace or ROM/component remains distinct.
Only rights-confirmed draft fields may be projected into the positive catalog
DTO. An unresolved field is excluded without blocking separately confirmed
fields in the same draft. Provider payloads, media, paths, user data, notes,
learning events, and unknown nested values have no projection.

The Metadata Sources settings surface shows bounded generation state together
with release namespace, source label, and local-versus-official trust before a
deliberate activation. It does not expose package upload from an
untrusted browser, source credentials, or a public contribution flow.

## Operating boundary

Catalog status and generation switching are administrator routes. They expose
bounded status only, never package paths, raw provider payloads, private keys,
or local ROM paths. Rollback explicitly selects a previously verified
generation and does not delete local links or metadata.

## Developer-only Root UAT fixture

`backend/tools/generate_metadata_catalog_fixture.py` is an explicit developer
tool, not a startup hook or a production seed. It generates a deterministic
JSON manifest and JSONL shard using public Steam identifiers for Cyberpunk 2077
and its Phantom Liberty expansion. The German and English descriptions are
original ZA fixture text, never copied provider content. It performs no
network requests and creates no library games, ROM files, components, or
provider metadata.

From `backend/`, generate a local package with:

```bash
uv run python tools/generate_metadata_catalog_fixture.py /safe/local/output
```

The output is for the protected Metadata Sources operator flow only. A catalog
link can appear only when an existing local Windows ROM already has the matching
Steam identifier, so importing it cannot create or mutate a personal game.

### Root live-UAT reproduction

Generate separate packages by choosing distinct release IDs. Keep the generated
directories in the approved temporary UAT area, rather than committing package
bytes or placing them in a user library.

```bash
cd backend
uv run python tools/generate_metadata_catalog_fixture.py "$TMPDIR/za-catalog-uat/snapshot" --release uat-cyberpunk-snapshot-1
uv run python tools/generate_metadata_catalog_fixture.py "$TMPDIR/za-catalog-uat/update" --release uat-cyberpunk-update-2
```

Root's browser sequence is:

1. Open **Account menu > Metadata sources** as an administrator. Select the
   clearly labelled manifest and JSONL shard from `snapshot`, then choose
   **Upload**. Wait for the visible staged and verified state and check that
   the source is local and `za.fixture`.
2. Choose **Activate** deliberately. Re-import the exact snapshot and confirm
   that the existing generation is not duplicated.
3. Open the existing Windows Cyberpunk 2077 record. If it already carries
   Steam ID `1091500`, run the normal existing scan/refresh flow and confirm
   that the catalog is an optional source, not a newly created library game.
   Switch between German and English and inspect the displayed provenance.
4. Add a local German description, save it, then return to the resolved view.
   The local value must win. Clear it through the existing editor and confirm
   that the catalog fallback becomes available again.
5. In the visible developer curation area, select one existing target. Create
   a draft, explicitly choose original fixture provenance and rights for each
   included field, inspect excluded fields, and export locally. Re-import its
   manifest and every downloaded shard to confirm a complete V1 package.
6. Import `update`, inspect it before activation, activate it only after the
   visible local trust/source information is correct, then use the explicit
   rollback action to return to `snapshot`. Rejection or ambiguity must leave
   the local link inactive rather than silently choosing a different entry.

The fixture generator currently supplies deterministic snapshot and update
inputs. Tombstone and ambiguous-identifier packages remain manual operator
fixtures until their dedicated generator mode is added; do not fabricate them
from provider data or modify a personal library to emulate them.
