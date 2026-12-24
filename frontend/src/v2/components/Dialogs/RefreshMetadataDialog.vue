<script setup lang="ts">
// RefreshMetadataDialog starts a scoped metadata scan, or reconciles owned
// provider media for one ROM without changing its placements.
import {
  ZAAlert,
  ZAAvatar,
  ZABtn,
  ZADialog,
  ZAIcon,
  ZASelect,
  ZASwitch,
  ZATooltip,
} from "@v2/lib";
import { useRefreshMetadataDialog } from "@/v2/composables/useRefreshMetadataDialog";

defineOptions({ inheritAttrs: false });
const {
  calculateHashes,
  closeDialog,
  effectiveMetadataSources,
  generalAllSelected,
  generalProviders,
  hashMatchers,
  isBulk,
  isHashMatcherOn,
  isLaunchboxSelected,
  launchboxRemoteEnabled,
  metadataSources,
  onScan,
  refreshingMedia,
  roms,
  scanActionLabel,
  scanOptions,
  scanType,
  setHashMatcher,
  show,
  singleRom,
  singleRomCover,
  singleRomMediaFailure,
  singleRomMediaOutcome,
  singleRomMediaOutcomeType,
  singleRomTitle,
  specificAllSelected,
  specificProviders,
  t,
} = useRefreshMetadataDialog();
</script>

<template>
  <ZADialog
    v-model="show"
    icon="mdi-magnify-scan"
    width="560"
    @close="closeDialog"
  >
    <template #header>
      <span>{{ scanActionLabel() }}</span>
    </template>
    <template #content>
      <div class="r-v2-refresh">
        <div v-if="singleRom" class="r-v2-refresh__rom">
          <div class="r-v2-refresh__cover">
            <img
              v-if="singleRomCover"
              :src="singleRomCover"
              :alt="singleRomTitle"
            />
            <div v-else class="r-v2-refresh__cover-placeholder">
              <ZAIcon icon="mdi-disc" size="20" />
            </div>
          </div>
          <div class="r-v2-refresh__meta">
            <p class="r-v2-refresh__name" :title="singleRomTitle">
              {{ singleRomTitle }}
            </p>
            <p
              v-if="singleRom.fs_name"
              class="r-v2-refresh__filename"
              :title="singleRom.fs_name"
            >
              {{ singleRom.fs_name }}
            </p>
          </div>
        </div>
        <div v-else-if="isBulk" class="r-v2-refresh__rom-bulk">
          <ZAIcon icon="mdi-disc-player" size="18" />
          <span>{{ t("rom.selection-count", { n: roms.length }) }}</span>
        </div>

        <section class="r-v2-refresh__section">
          <h3 class="r-v2-refresh__section-title">
            {{ t("scan.section-providers") }}
          </h3>

          <div class="r-v2-refresh__providers-group">
            <span class="r-v2-refresh__providers-group-label">
              {{ t("scan.section-providers-general") }}
            </span>
            <ZASelect
              v-model="metadataSources"
              :items="generalProviders"
              :label="t('scan.section-providers-general')"
              item-title="name"
              prepend-inner-icon="mdi-database-search"
              variant="outlined"
              density="comfortable"
              multiple
              return-object
              clearable
              hide-details
              chips
              chip-tone="plain"
              show-all-option
              @update:all-selected="generalAllSelected = $event"
            >
              <template #chip="{ item }">
                <ZATooltip :text="item.raw.name" location="bottom">
                  <template #activator="{ props: tipProps }">
                    <span
                      v-bind="tipProps"
                      class="r-v2-refresh__provider-chip"
                      :aria-label="item.raw.name"
                    >
                      <ZAAvatar
                        :image="item.raw.logo_path"
                        size="18"
                        rounded="sm"
                      />
                      <span>{{ item.raw.name }}</span>
                    </span>
                  </template>
                </ZATooltip>
              </template>
              <template #item="{ props: itemProps, item }">
                <li v-bind="itemProps">
                  <!-- prettier-ignore -->
                  <ZAAvatar :image="item.raw.logo_path" size="22" rounded="sm" />
                  <div class="r-select__item-stack">
                    <div class="r-select__item-title">
                      {{ item.raw.name }}
                    </div>
                    <div
                      v-if="item.raw.disabled"
                      class="r-select__item-subtitle"
                    >
                      {{ item.raw.disabled }}
                    </div>
                  </div>

                  <div
                    v-if="item.raw.value === 'launchbox'"
                    class="r-v2-refresh__lb-toggle"
                    @click.stop
                    @mousedown.stop
                  >
                    <span
                      class="r-v2-refresh__lb-label"
                      :class="{
                        'r-v2-refresh__lb-inactive': launchboxRemoteEnabled,
                      }"
                    >
                      {{ t("rom.launchbox-local") }}
                    </span>
                    <ZASwitch
                      v-model="launchboxRemoteEnabled"
                      :disabled="!isLaunchboxSelected"
                    />
                    <span
                      class="r-v2-refresh__lb-label"
                      :class="{
                        'r-v2-refresh__lb-inactive': !launchboxRemoteEnabled,
                      }"
                    >
                      {{ t("rom.launchbox-cloud") }}
                    </span>
                  </div>
                </li>
              </template>
            </ZASelect>
          </div>

          <div
            v-if="specificProviders.length"
            class="r-v2-refresh__providers-group"
          >
            <span class="r-v2-refresh__providers-group-label">
              {{ t("scan.section-providers-specific") }}
            </span>
            <ZASelect
              v-model="metadataSources"
              :items="specificProviders"
              :label="t('scan.section-providers-specific')"
              item-title="name"
              prepend-inner-icon="mdi-trophy-outline"
              variant="outlined"
              density="comfortable"
              multiple
              return-object
              clearable
              hide-details
              chips
              chip-tone="plain"
              show-all-option
              @update:all-selected="specificAllSelected = $event"
            >
              <template #chip="{ item }">
                <ZATooltip :text="item.raw.name" location="bottom">
                  <template #activator="{ props: tipProps }">
                    <span
                      v-bind="tipProps"
                      class="r-v2-refresh__provider-chip"
                      :aria-label="item.raw.name"
                    >
                      <ZAAvatar
                        :image="item.raw.logo_path"
                        size="18"
                        rounded="sm"
                      />
                      <span>{{ item.raw.name }}</span>
                    </span>
                  </template>
                </ZATooltip>
              </template>
              <template #item="{ props: itemProps, item }">
                <li v-bind="itemProps">
                  <!-- prettier-ignore -->
                  <ZAAvatar :image="item.raw.logo_path" size="22" rounded="sm" />
                  <div class="r-select__item-stack">
                    <div class="r-select__item-title">
                      {{ item.raw.name }}
                    </div>
                    <div
                      v-if="item.raw.disabled"
                      class="r-select__item-subtitle"
                    >
                      {{ item.raw.disabled }}
                    </div>
                  </div>
                </li>
              </template>
            </ZASelect>
          </div>
        </section>

        <section class="r-v2-refresh__section">
          <h3 class="r-v2-refresh__section-title">
            {{ t("scan.section-proxies") }}
          </h3>
          <div
            class="r-v2-refresh__matchers"
            role="group"
            :aria-label="t('scan.hash-matchers')"
          >
            <ZATooltip
              v-for="matcher in hashMatchers"
              :key="matcher.value"
              :text="
                matcher.blockedReason
                  ? `${matcher.name}: ${matcher.blockedReason}`
                  : matcher.name
              "
              location="bottom"
            >
              <template #activator="{ props: tipProps }">
                <div
                  v-bind="tipProps"
                  class="r-v2-refresh__matcher"
                  :class="{
                    'r-v2-refresh__matcher--off': !matcher.switchEnabled,
                  }"
                >
                  <ZAAvatar
                    :image="matcher.logo"
                    size="16"
                    rounded="sm"
                    class="r-v2-refresh__matcher-logo"
                  />
                  <ZASwitch
                    :model-value="isHashMatcherOn(matcher)"
                    :disabled="!matcher.switchEnabled"
                    :aria-label="matcher.name"
                    @update:model-value="
                      (v) => setHashMatcher(matcher.value, v)
                    "
                  />
                </div>
              </template>
            </ZATooltip>
          </div>
        </section>

        <section class="r-v2-refresh__section">
          <h3 class="r-v2-refresh__section-title">
            {{ t("scan.section-scan-type") }}
          </h3>
          <ZASelect
            v-model="scanType"
            :items="scanOptions"
            :label="t('scan.scan-options')"
            prepend-inner-icon="mdi-magnify-scan"
            hide-details
            variant="outlined"
            density="comfortable"
          >
            <template #item="{ props: itemProps, item }">
              <li v-bind="itemProps">
                <div class="r-select__item-stack">
                  <div class="r-select__item-title">{{ item.title }}</div>
                  <div
                    v-if="item.raw.disabled || item.raw.subtitle"
                    class="r-select__item-subtitle"
                  >
                    {{ item.raw.disabled || item.raw.subtitle }}
                  </div>
                </div>
              </li>
            </template>
          </ZASelect>
        </section>

        <ZAAlert
          v-if="!calculateHashes"
          type="warning"
          density="compact"
          :icon="false"
          class="r-v2-refresh__hint"
        >
          {{ t("scan.hash-calculation-disabled") }}
        </ZAAlert>
        <ZAAlert
          v-if="singleRomMediaOutcome"
          :type="singleRomMediaOutcomeType ?? 'success'"
          density="compact"
          class="r-v2-refresh__hint"
        >
          {{ singleRomMediaOutcome }}
        </ZAAlert>
        <ZAAlert
          v-if="singleRomMediaFailure"
          type="error"
          density="compact"
          class="r-v2-refresh__hint"
        >
          {{ singleRomMediaFailure }}
        </ZAAlert>
      </div>
    </template>
    <template #footer>
      <ZABtn variant="text" @click="closeDialog">
        {{ t("common.cancel") }}
      </ZABtn>
      <div style="flex: 1" />
      <ZABtn
        variant="translucent"
        color="primary"
        prepend-icon="mdi-magnify-scan"
        :loading="refreshingMedia"
        :disabled="
          refreshingMedia ||
          (effectiveMetadataSources.length === 0 && scanType !== 'media')
        "
        @click="onScan"
      >
        {{ scanActionLabel() }}
      </ZABtn>
    </template>
  </ZADialog>
</template>

<style scoped src="./RefreshMetadataDialog.css" />
