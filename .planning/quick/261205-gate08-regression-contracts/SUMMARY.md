# Gate 08 regression contracts summary

## Outcome

Resolved the Phase 59 full-regression failures without reducing test coverage.
The shared IGDB provider-media contract now represents both current native-ID
items and historical URL-only snapshots. This preserves response compatibility
and the URL-derived suppression identity until a provider refresh supplies
native IDs.

## Classification and implementation

`ROOT-CAUSE.md` records every failed family. The confirmed product defect was
the URL-only response incompatibility. The remaining failures were stale test
seams, mocks, or explicit locale-baseline changes after the accepted feature.
The scanner test now follows the retained-inventory flow, PC automation proves
that it receives the final post-write row, and the extracted artwork composable
has direct behavior coverage.

## Verification

- Isolated MariaDB runner: 247 tests, 0 failures, 0 errors.
- Focused Vitest selection: 96 tests, 0 failures.
- `npm run typecheck`: passed.
- Scoped Trunk: no new issues, one pre-existing issue reported by Trunk.
- Independent review: one regression-test precision finding, resolved by
  asserting the complete normalized URL hash.

The configured OpenAPI generator could not reach its local endpoint because no
backend API was running. The checked-in generated union was aligned with the
backend response contract and validated by TypeScript. The authoritative full
regression remains for ki-run; no browser UAT, merge, push, release, or external
provider request was performed here.
