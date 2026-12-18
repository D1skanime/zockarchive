---
quick_id: 261218-l1u
job_id: 261218-2915
phase: 77
status: complete
---

# Summary: second Live-UAT remediation

## Implemented

- The catalog-to-manifest resolver now accepts both the full mapped ROM path
  and the game-directory catalog path. For the existing Dev fixture, ROM 7073
  file 169 resolves to `Extra/Reference.pdf`, the persisted member path, rather
  than falling back to a bare filename. Assignment and unassignment still only
  mutate the durable category, never source bytes.
- Files-tab assignment failures use a localized manual-assignment message.
- Prepared groups retain their collapsed disclosure and individual choice, and
  now expose a direct, indeterminate-aware group checkbox beside it. The footer
  explicitly adds the selected files to the existing queue.
- The global queue is reachable through the top navigation and account menu.
  Group headers show an expand indicator, localized file count and total size;
  compact removal actions remain source-safe. Entry details show the prepared
  category and one honest handoff status.
- The opaque tab-rail fade was removed, so it cannot paint a dark edge over a
  game-detail background.

## Verification

- The running Dev app's OpenAPI schema exposes the queue category field. The
  frontend generated model contains that field, while unrelated local generator
  formatting drift was discarded.
- A read-only application-context check resolved ROM 7073/file 169 to
  `Extra/Reference.pdf`. No manual database update, source-file mutation,
  provider request, production action, container recreation, or new test ran.
- Backend compilation, frontend typecheck, production build, locale parity,
  locale sorting and whitespace checks pass. The build retains only its known
  CSS `:deep`, large-chunk, and third-party PDF `eval` warnings.

## Root Live-UAT handoff

Root owns the authenticated desktop and mobile click-through. This task does
not claim a passed Live-UAT result. Recheck ROM 7073 manual assignment, viewer,
removal and reassignment; the direct collapsed group checkbox and queue footer;
the `/downloads` entries through both navigation links; and the tab rail at
desktop and mobile widths.
