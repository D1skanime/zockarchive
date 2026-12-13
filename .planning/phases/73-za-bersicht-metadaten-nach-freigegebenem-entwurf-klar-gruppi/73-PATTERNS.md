# Phase 73: ZA: Übersicht-Metadaten nach freigegebenem Entwurf klar gruppieren - Pattern Map

**Mapped:** 2026-12-13
**Files analyzed:** 24 (six implementation/documentation files and all 18 `rom.json` locale files)
**Analogs found:** 24 / 24

## Implementation Wave

Implement this as **one focused Overview feature-composite wave**. It is a presentation-only request-response flow over the already loaded `DetailedRom`:

```text
GameDetails.vue (existing derived metadata)
  -> OverviewTab.vue (four conditional labelled groups, DOM order)
     -> InfoGrid.vue (empty-safe chips and existing filter RouterLinks)
     -> AgeRatingBadges.vue (final resolved/deduplicated source order, first 2 visible)
  -> frontend/src/locales/*/rom.json (group/disclosure copy)
  -> docs/FRONTEND_ARCHITECTURE.md (current ownership contract)
```

No API, store, generated-type, provider, persistence, test, Storybook, browser, or container work belongs in this wave.

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|---|---|---|---|---|
| `frontend/src/v2/views/GameDetails.vue` | view/controller | request-response transform | itself, metadata derivation at lines 134-150 and 213-237 | exact |
| `frontend/src/v2/components/GameDetails/OverviewTab.vue` | feature component | request-response presentation | itself, facts/group section composition at lines 304-369 | exact |
| `frontend/src/v2/components/GameDetails/InfoGrid.vue` | feature component | transform/request-response | itself, empty-safe sections and RouterLink chips at lines 33-81 | exact |
| `frontend/src/v2/components/GameDetails/AgeRatingBadges.vue` | feature component | transform/event-driven presentation | itself, final resolver/deduplication and badge fallback at lines 58-134 | exact |
| `frontend/src/locales/{bg_BG,cs_CZ,de_DE,en_GB,en_US,es_ES,fr_FR,hu_HU,it_IT,ja_JP,ko_KR,pl_PL,pt_BR,ro_RO,ru_RU,tr_TR,zh_CN,zh_TW}/rom.json` | locale configuration | transform | `frontend/src/locales/en_US/rom.json` and peer `rom.json` key sets | exact |
| `docs/FRONTEND_ARCHITECTURE.md` | architecture documentation | transform | ROM detail ownership paragraph at lines 284-310 | exact |

## Pattern Assignments

### `frontend/src/v2/views/GameDetails.vue` (view/controller, request-response transform)

**Analog:** `frontend/src/v2/views/GameDetails.vue`

**Keep data selection at the entry boundary** (lines 134-150 and 213-232):

```ts
const genres = computed(() => currentRom.value?.metadatum?.genre_options ?? []);
const themes = computed(() => currentRom.value?.metadatum?.theme_options ?? []);
const companyRoles = computed(
  () => currentRom.value?.metadatum?.company_roles ?? [],
);
const roleItems = (role: string) =>
  companyRoles.value
    .filter((company) => company.roles?.includes(role))
    .map((company) => ({
      id: company.id === null ? undefined : `igdb:${company.id}`,
      label: company.name,
    }));

const overviewSections = computed<InfoGridSection[]>(() => [
  { label: t("rom.genres"), items: genres.value, filter: "genres" },
  { label: t("rom.themes"), items: themes.value, filter: "themes" },
  { label: t("rom.main-developer"), items: roleItems("developer") },
  { label: t("rom.publishers"), items: roleItems("publisher") },
]);
```

**Existing prop wiring pattern** (lines 375-397):

```vue
<OverviewTab
  :rom="currentRom"
  :sections="overviewSections"
  :player-count="playerCount"
  :last-played="lastPlayed"
  :revision="currentRom.revision ?? null"
/>
```

**Apply:** keep the existing derived section sequence and role-specific entries. Add the existing generated `metadatum.game_modes: Array<string>` as a narrow computed/pass-through prop, rather than fetching, mapping backend data, or deriving it in `OverviewTab`. If a section discriminator is required so `OverviewTab` can render genre/theme separately from development/world, assign it here using stable internal values, never localized-label string comparisons.

**Risk:** the collections in `overviewSections` are metadata collections, while `userCollections` renders a different personal-collection tile section. Preserve that distinction and leave the latter's unrelated placement/appearance unchanged.

---

### `frontend/src/v2/components/GameDetails/OverviewTab.vue` (feature component, request-response presentation)

**Analog:** `frontend/src/v2/components/GameDetails/OverviewTab.vue`

**Imports, typed props, and i18n pattern** (lines 21-24, 59-91, 127):

```ts
import { ZABtn, ZADialog, ZAIcon } from "@v2/lib";
import { computed, ref, watch } from "vue";
import { useI18n } from "vue-i18n";

const props = defineProps<{
  rom: DetailedRom;
  sections: InfoGridSection[];
  playerCount: string | null;
  lastPlayed: string | null;
  revision: string | null;
}>();

const { t, locale } = useI18n();
```

**Conditional aligned row pattern** (lines 308-345):

```vue
<div v-if="revision || lastPlayed || hasQuickFacts || hasPcFacts" class="overview-tab__facts">
  <div v-if="revision" class="overview-tab__row">
    <div class="overview-tab__label">{{ t("rom.revision") }}</div>
    <div class="overview-tab__field">{{ revision }}</div>
  </div>

  <div v-if="playerCount" class="overview-tab__row">
    <div class="overview-tab__label">{{ t("rom.player-count") }}</div>
    <div class="overview-tab__field">
      <PlayerCountBadge :value="playerCount" />
    </div>
  </div>
</div>
```

**Existing labelled-section pattern** (lines 633-650):

```vue
<div v-if="hasHltb" class="overview-tab__section">
  <h4 class="overview-tab__section-heading">
    <ZAIcon icon="mdi-clock-outline" size="14" />
    {{ t("rom.how-long-to-beat") }}
  </h4>
  <HLTBStrip :metadata="hltb" />
</div>
```

**Responsive CSS pattern** (lines 568-593):

```css
.overview-tab__row {
  display: flex;
  align-items: center;
  gap: 16px;
}
.overview-tab__label {
  width: 120px;
  flex-shrink: 0;
  font-size: 10.5px;
  font-weight: var(--r-font-weight-bold);
  color: var(--r-color-fg-faint);
}
.overview-tab__field {
  flex: 1;
  min-width: 0;
  display: flex;
  align-items: center;
}
```

**Apply:** make this component the sole owner of the four conditional groups in this exact DOM order: game information, genre/theme, development/world, age ratings. Keep the resolved description before them and unrelated Overview blocks after them. Use existing `ZABtn` for the rating disclosure, existing semantic tokens, and `html[data-bp~="detail-stacked"]` / `html[data-bp~="xs"]` CSS selectors to stack labels before values and preserve natural wrapping. Do not introduce raw `@media`, local phone gutters, a new primitive, or a new composable.

**Risk:** do not alter the description editor permission/emits, personal collection tiles, screenshots, videos, HLTB, related games, attribution, or the 900px page-frame contract owned by `GameDetails.vue`.

---

### `frontend/src/v2/components/GameDetails/InfoGrid.vue` (feature component, transform/request-response)

**Analog:** `frontend/src/v2/components/GameDetails/InfoGrid.vue`

**Empty-safe and link-preserving core pattern** (lines 22-49, 52-81):

```ts
export type InfoGridSection = {
  label: string;
  items: Array<{ id?: string; label: string }>;
  icon?: string;
  filter?: FilterType;
};

const visible = () => props.sections.filter((s) => s.items.length > 0);

const searchLocation = (filter: FilterType, item: { id?: string; label: string }) => ({
  name: ROUTES.SEARCH,
  query: {
    [filter]: item.id ?? item.label,
    ...(props.platformId ? { platforms: String(props.platformId) } : {}),
  },
});
```

```vue
<div v-if="visible().length" class="r-v2-det-infogrid">
  <div v-for="section in visible()" :key="section.label" class="r-v2-det-infogrid__item">
    <div class="r-v2-det-infogrid__chips">
      <template v-for="item in section.items" :key="item.id ?? item.label">
        <router-link v-if="section.filter" :to="searchLocation(section.filter, item)">
          {{ item.label }}
        </router-link>
        <span v-else>{{ item.label }}</span>
      </template>
    </div>
  </div>
</div>
```

**Apply:** retain this component as the owner of empty-section omission, item source order, chip wrapping, and filter destinations. Make only the smallest typed composition adaptation needed for `OverviewTab` to request the two approved logical groups without using localized labels as control data. Do not change `searchLocation`, RouterLink behavior, platform query, click semantics, or chip rendering.

**Risk:** developer, publisher, other-company, franchise, and collection sections must remain distinct labelled sections. Never concatenate or deduplicate their values across roles.

---

### `frontend/src/v2/components/GameDetails/AgeRatingBadges.vue` (feature component, transform/event-driven presentation)

**Analog:** `frontend/src/v2/components/GameDetails/AgeRatingBadges.vue`

**Resolver and final deduplication boundary** (lines 58-105):

```ts
const badges = computed<Badge[]>(() => {
  const ratings = props.rom.metadatum?.age_ratings ?? [];
  // Resolve manual, IGDB, and ScreenScraper entries in this source order.
  const resolved = ratings.map<Badge>((entry) => {
    // existing category/icon resolution
  });

  return [
    ...new Map(
      resolved.map((badge) => [`${badge.category}:${badge.rating}`, badge]),
    ).values(),
  ];
});
```

**Badge accessibility and fallback pattern** (lines 109-133):

```vue
<ZATooltip v-for="b in badges" :key="`${b.category}:${b.rating}`"
  :text="b.category ? `${b.category}: ${b.rating}` : b.rating">
  <template #activator="{ props: activatorProps }">
    <img
      v-if="b.rating_cover_url && !failedImages.has(b.rating_cover_url)"
      v-bind="activatorProps"
      :src="b.rating_cover_url"
      :alt="b.category ? `${b.category}: ${b.rating}` : b.rating"
      @error="failedImages.add(b.rating_cover_url!)"
    />
    <span v-else v-bind="activatorProps" class="age-ratings__chip">
      <ZAIcon icon="mdi-shield-outline" size="13" />
      {{ b.category ? `${b.category}: ${b.rating}` : b.rating }}
    </span>
  </template>
</ZATooltip>
```

**Apply:** partition only the **final `badges` value**, after its existing stable first-occurrence deduplication. `badges.slice(0, 2)` is the initial visible primary set; `badges.slice(2)` is the additional set. Show the localized `ZABtn` disclosure only when the additional set is non-empty; bind its reactive expanded state through `aria-expanded`; mount-gate the additional badge markup until expanded. Reuse the exact same tooltip/image/fallback branch for both subsets.

**Risk:** never cap raw source ratings before resolving/deduplicating, sort by category, change a key, or mutate provider/manual matching. That would violate the explicit requirement for the first two deduplicated ratings in existing source order and can destroy regional/category association or fallback accessibility.

---

### `frontend/src/locales/*/rom.json` (locale configuration, transform)

**Analogs:** `frontend/src/locales/en_US/rom.json` lines 27-31 and 225-235, plus all peer `rom.json` files.

**Existing sorted-key pattern:**

```json
"age-rating": "Age rating",
"age-ratings": "Age ratings",
...
"game-modes": "Game modes",
"genres": "Genres"
```

**Apply:** add only the group-heading and disclosure keys that have no existing equivalent, alphabetically in `en_US/rom.json` and every listed peer locale. Translate each peer value, retaining existing local terminology for metadata, age ratings, and show/hide actions. Reuse already present keys such as `rom.game-modes`, `rom.genres`, `rom.themes`, and the role labels instead of creating duplicates.

**Locale loading analog:** `frontend/src/locales/index.ts` lines 3-29 dynamically loads `<locale>/<namespace>.json`, with `en_US` as fallback. No registry update is needed.

**Risk:** adding a key to only one locale, copying English as an unmarked non-English placeholder, or breaking lexical order fails the locale parity/sort checks.

---

### `docs/FRONTEND_ARCHITECTURE.md` (architecture documentation, transform)

**Analog:** `docs/FRONTEND_ARCHITECTURE.md` ROM detail ownership paragraph, lines 284-310.

**Current responsibility-documentation pattern:**

```markdown
GameDetails.vue uses a shared desktop two-column detail grid ...
OverviewTab.vue and PcDlcDetail.vue are normal user-facing surfaces: they
render only the resolver-selected description ...
```

**Apply:** update the existing ROM-detail paragraph, not a phase-history note, to name `OverviewTab` as owner of the Overview-only four-group metadata presentation and `AgeRatingBadges` as owner of presentation-only disclosure that preserves final source order, category association, icon/tooltip/alt/fallback behavior. State explicitly that ownership, provider resolution, and metadata persistence remain unchanged.

**Risk:** do not document a temporary phase, an invented backend contract, or a broader Game Details refactor.

## Shared Patterns

### Existing data ownership

**Sources:** `GameDetails.vue` lines 134-150, 213-237, and 375-397.
**Apply to:** `OverviewTab.vue`, `InfoGrid.vue`, `AgeRatingBadges.vue`.

`GameDetails` derives current-ROM values and passes typed presentation props. Children must render those values only. No child fetches, writes metadata, calls a provider, changes generated types, or reconstructs company/section mappings.

### Empty-safe conditional groups

**Sources:** `OverviewTab.vue` lines 308-345 and `InfoGrid.vue` lines 38, 52-81.
**Apply to:** all four groups.

Show each group only when its existing source has content. Do not show placeholders, empty rows, or empty headings. `InfoGrid` continues to omit empty sections within a populated genre/theme or development/world group.

### Responsive and universal input

**Sources:** `OverviewTab.vue` lines 568-593; `.claude/skills/frontend-v2-input/SKILL.md`, responsive contract.
**Apply to:** altered `OverviewTab` rows and rating disclosure.

Use the current row/field `min-width: 0` and wrapping mechanics. At `html[data-bp~="detail-stacked"]`, stack label before value without changing DOM order; at `html[data-bp~="xs"]`, use inherited `var(--r-row-pad)` rather than a local gutter. `ZABtn` preserves native click, keyboard, touch, and gamepad activation. Additional rating nodes must be mount-gated so collapsed content cannot retain focus.

### Tokenized styling

**Sources:** `OverviewTab.vue` lines 539-640, `InfoGrid.vue` lines 89-142, `AgeRatingBadges.vue` lines 137-173.
**Apply to:** every changed selector.

Reuse semantic foreground, surface, border, spacing, radius, motion, and typography tokens. Do not add raw hex values, generic primitive CSS, or raw layout media queries.

### Localization

**Sources:** `OverviewTab.vue` lines 127 and 318-345; `frontend/src/locales/index.ts` lines 3-29.
**Apply to:** all new group headings and disclosure labels.

Use `useI18n().t("rom.*")` in the feature composite. Add every required key in all 18 `rom.json` files, then retain sorted JSON and parity.

## Scope Fences

- Do not change the Game Details header, Hero, cover, logo, background/transition, screenshots/artwork/media management, other tabs, navigation, actions, downloads, providers, scanners, mappings, API shapes, database data, or metadata edit flows.
- Do not merge company roles, normalize/sort rating values, lose a label, alter filter destinations, or move primary-rating selection outside the final deduplicated resolver output.
- Do not create primitives, composables, stores, services, generated types, tests, fixtures, Storybook stories, browser automation, provider calls, test data, or containers in this pre-UAT wave.
- Do not alter unrelated Overview sections. The only documentation change is the current ROM-detail ownership statement.

## No Analog Found

None. Every planned file has a direct in-place analog; no new architecture is required.

## Metadata

**Analog search scope:** `frontend/src/v2/views`, `frontend/src/v2/components/GameDetails`, `frontend/src/v2/lib`, `frontend/src/locales`, `docs/`, generated ROM metadata type, and v2 component/input/i18n rules.
**Files scanned:** 29 focused source, locale, generated-type, documentation, and instruction files.
**Pattern extraction date:** 2026-12-13.
