---
quick_id: 261201-jpy
title: Update accepted Scan selector Storybook coverage
status: planned
created: 2026-12-01
---

# Quick Task 261201-jpy: Update accepted Scan selector Storybook coverage

## Goal

Document the human-accepted Scan selector behavior in existing Storybook
conventions without changing the product UI or creating a parallel selector.

## Scope and acceptance criteria

1. The ZASelect stories expose the named multi-selection-list mode with a
   stacked label, outlined field, and per-entry remove action.
2. A Scan composition story uses the real PlatformSelect, ScanProviderChip,
   and ZASelect components to show platform, provider, and scan-type fields.
   It includes regular and compact viewport variants with readable selected
   names, full outlined activators, labels, and chevrons.
3. The typed Storybook composition inventory and frontend architecture
   documentation identify the Scan selector composition and manual interaction
   expectations. No product component behavior changes.
4. Run TypeScript checking, scoped formatting/lint, and the Storybook build.
   Do not add or run tests or browser automation before the next human UAT.

## Tasks

### 1. Align the primitive story with the accepted selected-list contract

**Files:** `frontend/src/v2/lib/forms/ZASelect/ZASelect.stories.ts`

**Action:** Replace the Scan-relevant multi-select example with the existing
`selected-list` option and label/activator props, preserving other generic
selection examples.

**Verify:** The story compiles and visibly documents named rows and targeted
per-item removal through the real primitive.

### 2. Add a real Scan selector composition story and catalog metadata

**Files:** `frontend/src/v2/components/Scan/ScanSelectors.stories.ts`,
`frontend/src/v2/storybook/compositionInventory.ts`

**Action:** Compose the existing PlatformSelect, ScanProviderChip, and
ZASelect components with representative typed fixtures. Include normal and
compact forms of the actual platform, provider, and scan-type field patterns.

**Verify:** The composition is listed in the typed Storybook inventory and
does not introduce a product component or alternate selection implementation.

### 3. Document and verify the catalog update

**Files:** `docs/FRONTEND_ARCHITECTURE.md`,
`.planning/STATE.md`,
`.planning/quick/261201-jpy-update-existing-storybook-coverage-for-t/261201-jpy-SUMMARY.md`

**Action:** Describe the Scan selector Storybook composition as a review
surface for the shared contract, run the permitted static/build checks, record
their actual results and the browser-verification limitation, then update the
quick-task state.

**Verify:** Typecheck, scoped formatting/lint, and Storybook build pass. The
summary clearly separates build evidence from the user-owned browser UAT.
