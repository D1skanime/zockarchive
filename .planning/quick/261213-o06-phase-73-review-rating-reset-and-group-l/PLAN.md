---
quick_id: 261213-o06
slug: phase-73-review-rating-reset-and-group-l
status: in_progress
---

# Phase 73 Review Fix: Rating Reset and Group Label

Correct the two Phase 73 review findings within the existing v2 Game Details
Overview surface. Reset age-rating disclosure whenever the displayed ROM changes
and label the metadata group with the existing localized terms that cover
companies, franchises, and collections. No locale, API, data, browser, or test
work is in scope.

## Tasks

1. Watch the displayed ROM identity in `AgeRatingBadges` and collapse
   supplemental ratings after a ROM change.
2. Replace the incomplete metadata-group heading composition in `OverviewTab`
   with existing localized labels that accurately cover its contents.
3. Run the allowed frontend typecheck and inspect the focused diff.

## Decomposition Review

`OverviewTab.vue` is 774 lines. This quick fix changes only two local reactive
or presentation expressions. Extracting a metadata-group composite now would
expand the review-fix scope and introduce interface churn before UAT. The file
continues to own the Overview composition; a future focused extraction boundary
is the four-group metadata block and its group-presence predicates.

## Documentation

No architecture documentation changes are needed because neither component
responsibility nor data flow changes. The quick-task summary records the state
reset invariant and decomposition review.

## Verification

- `npm run typecheck` from `frontend/`
- Focused `git diff --check` and diff inspection
