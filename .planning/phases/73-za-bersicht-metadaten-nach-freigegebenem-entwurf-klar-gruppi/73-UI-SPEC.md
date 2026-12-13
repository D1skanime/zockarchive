---
phase: 73
slug: za-bersicht-metadaten-nach-freigegebenem-entwurf-klar-gruppi
status: approved
shadcn_initialized: false
preset: none
created: 2026-12-13
---

# Phase 73 - UI Design Contract

> Visual and interaction contract for the approved clear grouping of existing
> metadata in the v2 Game Details Overview tab. The absent reference HTML is
> not an implementation source. `73-CONTEXT.md` and the existing v2 Overview
> components are authoritative.

## Design System

| Property | Value |
|---|---|
| Tool | none, existing RomM v2 design system |
| Preset | not applicable |
| Component library | Vue 3, Vuetify wrappers, and existing v2 `ZA*` primitives |
| Icon library | Material Design Icons through existing `ZAIcon` and `ZATooltip` |
| Font | `var(--r-font-family-sans)`, inherited from v2 tokens |

This is a Vue/Vuetify token system, not a React shadcn project. Reuse
`OverviewTab`, `InfoGrid`, `AgeRatingBadges`, `PlayerCountBadge`, the existing
responsive breakpoint attributes, and semantic v2 tokens. No new primitive,
registry block, raw color literal, or broad primitive refactor is allowed.

## Approved Overview Composition

The existing resolved description remains ahead of this metadata composition.
Show a group only when it has at least one existing value. Do not manufacture
empty rows, placeholder chips, normalized values, or merged company roles.

| Order | Group | Existing content and presentation |
|---:|---|---|
| 1 | Spielinformationen | Platform-appropriate release information, revision, last played, player count, game modes, and other available base facts. Present desktop facts as aligned label-value rows; retain existing semantic badge widgets. |
| 2 | Genre und Themen | Existing genres and themes as their existing filterable, wrapping chips. Preserve each chip's filter destination and natural reading order. |
| 3 | Entwicklung und Spielwelt | Main developer, publishers, other companies, franchises, and collections. Each role remains separately labelled; values must never be merged, dropped, or relabelled. Existing supported filter links remain links. |
| 4 | Altersfreigaben | Existing regional/category rating badges, retaining provider-logo, tooltip, alt-text, and text-chip fallback behavior. |

Keep source order within every existing metadata field. The implementation may
recompose `OverviewTab` and its focused presentation components only to make
these four labelled groups clear. Existing unrelated Overview sections retain
their current order and appearance.

### Age-rating disclosure

- Keep the currently primary ratings visible together in `Altersfreigaben`.
  Further regional ratings are hidden behind one localized, keyboard-reachable
  disclose control only when such ratings exist.
- The control uses its existing collapsed/expanded semantics, exposes its
  state to assistive technology, and retains normal keyboard, touch, pointer,
  and gamepad activation. Expanding reveals the remaining original badges in
  their preserved region/category association and source order; it never
  replaces or deletes a rating.
- Logo loading failure continues to yield the visible shield-and-text fallback.
  Tooltip text and image `alt` text continue to identify category and rating.

## Responsive and Input Contract

| Viewport band | Required presentation |
|---|---|
| `>= 900px` | Preserve the Game Details two-column page frame. Within each populated metadata group, use legible, aligned label-value rows and a group heading. Chips and rating badges wrap inside their value area without clipping or overlap. |
| `< 900px` (`detail-stacked`) | Preserve the same group and field DOM order after the existing stacked page transition. Rows may stack label before value when their available inline size is insufficient. Chips and badges wrap naturally and stay within the viewport. |
| `< 600px` | Keep the existing page gutter and one-column flow. Do not introduce horizontal page overflow, clipped values, hidden focus targets, or a competing local gutter. |

All existing links, badges, tooltips, and the disclosure control remain
operable with mouse, touch, keyboard, and gamepad. Preserve natural focus
order: group heading is non-interactive, then its field links or controls;
the additional-ratings control precedes only the ratings it reveals.

## Spacing Scale

Use existing v2 tokens only. Declared values are multiples of four.

| Token | Value | Usage |
|---|---:|---|
| `--r-space-1` | 4px | icon gaps and compact inline padding |
| `--r-space-2` | 8px | heading-to-content and compact chip gaps |
| `--r-space-4` | 16px | aligned-row label/value separation |
| `--r-space-6` | 24px | group internal separation where required |
| `--r-space-8` | 32px | separation between populated metadata groups |
| `--r-space-12` | 48px | inherited major page-level separation only |

Exceptions: existing `44px` age-rating image and `--r-touch-target` sizing are
retained accessibility footprints, not new scale values.

## Typography

Use existing v2 tokenized typography. This phase declares only regular (400)
and bold (700) weights for the new group hierarchy; focused existing widgets
keep their established internal typography unchanged.

| Role | Size | Weight | Line Height |
|---|---:|---:|---:|
| Group and field label | 10.5px (`--r-font-size-xs`) | 700 | 1.4 |
| Chip and compact badge text | 11.5px (`--r-font-size-sm`) | 400 | 1.4 |
| Metadata value | 13px (`--r-font-size-md`) | 400 | 1.4 |
| Existing description body | 14.5px (`--r-font-size-lg`) | 400 | 1.7 |

## Color

All values are existing theme tokens and work in both light and dark modes.

| Role | Value | Usage |
|---|---|---|
| Dominant (60%) | `var(--r-color-bg)` | existing page background and base surface |
| Secondary (30%) | `var(--r-color-surface)`, `var(--r-color-border)` | existing chips, badges, and group boundaries |
| Accent (10%) | `var(--r-color-brand-primary)` | existing filter-chip hover/focus and selected interactive states only |
| Destructive | `var(--r-color-danger)` | no destructive control is introduced |

Accent is reserved for existing interactive filter and focus feedback. Group
headings, static metadata, rating logos, and disclosure rest state use
semantic foreground and border tokens, not accent decoration.

## Copywriting Contract

No new user-facing data wording is introduced. Reuse existing localized ROM
labels and visible values. Use `rom.age-ratings` for the rating group and
compose the disclosure accessible name from `common.expand` or
`common.collapse` plus that existing localized rating label. Reuse the existing
localized labels for all other fields. Do not add, rename, or edit locale keys
or locale files.

| Element | Copy |
|---|---|
| Primary CTA | none introduced; existing Overview actions remain unchanged |
| Group labels | Existing localized field labels; `rom.age-ratings` names the rating group. No new group-label key is introduced. |
| Disclosure | `common.expand` plus the existing localized `rom.age-ratings` label when collapsed, `common.collapse` plus that label when expanded. No new disclosure key is introduced. |
| Empty state heading | none; omit an individual group with no existing content |
| Empty state body | none; do not replace absent metadata with explanatory copy |
| Error state | retain existing image fallback and Overview loading/error behavior; add no new error copy |
| Destructive confirmation | none |

## Scope Fences and Handoff

- Do not change metadata ownership, API shapes, mappings, loading, edit flows,
  database data, filters, or the current regional/category association.
- Do not change the game header, Hero, cover, logo, background or transition,
  screenshots/artwork, media management, other tabs, navigation, buttons,
  downloads, providers, scanners, or RA/files cleanup. Do not rename tabs.
- Do not add tests, Storybook stories, browser automation, provider calls,
  test data, containers, or a separate UAT server before live UAT. The
  implementation handoff identifies grouping changes separately from any
  visual-only component restructuring that must look unchanged.
- Update the Game Details entry in `docs/FRONTEND_ARCHITECTURE.md` to name
  the Overview-only grouping ownership and preserved rating disclosure, without
  representing phase history as domain behavior.

## Registry Safety

| Registry | Blocks Used | Safety Gate |
|---|---|---|
| none | none | not applicable |

## Checker Sign-Off

- [x] Dimension 1 Copywriting: PASS
- [x] Dimension 2 Visuals: PASS
- [x] Dimension 3 Color: PASS
- [x] Dimension 4 Typography: PASS
- [x] Dimension 5 Spacing: PASS
- [x] Dimension 6 Registry Safety: PASS

**Approval:** approved 2026-12-13
