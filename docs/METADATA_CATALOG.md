# Community Metadata Catalog

The ZockArchive metadata catalog is an optional, installation-local projection
of curated, redistributable game metadata. It is not a ROM inventory, provider
cache, media store, or user-data export. Installing no catalog keeps the normal
library and scan behavior unchanged.

## Trust and package boundary

Version 1 accepts only UTF-8 JSON manifests and manifest-listed JSONL shards.
The importer rejects duplicate JSON keys, unknown schema fields, path traversal,
invalid UTF-8, excessive nesting, and values beyond the documented V1 limits.
Packages are staged and checked before activation. An active generation remains
available if a later import fails. Official packages must verify against an
operator-configured Ed25519 public key; a package never supplies its own trusted
key. Local/test packages remain visibly local and require an administrator's
explicit activation.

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

## Operating boundary

Catalog status and generation switching are administrator routes. They expose
bounded status only, never package paths, raw provider payloads, private keys,
or local ROM paths. Rollback explicitly selects a previously verified
generation and does not delete local links or metadata.
