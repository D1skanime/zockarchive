# Catalog search indexing candidate

Status: initial implementation and small isolated observations; not scale verified.
The protected title-index preparation route and activation scheduling build the
index. Do not claim the scale contract until recovery, database and concurrency
evidence covers the complete workflow.

A possible portable index stores an NFKC-casefolded title once per generation
entry and distinct one-, two- and three-codepoint grams keyed by generation,
gram and entry ID. It must include short terms and non-Latin characters; exact
provider ID search remains a separate indexed branch. A final normalized
substring condition checks candidates. Both branches apply identical namespace,
generation, platform, provider, locale and contribution-status predicates, order
by entry ID, and fetch at most page size plus one before their server-side merge.
The browser never receives the candidate set. The provider branch needs an index
on value and entry ID when no provider is supplied.

An asynchronous builder needs durable generation, last entry, within-entry gram
position, state and failure metadata. Transactions cap both generated grams and
bytes, because a 700-character title can expand substantially under Unicode
normalization. The index is visible only when all active entries are committed;
interrupted work resumes without duplicates. Existing active generations need an
explicit protected preparation/retry path, and activation/rollback must schedule
preparation without changing their own atomic result. Search with a nonempty query
must expose unavailable/building state until the matching complete index exists,
not silently fall back to a generation-wide substring scan.

Open review points: duplicate identifiers and stable merge cursors under concurrent
generation switches; queue recovery; disk and write amplification; migration time
on real existing generations; authorization changes during work. Small isolated
MariaDB, PostgreSQL and SQLite observations are recorded in 92-RESEARCH.md, but
100000/500000 runs remain separately gated. The design is not yet accepted as a
complete performance or operational contract.
