---
phase: 93
slug: za-schnellscan-hierarchische-sammlungserkennung-und-kontextb
status: draft
shadcn_initialized: false
preset: none
created: 2026-12-30
---

# Phase 93: UI Design Contract

**Scope update:** Legacy correction and rollback are deferred to a separate follow-up. References to correction and rollback below are historical and must not be implemented in this phase. Surface protected existing entries as unresolved conflicts.

## Design system

| Property | Contract |
| --- | --- |
| Tool | Existing Vue 3, Vuetify and ZA v2 design system; no shadcn or new registry |
| Components | `frontend/src/v2/lib` primitives and existing scan composites |
| Icons | Existing project icon conventions |
| Font | `--r-font-family-sans`; existing display font for headings |

The repository is Vue, not React/Next/Vite with shadcn components. Preserve the established v2 design system; do not initialize shadcn. v1 remains frozen. Use existing tokens and primitives rather than introducing a second visual language.

## Spacing and typography

Use 4, 8, 16, 24, 32, 48 and 64px spacing through existing utilities and tokens. Use `--r-row-pad` for responsive page gutters and `--r-touch-target` for touch controls (44px). Existing responsive gutter values are an intentional exception to the spacing scale.

| Role | Existing token | Weight | Line height |
| --- | --- | --- | --- |
| Label | `--r-font-size-sm` (11.5px) | 400 | 1.5 |
| Body | `--r-font-size-md` (13px) | 400 | 1.5 |
| Section heading | `--r-font-size-xl` (17px) | 600 | 1.2 |
| Page heading | `--r-font-size-2xl` (22px) | 600 | 1.2 |

## Color

Use the theme-resolved existing tokens, never literal colors. Dominant page background occupies approximately 60%, `--r-color-surface` cards and panels approximately 30%, and the existing theme accent approximately 10%. Reserve accent for the selected decision, primary confirmation, and focused navigation. Use `--r-color-danger` only for destructive or rollback actions and error emphasis. Status must also be conveyed by text or icon, never color alone. Both existing themes remain supported.

## Component inventory and placement

- Extend the existing protected scan flow rooted in `frontend/src/v2/views/Scan.vue` and `components/Scan/ScanViewContent.vue`; retain existing mapping and permission boundaries. Reuse `InventoryStatusSummary`, `InventoryStatusDetail`, `ScanOperationOverview`, `OperationSummary` and `OperationStatusPanel` where their contracts fit.
- Reuse `ZABtn`, `ZADialog`, `ZAChip` and other existing `@v2/lib` primitives, and the existing shared confirmation pattern. Search `lib`, `components/shared` and stories before creating anything. Keep feature-specific presentation in a focused scan composite; views compose rather than duplicate behavior.
- Do not change shared primitives unless required. Before modifying one, enumerate all call sites and record whether each must change or retain its current appearance in the phase context. No other page should change merely to accommodate this feature.
- Respect existing `useCan` checks and backend authorization. Read-only users must not receive actionable confirm, revoke or correction controls. Do not imply a client-side check grants permission.

## Interaction and state contract

Show ambiguous folders together in the existing scan/review context. Each item identifies the mapping-relative folder and platform, structural reason, scope, and preview of affected structure cases. Show remaining identity and region conflicts separately; a structure choice does not confirm a game identity or region. Provide three explicit choices: collection, single game, and later. Require a deliberate confirmation after displaying the effect; later leaves the case open. Do not suggest that a folder name alone proves a region.

Show confirmed choice, mapping scope and provenance when available, with a revoke action for authorized users. Repeating an unchanged decision has the same visible result and is not presented as new evidence. When structure changes, show that reassessment is required. Show loading, empty, error, incomplete/resumable inventory and conflict states distinctly. Never label an incomplete inventory as missing games or complete counts; identify counts as partial and offer the existing continuation/retry path when supported.

For legacy correction, present the affected existing entry, proposed children and any preserved metadata/user-data implications before confirmation. Offer rollback using the existing protected confirmation pattern, clearly describing its scope. Manually maintained entries must not be automatically split. Keep failures and unresolved conflicts visible and actionable; use existing snackbar and inline-error patterns. Avoid displaying private absolute paths in general-purpose logs or shared exports.

## Copywriting contract

Use localized strings in the existing locale workflow; German examples below describe intent, not hard-coded component text.

| Element | Copy |
| --- | --- |
| Primary action | „Entscheidung bestätigen“ |
| Choices | „Sammlung“, „Ein Spiel“, „Später“ |
| Empty heading | „Keine Ordner zur Prüfung“ |
| Empty body | „Für die aktuelle Auswahl liegen keine offenen Strukturentscheidungen vor.“ |
| Partial inventory | „Inventar unvollständig. Die angezeigten Zahlen sind vorläufig.“ |
| Changed structure | „Der Ordnerinhalt hat sich geändert. Bitte prüfe die Einordnung erneut.“ |
| Error | „Die Entscheidung konnte nicht gespeichert werden. Bitte erneut versuchen.“ |
| Revoke confirmation | „Entscheidung widerrufen? Der Ordner wird beim nächsten Inventar erneut geprüft.“ |
| Correction confirmation | „Korrektur übernehmen? Prüfe vorher die betroffenen Einträge und erhaltenen Nutzerdaten.“ |
| Rollback confirmation | „Korrektur rückgängig machen? Die Vorschau zeigt die betroffenen Einträge.“ |

## Responsive, accessibility and stories

At desktop and tablet widths retain the existing scan layout; at phone width stack reason, scope, effects and actions without horizontal clipping. Use `useBreakpoint` and `data-bp`, and `ZADialog` mobile presentation. Long folder names wrap or truncate with accessible full text. Keep linear DOM order, keyboard and gamepad navigation, visible modality-gated focus, accessible control names and 44px touch targets. Loading buttons are disabled against duplicate submissions; preserve focus after closing a dialog.

Every visible new or changed primitive and composite gets its own story in the same plan and wave, using fictitious data and normal, empty, long/many and error states. The wave composing the page includes an `Im Einsatz/` story that renders the actual v2 Scan view with mock data and authentication, in desktop, tablet and mobile states. Order relevant waves primitive, composite, page. Run the required story count at each wave and record paths, story titles and reuse in its wave report. The human inspects Storybook and browser; this agent does not open either.

## Registry safety

| Registry | Blocks used | Safety gate |
| --- | --- | --- |
| None | None | Not applicable; existing local components only |

## Human Dev UAT

In the authorized Dev environment, use the actual GB mapping root read-only and preview a bounded sample containing at least two differently or freely named folders, preferably one nested, plus direct ROMs. Confirm an unclear folder, repeat the scan and revoke the decision. Verify individual paths and decisions, partial inventory messaging, and that `DE` alone does not force region. Preview and roll back a safe legacy test entry if available. Check a separate real multidisc game remains grouped. Check desktop and mobile interaction; do not run a library-wide scan or modify NAS files. Human performs all browser checks.

## Checker sign-off

- [ ] Copywriting
- [ ] Visuals and responsive behavior
- [ ] Color and themes
- [ ] Typography
- [ ] Spacing
- [ ] Registry safety

Approval: pending.
