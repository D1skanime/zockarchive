---
id: 261216-cqd
title: Gate18 final validation contracts
status: complete
---

# Summary

Gate18's generic Vitest report was a parser symptom: five suites failed during
module evaluation before they produced assertion results. The tests now provide
the explicit IndexedDB journal boundary mock required by the browser queue and
preserve Vue Router and Pinia dependencies used at import time. The legacy
DownloadManager test was replaced with its current wrapper responsibility,
rather than retaining checks for retired history behavior.

Backend fixtures now model strict reusable source-version evidence, the
invalidation callback, and the asynchronous block-verified lease. Test cleanup
removes manifest children in foreign-key-safe order. Range, stale-source, lazy
verification, ownership, and large-value representation assertions remain
direct and current; no production behavior was changed.

## Verification

- `npm exec vitest run` for the five previously blocked frontend files: 76 passed.
- `npm run typecheck`: passed.
- Disposable `phase34.py backend --dialect mariadb` for the three affected
  backend files: 160 tests, 0 failures, 0 errors, 1 existing root-only skip.
- `git diff --check`: passed.

No full regression, browser stack, Dev reset, or product change was run.
