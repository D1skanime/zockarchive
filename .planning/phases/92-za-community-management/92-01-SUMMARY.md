---
phase: 92
plan: 01
subsystem: catalog-search-coverage
provides:
  - Protected generation-scoped catalog search, paginated detail and exact-locale coverage.
  - Resumable title and coverage projections with bounded transactions.
affects: [92-02, 92-03, 92-04]
---

# Catalog search and language coverage

The protected catalog endpoints resolve an active namespace generation and bind
cursors to its projection version, filters and ordering. Title search uses an
asynchronously prepared binary gram projection and NFKC-casefolded substring
checks. Exact provider-ID candidates and title candidates are independently
bounded and merged on the server. A missing or incomplete title index is explicit.
Identifier and text details have bounded pages. Coverage counts exact stored
nonempty descriptions by active generation, platform and locale; completed builds
alone are returned. Workers pause on generation retirement and resume after retry.

The implementation was started while the plan was still a draft; its execution
is recorded here after inspecting the plan's contracts and the resulting paths.
The specific remaining phase plans have not been reviewed or completed by this
summary. Existing private field review and conflict work belongs to Plan 02 and is
not claimed complete here.

Validation used small disposable SQLite, MariaDB 11 and PostgreSQL 16 datasets,
including short and non-Latin title terms, exact provider IDs, combined filters,
50/100-row pages, a later page, query plans, a partial-index resumption and
minimal-schema Alembic upgrade/downgrade. Query counts, CPU/RSS and limitations
are recorded in 92-RESEARCH.md. Scoped Trunk, frontend typecheck, production
build and `git diff --check` passed. No test suite, browser, real NAS, provider,
production action or deployment was used. The separately gated 100000/500000
measurements, large-index build time, concurrent queue failure and real UAT remain
unverified and are not claimed by this plan.
