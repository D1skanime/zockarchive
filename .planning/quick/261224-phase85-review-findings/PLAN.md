---
status: in_progress
job_id: 261224-3ae8
phase: 85-za-lerntransfer-reale-gb-befunde-und-community-lernwissen
---

# Phase 85 review findings

## Scope

Resolve BL-01 through BL-03 and WR-01 from `85-REVIEW.md` without changing
runtime services, provider data, databases, NAS content, or tests.

## Steps

1. Define the bounded catalog-to-scan provider namespace contract, retaining
   package provenance while translating `screenscraper` to the internal `ss`
   search key and rejecting unsupported providers at the DTO boundary.
2. Enforce canonical UTC validity windows, include their next boundary in the
   read-only snapshot token, and filter inactive evidence using one UTC clock.
3. Make portable-value validation reject trimmed absolute, drive-qualified, UNC,
   and `file:` URI paths across every evidence string.
4. Narrow personal precedence to a provider-qualified, normalized-context target
   conflict, update catalog/architecture documentation, and run only static
   compile, formatting/lint, and diff checks required by this job.
