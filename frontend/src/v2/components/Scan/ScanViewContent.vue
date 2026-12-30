<script setup lang="ts">
import { ZAAlert, ZABtn, ZAIcon, ZASelect, ZASwitch } from "@v2/lib";
import { provide, proxyRefs } from "vue";
import { ROUTES } from "@/plugins/router";
import OperationStatusPanel from "@/v2/components/Scan/OperationStatusPanel.vue";
import ScanCardFooter from "@/v2/components/Scan/ScanCardFooter.vue";
import ScanFolderPanel from "@/v2/components/Scan/ScanFolderPanel.vue";
import ScanHashMatcher from "@/v2/components/Scan/ScanHashMatcher.vue";
import ScanInfoDialog from "@/v2/components/Scan/ScanInfoDialog.vue";
import ScanLiveProgress from "@/v2/components/Scan/ScanLiveProgress.vue";
import ScanProviderChip from "@/v2/components/Scan/ScanProviderChip.vue";
import PlatformSelect from "@/v2/components/shared/PlatformSelect.vue";
import { useScanSelectionSummary } from "@/v2/composables/useScanSelectionSummary";
import { scanViewKey, useScanView } from "@/v2/composables/useScanView";

const view = useScanView();
const {
  actionError,
  canManageScan,
  canStartScan,
  calculateHashes,
  checking,
  disconnected,
  effectiveMetadataSources,
  generalAllSelected,
  generalProviders,
  hashMatchers,
  hasMore,
  infoDialogOpen,
  isHashMatcherOn,
  isLaunchboxSelected,
  launchboxRemoteEnabled,
  libraryOperation,
  loadMappingReadiness,
  loadingMore,
  mappingReadiness,
  mappingReady,
  mappingRoute,
  metadataSources,
  platformsToScan,
  reconciling,
  scan,
  scanSubfolder,
  scanOptions,
  scanType,
  scanning,
  setHashMatcher,
  snapshot,
  sortedPlatforms,
  specificAllSelected,
  specificProviders,
  status,
  t,
  uncertain,
} = view;
provide(scanViewKey, proxyRefs(view));
const {
  enabledProviderCount,
  selectedPlatformCount,
  selectedProviderCount,
  selectionLabel,
  sortedPlatformCount,
} = useScanSelectionSummary({
  generalProviders,
  specificProviders,
  effectiveMetadataSources,
  platformsToScan,
  sortedPlatforms,
  t,
});
</script>

<template>
  <div class="r-v2-scan">
    <ScanInfoDialog v-model="infoDialogOpen" />
    <div class="r-v2-scan__main">
      <div class="r-v2-scan__configuration">
        <section
          v-if="!mappingReady"
          class="r-v2-scan-card r-v2-scan-card--mapping"
        >
          <ZAIcon icon="mdi-folder-key-outline" size="48" />
          <h2>{{ t("storage.administration") }}</h2>
          <p>
            {{
              t(
                "storage.reconcile-legacy",
                "An active, reachable, read-only PC mapping is required before a library scan can start.",
              )
            }}
          </p>
          <div class="r-v2-scan-card__mapping-actions">
            <ZABtn
              variant="flat"
              color="primary"
              :to="mappingRoute"
              prepend-icon="mdi-folder-cog-outline"
            >
              {{ t("common.library-management") }}
            </ZABtn>
            <ZABtn
              v-if="mappingReadiness === 'error'"
              variant="outlined"
              @click="loadMappingReadiness"
            >
              {{ t("common.retry", "Retry") }}
            </ZABtn>
          </div>
        </section>

        <section
          v-else
          class="r-v2-scan-card"
          :class="{ 'r-v2-scan-card--locked': scanning }"
          :aria-label="t('scan.title')"
        >
          <div class="r-v2-scan-card__head">
            <ZABtn
              icon="mdi-information-outline"
              variant="text"
              size="small"
              :aria-label="t('scan.info-dialog-title')"
              @click="infoDialogOpen = true"
            />
          </div>

          <div class="r-v2-scan-card__fields">
            <section class="r-v2-scan-card__section">
              <h3 class="r-v2-scan-card__section-title">
                {{ t("scan.section-platforms") }}
              </h3>
              <p class="r-v2-scan-card__selection-summary" aria-live="polite">
                <span class="r-v2-scan-card__selection-state">
                  {{
                    selectionLabel(selectedPlatformCount, sortedPlatformCount)
                  }}
                </span>
                <span class="r-v2-scan-card__selection-count">
                  {{ selectedPlatformCount }} / {{ sortedPlatformCount }}
                </span>
              </p>
              <PlatformSelect
                v-model="platformsToScan"
                :items="sortedPlatforms"
                item-key="selection_key"
                :label="t('common.platforms')"
                prefix-label="stacked"
                prepend-inner-icon="mdi-controller"
                :icon-size="32"
                multiple
                hide-details
                chips
                selected-list
                closable-chips
                show-meta
                mark-unscanned
                :unscanned-label="t('scan.folder-not-scanned')"
                show-all-option
              />
              <ScanFolderPanel
                v-if="platformsToScan.length === 1 && canManageScan"
                :platform="
                  sortedPlatforms.find(
                    (p) => p.selection_key === platformsToScan[0],
                  )
                "
                :scan-error="actionError"
                :disabled="scanning || !canStartScan"
                @scan="scanSubfolder"
              />
            </section>
            <section class="r-v2-scan-card__section">
              <h3 class="r-v2-scan-card__section-title">
                {{ t("scan.section-metadata") }}
              </h3>
              <p class="r-v2-scan-card__selection-summary" aria-live="polite">
                <span class="r-v2-scan-card__selection-state">
                  {{
                    selectionLabel(selectedProviderCount, enabledProviderCount)
                  }}
                </span>
                <span class="r-v2-scan-card__selection-count">
                  {{ selectedProviderCount }} / {{ enabledProviderCount }}
                </span>
              </p>
              <div class="r-v2-scan-card__subsection">
                <span class="r-v2-scan-card__subsection-label">
                  {{ t("scan.section-providers") }}
                </span>

                <div class="r-v2-scan-card__providers-group">
                  <span class="r-v2-scan-card__providers-group-label">
                    {{ t("scan.section-providers-general") }}
                  </span>
                  <ZASelect
                    v-model="metadataSources"
                    :items="generalProviders"
                    :label="t('scan.section-providers-general')"
                    prefix-label="stacked"
                    item-title="name"
                    prepend-inner-icon="mdi-database-search"
                    variant="outlined"
                    multiple
                    return-object
                    hide-details
                    chips
                    selected-list
                    closable-chips
                    chip-tone="plain"
                    show-all-option
                    @update:all-selected="generalAllSelected = $event"
                  >
                    <template #chip="{ item }">
                      <ScanProviderChip
                        :name="item.raw.name"
                        :logo-path="item.raw.logo_path"
                      />
                    </template>
                    <template #item="{ props: itemProps, item }">
                      <li v-bind="itemProps">
                        <ZAAvatar
                          :image="item.raw.logo_path"
                          size="22"
                          rounded="sm"
                        />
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
                          class="r-v2-scan-card__lb-toggle"
                          @click.stop
                          @mousedown.stop
                        >
                          <span
                            class="r-v2-scan-card__lb-label"
                            :class="{
                              'r-v2-scan-card__lb-inactive':
                                launchboxRemoteEnabled,
                            }"
                          >
                            {{ t("rom.launchbox-local") }}
                          </span>
                          <ZASwitch
                            v-model="launchboxRemoteEnabled"
                            :disabled="!isLaunchboxSelected"
                          />
                          <span
                            class="r-v2-scan-card__lb-label"
                            :class="{
                              'r-v2-scan-card__lb-inactive':
                                !launchboxRemoteEnabled,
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
                  class="r-v2-scan-card__providers-group"
                >
                  <span class="r-v2-scan-card__providers-group-label">
                    {{ t("scan.section-providers-specific") }}
                  </span>
                  <ZASelect
                    v-model="metadataSources"
                    :items="specificProviders"
                    :label="t('scan.section-providers-specific')"
                    prefix-label="stacked"
                    item-title="name"
                    prepend-inner-icon="mdi-trophy-outline"
                    variant="outlined"
                    multiple
                    return-object
                    hide-details
                    chips
                    selected-list
                    closable-chips
                    chip-tone="plain"
                    show-all-option
                    @update:all-selected="specificAllSelected = $event"
                  >
                    <template #chip="{ item }">
                      <ScanProviderChip
                        :name="item.raw.name"
                        :logo-path="item.raw.logo_path"
                      />
                    </template>
                    <template #item="{ props: itemProps, item }">
                      <li v-bind="itemProps">
                        <ZAAvatar
                          :image="item.raw.logo_path"
                          size="22"
                          rounded="sm"
                        />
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
              </div>
              <div class="r-v2-scan-card__subsection">
                <span class="r-v2-scan-card__subsection-label">
                  {{ t("scan.section-proxies") }}
                </span>
                <div
                  class="r-v2-scan-card__matchers"
                  role="group"
                  :aria-label="t('scan.hash-matchers')"
                >
                  <ScanHashMatcher
                    v-for="matcher in hashMatchers"
                    :key="matcher.value"
                    :matcher="matcher"
                    :model-value="isHashMatcherOn(matcher)"
                    @update:model-value="setHashMatcher(matcher.value, $event)"
                  />
                </div>
              </div>
            </section>
            <section class="r-v2-scan-card__section">
              <h3 class="r-v2-scan-card__section-title">
                {{ t("scan.section-scan-type") }}
              </h3>
              <ZASelect
                class="r-v2-scan-card__type-select"
                v-model="scanType"
                :items="scanOptions"
                :label="t('scan.scan-options')"
                prefix-label="stacked"
                prepend-inner-icon="mdi-magnify-scan"
                append-inner-icon="mdi-chevron-down"
                hide-details
                variant="outlined"
                density="default"
              >
                <template #item="{ props: itemProps, item }">
                  <li v-bind="itemProps">
                    <div class="r-select__item-stack">
                      <div class="r-select__item-title">{{ item.title }}</div>
                      <div
                        v-if="item.raw.subtitle"
                        class="r-select__item-subtitle"
                      >
                        {{ item.raw.subtitle }}
                      </div>
                    </div>
                  </li>
                </template>
              </ZASelect>
            </section>
          </div>
          <ScanCardFooter />
        </section>
      </div>
      <ScanLiveProgress />
    </div>
    <OperationStatusPanel
      v-if="snapshot || checking || uncertain || actionError || disconnected"
      class="r-v2-scan__operation"
      :snapshot="snapshot"
      :checking="checking"
      :uncertain="uncertain"
      :disconnected="disconnected"
      :reconciling="reconciling"
      :action-error="actionError"
      :status="status"
      :has-more="hasMore"
      :loading-more="loadingMore"
      :can-manage="canManageScan"
      @load-more="libraryOperation.loadMore()"
      @stop="libraryOperation.cancel()"
      @resume="libraryOperation.resume()"
      @retry-status="libraryOperation.retryStatus()"
      @retry="libraryOperation.retry($event)"
    />
  </div>
</template>

<style src="@/v2/views/Scan.css"></style>
