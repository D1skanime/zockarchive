---
quick_id: 261213-nnj
job_id: 261213-26a4
status: planned
phase: 73-za-bersicht-metadaten-nach-freigegebenem-entwurf-klar-gruppi
---

# Phase 73 quality gate: dedicated age-rating group

## Objective

Close the Phase 73 structural quality-gate gap by rendering existing age-rating
badges as the conditional fourth Overview metadata group, after development and
world. Keep the already delivered rating resolution and progressive disclosure
unchanged.

## Read first

- `.planning/phases/73-za-bersicht-metadaten-nach-freigegebenem-entwurf-klar-gruppi/73-VERIFICATION.md`
- `frontend/src/v2/components/GameDetails/OverviewTab.vue`
- `frontend/src/v2/components/GameDetails/AgeRatingBadges.vue`
- `docs/FRONTEND_ARCHITECTURE.md` (ROM detail paragraph)
- `.claude/skills/frontend-v2-components/SKILL.md`
- `.claude/skills/frontend-v2-input/SKILL.md`

## Scope and constraints

- Modify only `frontend/src/v2/components/GameDetails/OverviewTab.vue`.
- Do not modify `AgeRatingBadges.vue`, locales, tests, browser automation, or
  services.
- Do not alter the existing `AgeRatingBadges` resolver, final deduplication,
  first-two-visible partition, disclosure control, tooltip, alt text, fallback,
  or source ordering.
- The Phase-owned final quality gate remains responsible for Trunk, production
  build, browser UAT, and the complete regression gate. Do not repeat them here.
- `docs/FRONTEND_ARCHITECTURE.md` already describes the intended four-group
  contract. Leave it unchanged unless the implementation makes that description
  inaccurate; record why no documentation edit is needed in the change summary.

## Task

1. In `OverviewTab.vue`, remove the conditional age-rating fact row from the
   `t("rom.info")` / Spielinformationen group. Update the group predicate so a
   ROM that has only age ratings does not render an otherwise empty
   Spielinformationen section. Update the component's responsibility comment so
   it no longer calls age ratings a quick fact.
2. Immediately after the existing conditional Entwicklung und Spielwelt
   (`development-and-world`) metadata section, add a fourth
   `overview-tab__metadata-group` conditional on the existing `hasAgeRatings`.
   Give it the heading `t("rom.age-ratings")` and mount the existing
   `<AgeRatingBadges :rom="rom" />` without a new resolver, wrapper behavior,
   styles, data transformation, or interaction.
3. Re-read the ROM-detail paragraph in `docs/FRONTEND_ARCHITECTURE.md`. Its
   four-group and disclosure wording should now be accurate, so no architecture
   documentation edit is expected. If it is no longer accurate, correct only
   the specific false sentence in the same change.

## Acceptance criteria

- A metadata-rich ROM renders ordered non-empty groups: Spielinformationen,
  Genre und Themen, Entwicklung und Spielwelt, then Altersfreigaben.
- A ROM with no ratings renders no Altersfreigaben group, and a ROM with only
  ratings does not produce an empty Spielinformationen group.
- The dedicated rating group retains the existing first-two-visible badges and
  the accessible progressive disclosure of remaining badges unchanged.
- No locale, API, provider, persistence, test, browser, or service surface is
  modified.
- The existing architecture paragraph truthfully matches the resulting
  four-group composition; no documentation change is made when it already does.

## Verification

Run only:

```bash
cd frontend && npm run typecheck
git diff --check
git diff -- frontend/src/v2/components/GameDetails/OverviewTab.vue docs/FRONTEND_ARCHITECTURE.md
```

Expected: typecheck and whitespace validation pass; the diff is limited to the
Overview composition (and an architecture sentence only if the post-change
documentation check proves it necessary). Do not run tests, browser checks,
services, Trunk, or production build in this quick task.
