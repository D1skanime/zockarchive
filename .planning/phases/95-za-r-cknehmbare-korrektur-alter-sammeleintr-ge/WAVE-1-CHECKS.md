# Wave 1 checks: reader and cache inventory

- Inspected code commit: `467a3847a1248eb87a022c6aca040219c74a2019`.
  Phase planning files were being revised in the working tree; no production
  files were changed in this wave.
- `rg -n 'public_catalog_predicate|catalog_visibility|sync_cache|async_cache' backend/handler backend/endpoints`: exit 0, source references found. Output inspected, not stored with values.
- `test -s .planning/phases/95-za-r-cknehmbare-korrektur-alter-sammeleintr-ge/95-READER-MATRIX.md`: exit 0.
- `git diff --check`: exit 0 for tracked working-tree changes at the time of this check. Planning inventory files are ignored and require separate staged checking.
- Guard source inspection: `require_catalog_suppression_coverage` and `require_catalog_correction_fence_coverage` still unconditionally raise. This is a static observation, not a concurrency proof.
- Source findings and file/function mappings: `95-READER-MATRIX.md`. Initial unowned activity, streaming and netplay paths triggered the plan-revision gate and were assigned to revised plans 07, 05 and 06 respectively. No suppression was enabled.
- No runtime, database, Redis or browser probe was executed in this inventory wave. The proposed synthetic cases in the matrix are open, not passed. Plans 02–07 depend on these findings and must document their actual checks and substitutions. The retained Phase 94 cases have only the scope and substitutions described in its verification and referenced quick reports.
- No full suite, external service, production data, NAS, deployment, or new permanent test was used. No independently usable UI flow exists in this wave.

## Bausteine und Storybook

nichts Sichtbares: Backend-only, inventory documentation only. The central orchestrator runs the required wave counter and records its actual outcome before the next wave.

- Storybook wave counter: `ki-storybook-check za --base main --job 270101-ac35 --wave 1` passed, no visible components.
