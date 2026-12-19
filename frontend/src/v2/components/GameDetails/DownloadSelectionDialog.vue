<script setup lang="ts">
import { ZABtn, ZACheckbox, ZACollapsible, ZADialog } from "@v2/lib";
import { computed, ref, watch } from "vue";
import { useI18n } from "vue-i18n";
import { useRoute, useRouter } from "vue-router";
import type {
  FolderDownloadCapabilitySchema,
  PcComponentSchema,
} from "@/__generated__";
import { formatBytes } from "@/utils";
import DownloadModeSelector from "./DownloadModeSelector.vue";
import DownloadSelectionFooter from "./DownloadSelectionFooter.vue";
import SelectedManifestMembers from "./SelectedManifestMembers.vue";

export type DownloadCategory =
  | "main_game"
  | "updates_patches"
  | "dlcs"
  | "expansions"
  | "soundtrack"
  | "manual"
  | "artbook_extras"
  | "unassigned";
export type PreparedDownloadMember = {
  id: number;
  name: string;
  size_bytes: number;
  category: DownloadCategory;
  classification: string;
  preparation_state: "preparing" | "ready" | "unavailable";
  browser_readiness: string;
  default_selected: boolean;
};
export type PreparedDownloadSelection = {
  groups: Array<{
    category: DownloadCategory;
    member_count: number;
    total_size_bytes: number;
    selected_member_count: number;
    selected_size_bytes: number;
    members: PreparedDownloadMember[];
  }>;
  member_count: number;
  total_size_bytes: number;
  structure_bound_main_game: boolean;
};
export type DownloadArchiveSet = {
  id: number;
  name: string;
  members: Array<{
    component_id: number;
    manifest_member_id: number;
    position: number;
    required: boolean;
  }>;
};
const props = defineProps<{
  modelValue: boolean;
  components: PcComponentSchema[];
  folderDownload?: FolderDownloadCapabilitySchema;
  preparedSelection?: PreparedDownloadSelection;
  archiveSets?: DownloadArchiveSet[];
  romFileName?: string;
  romName?: string;
  platformName?: string;
}>();
const emit = defineEmits<{
  (e: "update:modelValue", value: boolean): void;
  (
    e: "start",
    payload: {
      archiveSetId?: number;
      selectedMemberIds: number[];
      componentIds: number[];
      wholeFolder?: boolean;
    },
  ): void;
}>();
const { t } = useI18n();
const route = useRoute();
const router = useRouter();
const selectedSet = ref<number>();
const selectedOptional = ref<number[]>([]);
const selectedMemberIds = ref<number[]>([]);
const expandedCategories = ref<DownloadCategory[]>([]);
const expandedComponentIds = ref<number[]>([]);
const isWholeFolder = computed(
  () => props.folderDownload?.state === "preparable",
);
const usesFolderInventory = computed(() => props.folderDownload !== undefined);
const currentSet = computed(() =>
  props.archiveSets?.find((set) => set.id === selectedSet.value),
);
const selectedPreparedMembers = computed(
  () =>
    props.preparedSelection?.groups
      .flatMap((group) => group.members)
      .filter(
        (member) =>
          member.preparation_state === "ready" &&
          selectedMemberIds.value.includes(member.id),
      ) ?? [],
);
const selectedMembers = computed(() =>
  props.preparedSelection
    ? selectedPreparedMembers.value.map((member) => member.id)
    : currentSet.value
      ? currentSet.value.members
          .filter(
            (member) =>
              member.required ||
              selectedOptional.value.includes(member.manifest_member_id),
          )
          .sort((a, b) => a.position - b.position)
          .map((member) => member.manifest_member_id)
      : selectedMemberIds.value,
);
const selectedComponentIds = computed(() =>
  props.components
    .filter((component) =>
      component.manifest_members.some((member) =>
        selectedMembers.value.includes(member.id),
      ),
    )
    .map((component) => component.id),
);
const missing = computed(
  () =>
    currentSet.value?.members.filter(
      (member) =>
        member.required &&
        !props.components.some(
          (component) => component.id === member.component_id,
        ),
    ) ?? [],
);
const selectionInvalid = computed(
  () =>
    selectedMembers.value.length === 0 ||
    (!props.preparedSelection &&
      !isWholeFolder.value &&
      missing.value.length > 0),
);
const selectedPreparedBytes = computed(() =>
  selectedPreparedMembers.value.reduce(
    (total, member) => total + member.size_bytes,
    0,
  ),
);
watch(
  () => props.modelValue,
  (open) => {
    if (!open) return;
    selectedSet.value = props.archiveSets?.[0]?.id;
    selectedOptional.value = [];
    expandedCategories.value = [];
    expandedComponentIds.value = [];
    selectedMemberIds.value = props.preparedSelection
      ? props.preparedSelection.groups
          .flatMap((group) => group.members)
          .filter((member) => member.default_selected)
          .map((member) => member.id)
      : isWholeFolder.value || props.archiveSets?.length
        ? []
        : props.components.flatMap((component) =>
            component.manifest_members.map((member) => member.id),
          );
  },
);
const groupLabels: Record<DownloadCategory, string> = {
  main_game: "rom.pc-base-game",
  updates_patches: "rom.pc-updates",
  dlcs: "rom.category-dlc",
  expansions: "rom.download-group-expansions",
  soundtrack: "rom.soundtrack",
  manual: "rom.manual",
  artbook_extras: "rom.download-group-artbook-extras",
  unassigned: "rom.download-group-unassigned",
};
function preparationLabel(member: PreparedDownloadMember) {
  if (member.preparation_state === "preparing")
    return t("rom.download-prepare-again");
  if (member.preparation_state === "unavailable")
    return t("rom.download-manifest-unavailable");
  return member.browser_readiness === "structure_bound"
    ? t("rom.download-reconstruction-guidance")
    : t("rom.download-browser-mode");
}
function groupMemberIds(category: DownloadCategory) {
  return (
    props.preparedSelection?.groups
      .find((group) => group.category === category)
      ?.members.filter((member) => member.preparation_state === "ready")
      .map((member) => member.id) ?? []
  );
}
function groupIsSelected(category: DownloadCategory) {
  const ids = groupMemberIds(category);
  return (
    ids.length > 0 && ids.every((id) => selectedMemberIds.value.includes(id))
  );
}
function groupIsIndeterminate(category: DownloadCategory) {
  const ids = groupMemberIds(category);
  return (
    ids.some((id) => selectedMemberIds.value.includes(id)) &&
    !groupIsSelected(category)
  );
}
function selectedGroupMemberCount(category: DownloadCategory) {
  return groupMemberIds(category).filter((id) =>
    selectedMemberIds.value.includes(id),
  ).length;
}
function setGroupSelected(category: DownloadCategory, selected: boolean) {
  const ids = groupMemberIds(category);
  selectedMemberIds.value = selected
    ? [...new Set([...selectedMemberIds.value, ...ids])]
    : selectedMemberIds.value.filter((id) => !ids.includes(id));
}
function setPreparedMemberSelected(id: number, selected: boolean) {
  selectedMemberIds.value = selected
    ? [...new Set([...selectedMemberIds.value, id])]
    : selectedMemberIds.value.filter((memberId) => memberId !== id);
}
function setCategoryExpanded(category: DownloadCategory, expanded: boolean) {
  expandedCategories.value = expanded
    ? [...new Set([...expandedCategories.value, category])]
    : expandedCategories.value.filter((item) => item !== category);
}
function componentFilesExpanded(componentId: number) {
  return expandedComponentIds.value.includes(componentId);
}
function setComponentFilesExpanded(componentId: number, expanded: boolean) {
  expandedComponentIds.value = expanded
    ? [...new Set([...expandedComponentIds.value, componentId])]
    : expandedComponentIds.value.filter((id) => id !== componentId);
}
function memberLabel(member: PcComponentSchema["manifest_members"][number]) {
  return member.relative_path || props.romFileName || t("rom.file");
}
function editAssignment(path: string) {
  emit("update:modelValue", false);
  void router.push({
    path: route.path,
    query: { ...route.query, tab: "files", subtab: "all", file: path },
  });
}
function start() {
  if (selectionInvalid.value) return;
  emit("start", {
    archiveSetId: props.preparedSelection ? undefined : selectedSet.value,
    selectedMemberIds: selectedMembers.value,
    componentIds: selectedComponentIds.value,
    wholeFolder: usesFolderInventory.value || undefined,
  });
  emit("update:modelValue", false);
}
</script>
<template>
  <ZADialog
    :model-value="modelValue"
    icon="mdi-download"
    :width="860"
    scroll-content
    @update:model-value="emit('update:modelValue', $event)"
  >
    <template #header>
      <span class="download-selection__dialog-title">
        <strong>{{ romName || t("rom.download-game") }}</strong>
        <span v-if="preparedSelection" class="download-selection__dialog-rom">{{
          [
            platformName,
            `${preparedSelection.member_count} ${t("rom.files")}`,
            formatBytes(preparedSelection.total_size_bytes),
          ]
            .filter(Boolean)
            .join(" · ")
        }}</span>
        <span v-else-if="platformName" class="download-selection__dialog-rom">{{
          platformName
        }}</span>
      </span>
    </template>
    <template #content>
      <div class="download-selection">
        <p v-if="preparedSelection?.structure_bound_main_game" role="status">
          {{ t("rom.download-reconstruction-guidance") }}
        </p>
        <template v-if="preparedSelection">
          <div
            v-for="group in preparedSelection.groups"
            :key="group.category"
            class="download-selection__group"
          >
            <ZACheckbox
              bare
              :model-value="groupIsSelected(group.category)"
              :indeterminate="groupIsIndeterminate(group.category)"
              :aria-label="t('rom.download-all')"
              :disabled="groupMemberIds(group.category).length === 0"
              @update:model-value="setGroupSelected(group.category, $event)"
            />
            <ZACollapsible
              :model-value="expandedCategories.includes(group.category)"
              :title="`${t(groupLabels[group.category])} · ${selectedGroupMemberCount(group.category)} / ${group.member_count} · ${formatBytes(group.total_size_bytes)}`"
              :data-testid="`download-group-${group.category}`"
              @update:model-value="setCategoryExpanded(group.category, $event)"
            >
              <div class="download-selection__members">
                <div
                  v-for="member in group.members"
                  :key="member.id"
                  class="download-selection__member"
                >
                  <ZACheckbox
                    :model-value="selectedMemberIds.includes(member.id)"
                    :disabled="member.preparation_state !== 'ready'"
                    :label="`${member.name} (${formatBytes(member.size_bytes)})`"
                    :subtitle="preparationLabel(member)"
                    @update:model-value="
                      setPreparedMemberSelected(member.id, $event)
                    "
                  />
                  <ZABtn
                    variant="text"
                    size="small"
                    @click.stop="editAssignment(member.name)"
                    >{{ t("common.edit") }}</ZABtn
                  >
                </div>
              </div>
            </ZACollapsible>
          </div>
        </template>
        <template v-else>
          <DownloadModeSelector />
          <ZACheckbox
            v-for="set in archiveSets"
            :key="set.id"
            :model-value="selectedSet === set.id"
            :label="set.name"
            variant="card"
            @update:model-value="selectedSet = set.id"
          />
          <div
            v-if="!isWholeFolder && !archiveSets?.length"
            class="download-selection__files"
          >
            <div
              v-for="component in components"
              :key="component.id"
              class="download-selection__component"
            >
              <ZACheckbox
                :model-value="
                  component.manifest_members.some((member) =>
                    selectedMemberIds.includes(member.id),
                  )
                "
                :label="component.relative_path"
                variant="card"
                @update:model-value="
                  (checked) =>
                    (selectedMemberIds = checked
                      ? [
                          ...new Set([
                            ...selectedMemberIds,
                            ...component.manifest_members.map(
                              (member) => member.id,
                            ),
                          ]),
                        ]
                      : selectedMemberIds.filter(
                          (id) =>
                            !component.manifest_members.some(
                              (member) => member.id === id,
                            ),
                        ))
                "
              />
              <ZACollapsible
                v-if="component.manifest_members.length"
                :model-value="componentFilesExpanded(component.id)"
                :title="t('rom.details')"
                attached
                @update:model-value="
                  setComponentFilesExpanded(component.id, $event)
                "
              >
                <div class="download-selection__members">
                  <div
                    v-for="member in component.manifest_members"
                    :key="member.id"
                    class="download-selection__member"
                  >
                    <ZACheckbox
                      :model-value="selectedMemberIds.includes(member.id)"
                      :label="`${memberLabel(member)} (${formatBytes(member.size_bytes)})`"
                      @update:model-value="
                        (checked) =>
                          (selectedMemberIds = checked
                            ? [...selectedMemberIds, member.id]
                            : selectedMemberIds.filter(
                                (id) => id !== member.id,
                              ))
                      "
                    />
                    <ZABtn
                      variant="text"
                      size="small"
                      @click.stop="editAssignment(member.relative_path)"
                      >{{ t("common.edit") }}</ZABtn
                    >
                  </div>
                </div>
              </ZACollapsible>
            </div>
          </div>
          <p v-if="missing.length" role="alert">
            {{ t("rom.download-required-missing") }}
          </p>
          <SelectedManifestMembers
            :components="components"
            :selected-member-ids="selectedMembers"
            :rom-file-name="romFileName"
          />
        </template>
      </div>
    </template>
    <template #footer>
      <DownloadSelectionFooter
        :disabled="selectionInvalid"
        :selected-bytes="selectedPreparedBytes"
        :selected-count="selectedMembers.length"
        :show-total="Boolean(preparedSelection)"
        @cancel="emit('update:modelValue', false)"
        @start="start"
      />
    </template>
  </ZADialog>
</template>
<style scoped>
.download-selection,
.download-selection__files,
.download-selection__members,
.download-selection__component,
.download-selection__group {
  display: flex;
  flex-direction: column;
  gap: var(--r-space-2);
}
.download-selection__member {
  display: flex;
  align-items: center;
  gap: var(--r-space-2);
}
.download-selection__member > :first-child {
  flex: 1;
}
.download-selection__dialog-title {
  display: inline-flex;
  flex-wrap: wrap;
  gap: var(--r-space-2);
}
.download-selection__dialog-rom {
  color: var(--r-color-fg-muted);
  font-size: var(--r-font-size-sm);
}
.download-selection__group {
  position: relative;
  padding-inline-start: calc(var(--r-touch-target) + var(--r-space-2));
}
.download-selection__group > .r-checkbox-wrap {
  position: absolute;
  inset-block-start: var(--r-space-4);
  inset-inline-start: var(--r-space-3);
  z-index: 1;
}
.download-selection {
  gap: var(--r-space-3);
}
.download-selection__members {
  padding: var(--r-space-3) var(--r-space-4);
}
</style>
