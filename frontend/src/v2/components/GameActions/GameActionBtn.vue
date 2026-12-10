<script setup lang="ts">
// GameActionBtn — single icon button for the per-ROM action set
// shared between the GameCard hover overlay and the GameDetails
// header. One component, three sizes, auto-wires to `useGameActions`
// so both surfaces stay in sync.
//
// Actions:
//   play        → router.push /rom/:id/ejs
//   download    → direct download link click
//   copy-link   → copy the API download URL to clipboard; falls back to
//                 a dialog that shows the link when clipboard is denied
//   qr          → emit showQRCodeDialog (only meaningful for NDS today)
//   favorite    → toggleFavorite; active state when `isFavorited`
//   collection  → open ManageCollectionsDialog; hidden if no collections
//   status      → open status-enum picker (ZAMenu); icon swaps to the
//                 current status icon when set, dashed border when empty
//   more        → open MoreMenu (GameActionsList dropdown)
//
// Sizes (controls diameter + icon size + padding) — same vocabulary as
// ZABtn / ZAChip / ZATag:
//   x-small → 22px
//   small   → 28px — GameCard hover overlay
//   default → 40px — GameDetails header
//   large   → 44px — larger emphasis (GameActions row)
//   x-large → 52px
//
// Variants:
//   glass      → default translucent frosted-glass pill
//   surface    → translucent grey, page-background friendly (Details)
//   emphasized → white-on-dark (used by Play in card + details)
//   bare       → no background or border, just the icon (list rows /
//                inline strips where the row's own surface frames the
//                control)
//
// `withLabel` turns the button into a pill with "Play" / "Download" /
// etc. text next to the icon, matching the GameDetails Play CTA.
import { ZADivider, ZAIcon, ZAMenu, ZAMenuItem, ZATooltip } from "@v2/lib";
import type { Emitter } from "mitt";
import { computed, inject, onBeforeUnmount, ref, toRef } from "vue";
import { useI18n } from "vue-i18n";
import type { RomUserStatus } from "@/__generated__";
import type { Events } from "@/types/emitter";
import { romStatusMap } from "@/utils";
import GameActionsList from "@/v2/components/GameActions/GameActionsList.vue";
import GameMetricsSections from "@/v2/components/GameActions/GameMetricsSections.vue";
import { useBreakpoint } from "@/v2/composables/useBreakpoint";
import {
  GAME_ACTIONS_KEY,
  useGameActions,
} from "@/v2/composables/useGameActions";
import type { SimpleRom } from "@/v2/data/adapters/legacy/stores/roms";
import {
  ENUM_KEYS,
  FLAG_KEYS,
  PLAY_FLAG_KEYS,
  STATUS_EMPTY_ICON,
  STATUS_ICONS,
  type StatusFlagKey,
  VISIBILITY_FLAG_KEYS,
} from "@/v2/utils/romStatus";

defineOptions({ inheritAttrs: false });

const { t } = useI18n();

export type GameAction =
  | "play"
  | "download"
  | "copy-link"
  | "qr"
  | "flashpoint"
  | "favorite"
  | "collection"
  | "status"
  | "more";

interface Props {
  rom: SimpleRom;
  action: GameAction;
  /** Size ladder shared with ZABtn / ZAChip / ZATag. */
  size?: "x-small" | "small" | "default" | "large" | "x-large";
  /**
   * `glass` — dark scrim, designed to read on top of cover art
   *           (GameCard hover overlay).
   * `surface` — translucent grey surface, matches ZATag tokens
   *             (GameDetails header where the buttons sit on the
   *             page background, not over a cover).
   * `emphasized` — primary white-on-dark CTA (Play).
   * `bare` — no chrome; just the icon. For list rows where the row's
   *          own surface already frames the control.
   */
  variant?: "glass" | "surface" | "emphasized" | "bare";
  withLabel?: boolean;
  /**
   * Status-only: when several status states are active, the button
   * stretches to show every icon. `horizontal` lays them in a row
   * (ribbon), `vertical` stacks them (GameCard top-left badge).
   */
  orientation?: "horizontal" | "vertical";
  /**
   * Status-only: on phones, append the three per-user metric editors
   * (completion / rating / difficulty) as sections in the status sheet,
   * so they don't need their own ribbon row. No-op on desktop.
   */
  withMetrics?: boolean;
}

const props = withDefaults(defineProps<Props>(), {
  size: "default",
  variant: "glass",
  withLabel: false,
  orientation: "horizontal",
  withMetrics: false,
});

const { smAndDown } = useBreakpoint();

const romRef = toRef(props, "rom");
// Reuse the host's shared instance when one is provided (GameCard provides a
// single `useGameActions` for all its buttons — see GAME_ACTIONS_KEY). Falls
// back to an own instance for standalone use (GameDetails header, list rows).
// Safe to call conditionally: useGameActions registers no lifecycle hooks, and
// setup decides the branch once at mount. The provided instance is bound to
// the same rom this button receives, so behaviour is identical.
const sharedActions = inject(GAME_ACTIONS_KEY, null);
const actions = sharedActions ?? useGameActions(() => romRef.value);

const enumStatus = computed<RomUserStatus | null>(
  () => props.rom.rom_user?.status ?? null,
);
function isFlagActive(key: StatusFlagKey) {
  return Boolean(props.rom.rom_user?.[key]);
}
// Ordered list of icons for every active status state. Enum first
// (single radio-like pick), then flags in their declared order. Drives
// both the activator (single icon vs multi-icon stretch pill) and the
// counter on the multi-state label.
const activeStatusIcons = computed<string[]>(() => {
  const out: string[] = [];
  if (enumStatus.value) out.push(STATUS_ICONS[enumStatus.value]);
  for (const f of FLAG_KEYS) if (isFlagActive(f)) out.push(STATUS_ICONS[f]);
  return out;
});
const hasAnyStatus = computed(() => activeStatusIcons.value.length > 0);

type Preset = {
  icon: string;
  label: string;
  activeIcon: string | null;
  onClick: (() => void) | null;
  active: boolean;
  /** Renders an <img> in place of the mdi glyph (e.g. the Flashpoint logo). */
  image?: string;
};

// Presentation metadata per action — icon swaps when active, different
// aria labels, different click handlers. Written as an if-chain instead
// of a switch so the linter can see every path returns.
const preset = computed<Preset>(() => {
  if (props.action === "play") {
    return {
      icon: "mdi-play",
      label: t("rom.play"),
      activeIcon: null,
      onClick: actions.play,
      active: false,
    };
  }
  if (props.action === "download") {
    return {
      icon: "mdi-download-outline",
      label: t("rom.download"),
      activeIcon: null,
      onClick: actions.download,
      active: false,
    };
  }
  if (props.action === "copy-link") {
    return {
      icon: "mdi-share-variant-outline",
      label: t("rom.copy-link"),
      activeIcon: null,
      onClick: actions.copyDownloadLink,
      active: false,
    };
  }
  if (props.action === "qr") {
    return {
      icon: "mdi-qrcode",
      label: t("rom.share-qr"),
      activeIcon: null,
      onClick: actions.shareQR,
      active: false,
    };
  }
  if (props.action === "flashpoint") {
    return {
      icon: "mdi-rocket-launch-outline",
      image: "/assets/scrappers/flashpoint.png",
      label: t("rom.open-in-flashpoint"),
      activeIcon: null,
      onClick: actions.openInFlashpoint,
      active: false,
    };
  }
  if (props.action === "favorite") {
    return {
      icon: "mdi-heart-outline",
      activeIcon: "mdi-heart",
      label: actions.isFavorited.value
        ? t("rom.remove-favorite")
        : t("rom.favorite"),
      onClick: actions.favorite,
      active: actions.isFavorited.value,
    };
  }
  if (props.action === "collection") {
    return {
      icon: "mdi-bookmark-outline",
      activeIcon: null,
      label: t("rom.manage-collections"),
      onClick: actions.manageCollections,
      active: false,
    };
  }
  if (props.action === "status") {
    // Headline:
    //   0 active → dashed "set status" placeholder
    //   1 active → that state's own icon
    //   ≥2 active → activator stretches and renders every icon in
    //              `activeStatusIcons` (the template branches on length).
    const count = activeStatusIcons.value.length;
    const hk = actions.currentStatusKey.value;
    let icon: string;
    let label: string;
    if (count === 0) {
      icon = STATUS_EMPTY_ICON;
      label = t("rom.set-status");
    } else if (count === 1 && hk) {
      icon = STATUS_ICONS[hk];
      label = t("rom.status-current", { label: t(romStatusMap[hk].i18nKey) });
    } else {
      // Multi: template renders the icon stack instead of preset.icon.
      icon = activeStatusIcons.value[0] ?? STATUS_EMPTY_ICON;
      label = t("rom.status-active-count", { count });
    }
    return {
      icon,
      activeIcon: null,
      label,
      onClick: null, // menu owns the click
      active: count > 0,
    };
  }
  // "more" — the ZAMenu owns activation; no direct click handler.
  return {
    icon: "mdi-dots-horizontal",
    activeIcon: null,
    label: t("rom.more-actions"),
    onClick: null,
    active: false,
  };
});

const displayedIcon = computed(
  () => (preset.value.active && preset.value.activeIcon) || preset.value.icon,
);

const moreOpen = ref(false);
const statusOpen = ref(false);
// The `collection` action opens a global dialog via emitter rather than a
// local ZAMenu, so we track its "pinned" lifecycle by hand: flip true on
// click, flip false when the dialog notifies it has closed.
const collectionOpen = ref(false);
const emitter = inject<Emitter<Events>>("emitter");
const onCollectionDialogClose = () => {
  collectionOpen.value = false;
};
emitter?.on("closeManageCollectionsDialog", onCollectionDialogClose);
onBeforeUnmount(() =>
  emitter?.off("closeManageCollectionsDialog", onCollectionDialogClose),
);

// Single signal the GameCard `:has()` selectors watch to keep the card's
// hover state painted while an action is in flight — more menu, status
// picker, or collection-manage dialog.
const pinned = computed(() => {
  if (props.action === "more") return moreOpen.value;
  if (props.action === "status") return statusOpen.value;
  if (props.action === "collection") return collectionOpen.value;
  return false;
});

function pickEnum(key: RomUserStatus) {
  // Re-clicking the active enum clears just the enum — gives the user a
  // way to drop the status without also wiping the flags via "Clear all".
  void actions.setStatusEnum(enumStatus.value === key ? null : key);
  statusOpen.value = false;
}

function toggleFlag(key: StatusFlagKey) {
  // Don't close — flags are independent toggles, the user may flip several.
  void actions.setStatus(key);
}

function clearAllStatus() {
  // setStatus(null) wipes both the enum and every flag in one PUT.
  void actions.setStatus(null);
  statusOpen.value = false;
}

// For the play/download links we could render `<router-link>` /
// `<a href>` for right-click-open-in-new-tab support, but keeping
// `<button>` here lets the parent surface own the semantics (the whole
// card is already a link). Both direct actions live in the composable.
function onClick(e: MouseEvent) {
  if (props.action === "more" || props.action === "status") return;
  e.preventDefault();
  e.stopPropagation();
  if (props.action === "collection") collectionOpen.value = true;
  preset.value.onClick?.();
}
</script>

<template>
  <!-- More — opens the shared GameActionsList dropdown. On phones it docks
       as a bottom sheet (content-height) instead of a floating dropdown. -->
  <ZAMenu
    v-if="action === 'more'"
    v-model="moreOpen"
    :offset="8"
    width="260px"
    sheet-on-mobile
  >
    <template #activator="{ props: activatorProps }">
      <button
        v-bind="activatorProps"
        type="button"
        class="r-v2-game-btn r-v2-game-btn--action-more"
        :class="[
          `r-v2-game-btn--${size}`,
          `r-v2-game-btn--${variant}`,
          {
            'r-v2-game-btn--labelled': withLabel,
            'r-v2-game-btn--pinned': pinned,
          },
        ]"
        :aria-label="preset.label"
        @click.prevent.stop
      >
        <ZAIcon :icon="displayedIcon" />
        <span v-if="withLabel" class="r-v2-game-btn__label">
          {{ preset.label }}
        </span>
        <ZATooltip
          v-if="!withLabel"
          activator="parent"
          :text="preset.label"
          location="top"
        />
      </button>
    </template>
    <GameActionsList :rom="rom" @close="moreOpen = false" />
  </ZAMenu>

  <!-- Status — enum picker; icon mirrors the current value, dashed
       border when no status is set. Keeps the per-ROM action set in
       one place instead of a parallel widget. With several states
       active the activator stretches into a multi-icon pill; the
       `orientation` prop chooses row (ribbon) vs column (GameCard). -->
  <ZAMenu
    v-else-if="action === 'status'"
    v-model="statusOpen"
    :offset="8"
    width="220px"
    :close-on-content-click="false"
    sheet-on-mobile
  >
    <template #activator="{ props: activatorProps }">
      <button
        v-bind="activatorProps"
        type="button"
        class="r-v2-game-btn"
        :class="[
          `r-v2-game-btn--${size}`,
          `r-v2-game-btn--${variant}`,
          'r-v2-game-btn--action-status',
          `r-v2-game-btn--orient-${orientation}`,
          {
            'r-v2-game-btn--labelled': withLabel,
            'r-v2-game-btn--active': preset.active,
            'r-v2-game-btn--active-status': preset.active,
            'r-v2-game-btn--multi-status': activeStatusIcons.length > 1,
            'r-v2-game-btn--pinned': pinned,
          },
        ]"
        :aria-label="preset.label"
        @click.prevent.stop
      >
        <span v-if="activeStatusIcons.length > 1" class="r-v2-game-btn__icons">
          <ZAIcon
            v-for="(ic, i) in activeStatusIcons"
            :key="`${ic}-${i}`"
            :icon="ic"
          />
        </span>
        <ZAIcon v-else :icon="displayedIcon" />
        <span v-if="withLabel" class="r-v2-game-btn__label">
          {{ preset.label }}
        </span>
        <ZATooltip
          v-if="!withLabel"
          activator="parent"
          :text="preset.label"
          location="top"
        />
      </button>
    </template>
    <!-- Enum: single-pick (radio-like). Active row tints brand. -->
    <ZAMenuItem
      v-for="key in ENUM_KEYS"
      :key="key"
      :icon="STATUS_ICONS[key]"
      :variant="enumStatus === key ? 'active' : 'default'"
      @click="pickEnum(key)"
    >
      {{ t(romStatusMap[key].i18nKey) }}
    </ZAMenuItem>

    <ZADivider />

    <!-- Play-status flags: independent toggles (checkbox-like). Active
           rows tint text + icon brand-primary AND show a trailing check,
           so the multi-select reads distinct from the radio-style enum. -->
    <ZAMenuItem
      v-for="key in PLAY_FLAG_KEYS"
      :key="key"
      :icon="STATUS_ICONS[key]"
      :text-color="isFlagActive(key) ? 'brand-primary' : undefined"
      :icon-color="isFlagActive(key) ? 'brand-primary' : undefined"
      @click="toggleFlag(key)"
    >
      {{ t(romStatusMap[key].i18nKey) }}
      <template v-if="isFlagActive(key)" #append>
        <ZAIcon icon="mdi-check" size="x-small" color="primary" />
      </template>
    </ZAMenuItem>

    <ZADivider />

    <!-- Visibility flag — distinct category (controls library
           visibility, not play state) so it lives in its own section. -->
    <ZAMenuItem
      v-for="key in VISIBILITY_FLAG_KEYS"
      :key="key"
      :icon="STATUS_ICONS[key]"
      :text-color="isFlagActive(key) ? 'brand-primary' : undefined"
      :icon-color="isFlagActive(key) ? 'brand-primary' : undefined"
      @click="toggleFlag(key)"
    >
      {{ t(romStatusMap[key].i18nKey) }}
      <template v-if="isFlagActive(key)" #append>
        <ZAIcon icon="mdi-check" size="x-small" color="primary" />
      </template>
    </ZAMenuItem>

    <template v-if="hasAnyStatus">
      <ZADivider />
      <ZAMenuItem
        icon="mdi-close-circle-outline"
        variant="danger"
        @click="clearAllStatus"
      >
        {{ t("rom.clear-all") }}
      </ZAMenuItem>
    </template>

    <!-- Phones only: the per-user metrics (completion / rating /
         difficulty) live here as sections instead of a ribbon row. -->
    <template v-if="smAndDown && withMetrics && rom.rom_user">
      <ZADivider />
      <GameMetricsSections :rom="rom" />
    </template>
  </ZAMenu>

  <!-- Plain action — direct click. -->
  <button
    v-else
    type="button"
    class="r-v2-game-btn"
    :class="[
      `r-v2-game-btn--${size}`,
      `r-v2-game-btn--${variant}`,
      `r-v2-game-btn--action-${action}`,
      {
        'r-v2-game-btn--labelled': withLabel,
        'r-v2-game-btn--active': preset.active,
        [`r-v2-game-btn--active-${action}`]: preset.active,
        'r-v2-game-btn--pinned': pinned,
      },
    ]"
    :aria-label="preset.label"
    @click="onClick"
  >
    <img
      v-if="preset.image"
      :src="preset.image"
      :alt="preset.label"
      class="r-v2-game-btn__img"
    />
    <ZAIcon v-else :icon="displayedIcon" />
    <span v-if="withLabel" class="r-v2-game-btn__label">
      {{ preset.label }}
    </span>
    <ZATooltip
      v-if="!withLabel"
      activator="parent"
      :text="preset.label"
      location="top"
    />
  </button>
</template>

<style scoped>
.r-v2-game-btn {
  appearance: none;
  /* Dark glass so the button still reads when sitting on top of a bright
     or busy cover image in the GameCard overlay. In GameDetails the
     backdrop is already a dark blurred cover so this tone lands neutral
     there too. Overlay tokens never theme-flip — they stay dark over
     any cover artwork. */
  border: 1px solid var(--r-color-overlay-border);
  background: var(--r-color-overlay-scrim-soft);
  color: var(--r-color-overlay-fg);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: calc(8px * var(--r-game-action-scale, 1));
  border-radius: var(--r-radius-pill);
  cursor: pointer;
  padding: 0;
  font-family: inherit;
  font-weight: var(--r-font-weight-semibold);
  backdrop-filter: blur(6px);
  transition:
    background var(--r-motion-fast) var(--r-motion-ease-out),
    color var(--r-motion-fast) var(--r-motion-ease-out),
    transform var(--r-motion-fast) var(--r-motion-ease-out),
    border-color var(--r-motion-fast) var(--r-motion-ease-out);
}
.r-v2-game-btn:hover {
  background: var(--r-color-overlay-scrim-strong);
  border-color: var(--r-color-overlay-border-strong);
  color: var(--r-color-overlay-fg);
}
.r-v2-game-btn:active {
  transform: scale(0.94);
}

/* Size ladder — circular unless `--labelled`. Matches the
   x-small/small/default/large/x-large vocabulary used across primitives. */
.r-v2-game-btn--x-small {
  width: calc(22px * var(--r-game-action-scale, 1));
  height: calc(22px * var(--r-game-action-scale, 1));
  font-size: calc(10px * var(--r-game-action-scale, 1));
}
.r-v2-game-btn--x-small :deep(.mdi) {
  font-size: calc(14px * var(--r-game-action-scale, 1));
}
.r-v2-game-btn--x-small :deep(img) {
  width: calc(14px * var(--r-game-action-scale, 1));
  height: calc(14px * var(--r-game-action-scale, 1));
}
.r-v2-game-btn--small {
  width: calc(28px * var(--r-game-action-scale, 1));
  height: calc(28px * var(--r-game-action-scale, 1));
  font-size: calc(11px * var(--r-game-action-scale, 1));
}
.r-v2-game-btn--small :deep(.mdi) {
  font-size: calc(16px * var(--r-game-action-scale, 1));
}
.r-v2-game-btn--small :deep(img) {
  width: calc(16px * var(--r-game-action-scale, 1));
  height: calc(16px * var(--r-game-action-scale, 1));
}
.r-v2-game-btn--default {
  width: calc(40px * var(--r-game-action-scale, 1));
  height: calc(40px * var(--r-game-action-scale, 1));
  font-size: calc(13px * var(--r-game-action-scale, 1));
}
.r-v2-game-btn--default :deep(.mdi) {
  font-size: calc(20px * var(--r-game-action-scale, 1));
}
.r-v2-game-btn--default :deep(img) {
  width: calc(20px * var(--r-game-action-scale, 1));
  height: calc(20px * var(--r-game-action-scale, 1));
}
.r-v2-game-btn--large {
  width: calc(44px * var(--r-game-action-scale, 1));
  height: calc(44px * var(--r-game-action-scale, 1));
  font-size: calc(14px * var(--r-game-action-scale, 1));
}
.r-v2-game-btn--large :deep(.mdi) {
  font-size: calc(22px * var(--r-game-action-scale, 1));
}
.r-v2-game-btn--large :deep(img) {
  width: calc(22px * var(--r-game-action-scale, 1));
  height: calc(22px * var(--r-game-action-scale, 1));
}
.r-v2-game-btn--x-large {
  width: calc(52px * var(--r-game-action-scale, 1));
  height: calc(52px * var(--r-game-action-scale, 1));
  font-size: calc(15px * var(--r-game-action-scale, 1));
}
.r-v2-game-btn--x-large :deep(.mdi) {
  font-size: calc(26px * var(--r-game-action-scale, 1));
}
.r-v2-game-btn--x-large :deep(img) {
  width: calc(26px * var(--r-game-action-scale, 1));
  height: calc(26px * var(--r-game-action-scale, 1));
}

/* Labelled — expands to a pill with text. Used by Play in the
   GameDetails header. Height stays the same as the circular variant so
   it can live in the same row without visual jumps. */
.r-v2-game-btn--labelled {
  width: auto;
  padding: 0 calc(18px * var(--r-game-action-scale, 1));
}
.r-v2-game-btn--labelled.r-v2-game-btn--x-small {
  padding: 0 calc(8px * var(--r-game-action-scale, 1));
}
.r-v2-game-btn--labelled.r-v2-game-btn--small {
  padding: 0 calc(12px * var(--r-game-action-scale, 1));
}
.r-v2-game-btn--labelled.r-v2-game-btn--large {
  padding: 0 calc(24px * var(--r-game-action-scale, 1));
}
.r-v2-game-btn--labelled.r-v2-game-btn--x-large {
  padding: 0 calc(32px * var(--r-game-action-scale, 1));
}

/* Surface — ZATag-style translucent grey. Used in the GameDetails
   header where buttons sit on the page background (not over cover
   art) — matches the visual vocabulary of ZATag and ZASelect there. */
.r-v2-game-btn--surface {
  background: var(--r-color-surface);
  border-color: var(--r-color-border-strong);
  color: var(--r-color-fg-secondary);
  backdrop-filter: blur(20px);
}
.r-v2-game-btn--surface:hover {
  background: var(--r-color-surface-hover);
  border-color: var(--r-color-border-strong);
  color: var(--r-color-fg);
}

/* Bare — no chrome. The active-state colour swap (`--active-favorite`
   etc.) still applies because it overrides `color` only. Hover paints a
   subtle surface tint so the hit-target reads. */
.r-v2-game-btn--bare {
  background: transparent;
  border-color: transparent;
  color: var(--r-color-fg-muted);
  backdrop-filter: none;
}
.r-v2-game-btn--bare:hover {
  background: var(--r-color-surface-hover);
  border-color: transparent;
  color: var(--r-color-fg);
}

/* Emphasized — the primary-action look (white on dark). Used by Play. */
.r-v2-game-btn--emphasized {
  background: var(--r-color-overlay-emphasis-bg) !important;
  border-color: var(--r-color-overlay-emphasis-bg) !important;
  color: var(--r-color-overlay-emphasis-fg) !important;
}
.r-v2-game-btn--emphasized:hover {
  background: var(--r-color-overlay-emphasis-bg-hover) !important;
  transform: translateY(-1px);
}
.r-v2-game-btn--emphasized:active {
  transform: scale(0.96);
}

/* Active-state colour swaps per action. */
.r-v2-game-btn--active-favorite {
  color: var(--r-color-brand-primary) !important;
}

/* Status — dashed border when no status is set, signals "click to
   pick". Once set, the button uses the regular solid border + the
   status icon shows the choice. */
.r-v2-game-btn--action-status:not(.r-v2-game-btn--active-status) {
  border-style: dashed;
}

/* Multi-status — the button stretches to fit every active state's
   icon. Width/height go auto with a min that keeps the single-state
   diameter, so 0/1 active still reads as a circle. The icon row/column
   lives in `__icons`. */
.r-v2-game-btn__icons {
  display: inline-flex;
  align-items: center;
  justify-content: center;
}
.r-v2-game-btn--orient-horizontal .r-v2-game-btn__icons {
  flex-direction: row;
  gap: calc(6px * var(--r-game-action-scale, 1));
}
.r-v2-game-btn--orient-vertical .r-v2-game-btn__icons {
  flex-direction: column;
  gap: calc(4px * var(--r-game-action-scale, 1));
}

.r-v2-game-btn--multi-status {
  width: auto;
  height: auto;
  border-radius: var(--r-radius-pill);
}
.r-v2-game-btn--multi-status.r-v2-game-btn--x-small {
  min-width: calc(22px * var(--r-game-action-scale, 1));
  min-height: calc(22px * var(--r-game-action-scale, 1));
  padding: calc(3px * var(--r-game-action-scale, 1))
    calc(6px * var(--r-game-action-scale, 1));
}
.r-v2-game-btn--multi-status.r-v2-game-btn--small {
  min-width: calc(28px * var(--r-game-action-scale, 1));
  min-height: calc(28px * var(--r-game-action-scale, 1));
  padding: calc(4px * var(--r-game-action-scale, 1))
    calc(8px * var(--r-game-action-scale, 1));
}
.r-v2-game-btn--multi-status.r-v2-game-btn--default {
  min-width: calc(40px * var(--r-game-action-scale, 1));
  min-height: calc(40px * var(--r-game-action-scale, 1));
  padding: calc(4px * var(--r-game-action-scale, 1))
    calc(10px * var(--r-game-action-scale, 1));
}
.r-v2-game-btn--multi-status.r-v2-game-btn--large {
  min-width: calc(44px * var(--r-game-action-scale, 1));
  min-height: calc(44px * var(--r-game-action-scale, 1));
  padding: calc(4px * var(--r-game-action-scale, 1))
    calc(12px * var(--r-game-action-scale, 1));
}
.r-v2-game-btn--multi-status.r-v2-game-btn--x-large {
  min-width: calc(52px * var(--r-game-action-scale, 1));
  min-height: calc(52px * var(--r-game-action-scale, 1));
  padding: calc(4px * var(--r-game-action-scale, 1))
    calc(14px * var(--r-game-action-scale, 1));
}
/* Vertical: swap the padding axis so the pill grows tall, not wide. */
.r-v2-game-btn--multi-status.r-v2-game-btn--orient-vertical.r-v2-game-btn--x-small {
  padding: calc(6px * var(--r-game-action-scale, 1))
    calc(3px * var(--r-game-action-scale, 1));
}
.r-v2-game-btn--multi-status.r-v2-game-btn--orient-vertical.r-v2-game-btn--small {
  padding: calc(8px * var(--r-game-action-scale, 1))
    calc(4px * var(--r-game-action-scale, 1));
}
.r-v2-game-btn--multi-status.r-v2-game-btn--orient-vertical.r-v2-game-btn--default {
  padding: calc(10px * var(--r-game-action-scale, 1))
    calc(4px * var(--r-game-action-scale, 1));
}
.r-v2-game-btn--multi-status.r-v2-game-btn--orient-vertical.r-v2-game-btn--large {
  padding: calc(12px * var(--r-game-action-scale, 1))
    calc(4px * var(--r-game-action-scale, 1));
}
.r-v2-game-btn--multi-status.r-v2-game-btn--orient-vertical.r-v2-game-btn--x-large {
  padding: calc(14px * var(--r-game-action-scale, 1))
    calc(4px * var(--r-game-action-scale, 1));
}
</style>
