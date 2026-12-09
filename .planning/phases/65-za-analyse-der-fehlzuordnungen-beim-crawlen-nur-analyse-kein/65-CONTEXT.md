# Phase 65: Crawler metadata mismatch analysis - Context

**Gathered:** 2026-12-09
**Status:** Ready for planning
**Mode:** Autonomous, user-supplied requirements are locked decisions
**ki-run job:** `261209-3003`
**Phase binding:** `.planning/ki-run/261209-3003.json` binds this job to
`.planning/phases/65-za-analyse-der-fehlzuordnungen-beim-crawlen-nur-analyse-kein`.

<domain>
## Phase Boundary

Produce a German, evidence-based report on where the current crawler assigns
folders and files to the wrong game, or no game. The work is read-only against
the permanent `pgdp` development stack and source tree. It ends with a ranked
follow-up proposal. It does not change product code, database records, games,
media, configuration, or external services.

</domain>

<decisions>
## Implementation Decisions

### Evidence and privacy
- Query the permanent development stack only through read-only SQL statements.
- Do not print or save environment values, Compose configuration, Docker inspect
  output, credentials, or database connection strings.
- Record reproducible query shapes, row counts, and anonymized or non-sensitive
  examples in the report.
- Do not call external metadata providers. Existing local records and source
  code are the evidence base.

### Analysis scope
- Inventory every implemented name-to-entry decision point with file and line,
  algorithm, threshold, and tie or uncertainty behavior.
- Derive manual-correction evidence from durable data rather than assuming a
  marker exists, and state the discovered indicator and its limitations.
- Classify observed failures into the requested cause categories and provide
  frequencies. State explicitly when a category cannot be measured.
- Measure cross-provider identifiers that could confirm each other and whether
  the current code consumes them.

### Recommendation
- Compare learned corrections, sequel/edition recognition, and deterministic
  multi-signal confidence using measured cases and coarse implementation effort.
- Include a deterministic Bayesian sketch with priors, evidence combination,
  minimum evidence, and three outcomes: automatic association, suggestion, or
  unresolved.
- Compare current `difflib` and `strsimpy` results to `rapidfuzz` on a local,
  representative sample only. Do not alter dependencies.
- Propose a small follow-up phase, including scope and human acceptance checks,
  without implementing it.

### the agent's Discretion
- Choose the SQL joins, sample size, anonymization, and analysis script format
  needed to make the report reproducible without modifying durable resources.
- Use at most two execution plans and no test suite or browser work.

</decisions>

<code_context>
## Existing Code Insights

### Reusable Assets
- `backend/handler/metadata/metadata_search.py` provides shared normalization
  and Jaro-Winkler matching for metadata handlers.
- `backend/handler/metadata/pc_match_handler.py` contains PC candidate ranking
  based on `difflib.SequenceMatcher`.
- Provider handlers under `backend/handler/metadata/` call the shared matcher
  or implement provider-specific exact-ID paths.

### Established Patterns
- Provider metadata and PC scanning are separate pipelines, with manual match
  routes and persisted provider IDs as the likely correction evidence.

### Integration Points
- This phase is documentation-only. The report belongs in `docs/analysis/` and
  the planning artifacts document its evidence and verification.

</code_context>

<specifics>
## Specific Ideas

The report must contain file:line references, query descriptions and numbers,
and must identify unmeasurable claims rather than filling gaps with guesses.

</specifics>

<deferred>
## Deferred Ideas

All matching algorithm, schema, provider, and UI changes are deliberately
deferred to a follow-up assignment.

</deferred>
