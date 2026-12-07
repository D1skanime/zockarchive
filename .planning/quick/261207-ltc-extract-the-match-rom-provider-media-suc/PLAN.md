---
id: 261207-ltc
status: in_progress
type: quick
---

# Match ROM provider-media message extraction

## Goal

Keep the provider-media refresh success summary while returning `MatchRomDialog.vue` to its approved line baseline.

## Tasks

1. Extract the Match ROM-specific success-message selection into the existing MatchRom feature area.
2. Replace the dialog-local formatting with the focused helper and confirm the dialog does not grow beyond 759 lines.
3. Run frontend typecheck and build only. No tests are added, changed, or run before UAT.

## Acceptance

- A match refresh still shows classified provider-media outcomes, otherwise its existing success text.
- `MatchRomDialog.vue` is at or below its main baseline of 759 lines.
- No unrelated legacy files are modified to address their acknowledged existing size.
