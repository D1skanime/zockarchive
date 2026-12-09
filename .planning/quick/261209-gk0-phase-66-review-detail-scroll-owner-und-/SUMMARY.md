---
quick_id: 261209-gk0
title: Restore detail scroll ownership and universal Hero focus editing
status: complete
completed: 2026-12-09
---

# Detail scroll ownership and Hero focus controls restored

The document viewport is now the explicit non-PDF scroll owner for Game
Details. Right-stick input moves that viewport and previous or next ROM
navigation resets the same viewport to its top. An active PDF keeps its own
independent scroll owner and remains excluded from page scrolling.

Hero media focus editing now provides X and Y percentage sliders, a live marker
preview, and an explicit save action. Pointer placement and slider changes use
the same clamped focus pair before saving through the existing media mutation.
Reset continues to send the existing null/null mutation path.

## Verification

- `git diff --check`: passed.
- `cd frontend && npm run typecheck`: passed.

No tests, Stories, browser harnesses, Docker resources, providers, migrations,
or test suites were started.

## Documentation

No architecture-document update was required. This quick repair restores the
already documented Game Details document-scroll and owned-Hero focus contracts
without adding a new boundary or data flow.
