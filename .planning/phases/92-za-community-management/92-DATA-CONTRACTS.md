# Phase 92 data contracts: implementation and review status

## Existing authority and identity

Each catalog generation belongs to a release and namespace. The activation code
selects an active generation within a namespace, so every search and aggregate must
bind both namespace and generation. CatalogEntry.id is a generation-local database
key; catalog_id is the stable catalog identity. CatalogEntry.revision is the imported
entry revision. Neither substitutes for an editorial field revision. Draft and field
rows inherit created_at/updated_at. The implemented migration adds field revisions
and events for subsequent changes; pre-existing rows have no reconstructed review
history. The community evidence record has a revision, validity interval,
state and provenance. Its original_context is private-sensitive and must not be
returned directly to an editorial list.

Existing curation endpoints enforce USERS_READ/USERS_WRITE and the deployment flag
plus optional owner restriction. Existing import and generation routes have their
own scopes and must continue to work on ordinary installations. Official publisher
signing is a separate authority, not implied by write access to drafts.

## Catalog list

Input: namespace (required), active generation resolved server-side; optional title
or provider-ID search, platform, provider, exact locale, presence and available
review state; bounded sort and cursor. A cursor carries generation, normalized
filters, sort and last sort value plus unique entry ID. It must be rejected on a
filter or generation mismatch. Rows return stable catalog identity, entry revision,
title, platform and bounded page-derived identifier/text summaries, each with
source when present. The generation ID and community projection version accompany
the result. Details are independently paginated. Missing generation and no matches
are different states. No frontend ID list is needed for all-filtered selection.

Exact provider-ID lookup and title search have different index behavior. Substring
search cannot be assumed index-backed. SQL plans must be measured for each supported
database and query pattern, including late navigation. Identifier and text filters
use correlated existence predicates to avoid duplicate entries; batch-load related
records for the page, with explicit limits or separate detail pagination.

## Coverage projection

Key the coverage snapshot by namespace, generation, platform and exact locale.
Record total eligible active entries, entries with stored nonempty description,
calculation time, projection version and build status. en_GB and en_US remain
independent; UI fallback never changes the numerator. A completed snapshot is
published atomically, built in bounded background batches, and never recalculated
on a dashboard request. On generation change expose unavailable/stale until the
matching snapshot is ready. Empty platform and null platform have explicit semantics.
The source dataset, count conditions, timestamp and limitations must be visible.

## Editorial records

Draft fields are existing private contributions. An editorial record needs a stable
field identity, monotonic revision, explicit editorial state and append-only actor,
action and timestamp events. Current and proposed values, source, rights status and
technical validation are distinct. Update and review require expected revision in
the same transaction. Imported historical data has unknown review history and must
not be presented as approved. Existing unversioned writes must not bypass revision
tracking; update their write path to increment the revision and invalidate pending
previews. Conflict records need an explicit category and evidenced basis. Identity
and provider-ID decisions remain individual; unknown risk stays unknown.

## Review status

The implementation provides ID- and date-ordered contribution pages,
generation-scoped catalog search and coverage, event-backed individual review,
and field comparisons when a current value exists. Existing-field writes require
an expected revision; an absent field accepts revision zero or an omitted
revision. The shared contribution predicate now drives a resumable selection worker. The
conflict overview combines recorded evidence, identity candidates and explicit
description disputes; bounded possible local consequences are available only
with the required administrator and ROM-read authority. Recipient reach remains
unknown. Publication contracts remain incomplete. These are partial contracts,
not a claim that the phase is complete.

The catalog's `contribution_status` filter means that at least one associated
draft field has the specified editorial state. It does not certify the catalog
identity. The filter and normalized request are part of the cursor. Mutable
contribution states can change between independent page requests; a later
filter-wide selection must independently validate membership and revisions.

Small disposable MariaDB and PostgreSQL migration and query observations are
recorded in RESEARCH.md. Remaining request and response schemas, worker recovery,
concurrent authorization and update paths still need review. The 100000/500000
scale runs remain separately gated.

## Editorial selection draft

The selection aggregate is separate from ROM review. It stores a creator,
optional client-token identity, namespace, active generation and projection
version, target kind, filter, mode, permission digest, revision, durable cursor
and progress. Items contain only a server-local source ID, checked source
revision, exclusion and processing outcome. A filter-wide request must not send
the matching ID set. A page/explicit membership request is bounded. Deleting the
account deletes its selection; deleting its client token invalidates authority
without deleting an audit trail. The access path, worker, bidirectional membership validation, preview, task
creation and guarded task reversal exist for review and translation tasks.
The later publisher workflow can prepare an unsigned package from a checked
preview; signing remains external. Account and token authorization, generation
changes, privacy, concurrent source changes and bounded resource use remain
verification requirements.


## Package publication contract

A prepared package must bind one actor/credential, a stored selection revision,
its individual checked field revisions, the active base generation and projection,
the base manifest digest and the proposed target release sequence. A preview is
not an approval. A publisher must be an administrator and the explicitly configured
curation owner; ordinary editorial write permission does not grant publishing.
Before producing export bytes, the system must recheck publisher authority, base,
selection membership and every included revision, reject stale previews, and
include only individually approved fields with confirmed distribution rights.
A learning-evidence field additionally requires the separate public-context
confirmation; approval must never mutate the learning projection.

The preview and eventual detail need bounded paged records of additions, changes,
explicit withdrawals and excluded conflicts/unapproved entries with actual field,
platform and language values, without copying private source contexts. Unrecorded
publisher identity, old events and external recipient reach remain unknown.
Production, signing-key custody and the 100000/500000 runs stay outside this job.
The importer checks new signed delta base digests and sequence at staging and
rechecks the digest at activation. Publisher preparation and its protected
preview exist separately. Imported package history is read-only and historical
packages have no reconstructed per-field change records.

## Current continuation and review

The detailed identity, state, transaction, authority, evidence, manifest and
capacity contracts and their review status are in [92-REVIEW-CONTRACTS.md](92-REVIEW-CONTRACTS.md).
They supersede earlier prospective and incomplete statements above wherever the
implementation has advanced. Prepared publication, bounded selection retention,
and indexed withdrawal lookup exist. The human Dev handoff, hard worker resource
limits and separately gated large-capacity measurements remain distinct.
The search baseline is [92-SEARCH-CONTRACT.md](92-SEARCH-CONTRACT.md).
