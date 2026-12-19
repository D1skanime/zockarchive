<script setup lang="ts">
import { ZABtn, ZACollapsible, ZAEmptyState, ZATag } from "@v2/lib";
import axios from "axios";
import type { Emitter } from "mitt";
import { computed, inject, nextTick, ref } from "vue";
import { useI18n } from "vue-i18n";
import { useRouter } from "vue-router";
import type {
  DownloadManifestResponse,
  FolderDownloadCapabilitySchema,
  PcComponentSchema,
} from "@/__generated__";
import { ROUTES } from "@/plugins/router";
import type { Events } from "@/types/emitter";
import { formatBytes } from "@/utils";
import type { PcMatchableComponentKind } from "@/v2/components/MatchRom/types";
import { useBrowserDownloadQueue } from "@/v2/composables/useBrowserDownloadQueue";
import { useSnackbar } from "@/v2/composables/useSnackbar";
import api from "@/v2/data/adapters/legacy/services/api";
import DownloadManager from "./DownloadManager.vue";
import DownloadSelectionDialog, {
  type DownloadArchiveSet,
  type PreparedDownloadSelection,
} from "./DownloadSelectionDialog.vue";

defineOptions({ inheritAttrs: false });

const props = defineProps<{
  components: PcComponentSchema[];
  folderDownload?: FolderDownloadCapabilitySchema;
  romId: number;
  parentName?: string;
  platformName?: string;
  romFileName?: string;
  preparedSelection?: PreparedDownloadSelection;
  archiveSets?: DownloadArchiveSet[];
  archiveSetsState?: "idle" | "loading" | "ready" | "error";
  refresh?: () => Promise<void>;
}>();
const { t } = useI18n();
const snackbar = useSnackbar();
const router = useRouter();
const emitter = inject<Emitter<Events>>("emitter");
const showDownload = ref(false);
const queue = useBrowserDownloadQueue();
const preparingFolderDownload = ref(false);
const downloadError = ref<string | null>(null);
const folderDownloadIsPreparable = computed(
  () => props.folderDownload?.state === "preparable",
);

type DownloadStartFailure = "prepare" | "session" | "handoff";

function downloadStartFailureMessage(failure: DownloadStartFailure) {
  return t(`rom.download-${failure}-failed`);
}

function manifestFailureMessage(
  error: unknown,
  fallback: DownloadStartFailure,
) {
  if (axios.isAxiosError(error) && error.response?.status === 409) {
    return t("rom.download-manifest-unavailable");
  }
  return downloadStartFailureMessage(fallback);
}

function openDownloadSelection() {
  downloadError.value = null;
  showDownload.value = true;
}

function openComponentMatcher(component: PcComponentSchema) {
  if (component.kind === "unresolved") return;
  const target =
    component.kind === "base"
      ? {
          kind: "rom" as const,
          romId: props.romId,
          label: componentSearchLabel(component),
        }
      : {
          kind: "component" as const,
          romId: props.romId,
          componentId: component.id,
          componentKind: component.kind as PcMatchableComponentKind,
          label: componentSearchLabel(component),
        };
  emitter?.emit("showPcMatchRomDialog", {
    target,
    refresh: async () => {
      await props.refresh?.();
    },
  });
}

function openDlcDetails(componentId: number) {
  void router.push({
    name: ROUTES.PC_DLC,
    params: { rom: props.romId, component: componentId },
  });
}

async function startDownload(payload: {
  archiveSetId?: number;
  selectedMemberIds: number[];
  componentIds: number[];
  wholeFolder?: boolean;
}) {
  if (
    props.archiveSetsState === "loading" ||
    props.archiveSetsState === "error"
  ) {
    return;
  }
  downloadError.value = null;
  const preparesFolderDownload =
    payload.wholeFolder === true && folderDownloadIsPreparable.value;
  let failure: DownloadStartFailure = "prepare";
  if (preparesFolderDownload) preparingFolderDownload.value = true;
  try {
    if (preparesFolderDownload) {
      await api.post<void>(`/roms/${props.romId}/download-manifests`, {
        whole_folder: true,
        prepare_only: true,
      });
      await props.refresh?.();
      await nextTick();
      if (
        props.folderDownload?.state !== "ready" ||
        props.components.every(
          (component) => component.manifest_members.length === 0,
        )
      ) {
        throw new Error("folder_download_preparation_unavailable");
      }
      showDownload.value = true;
      return;
    }
    const response = await api.post<DownloadManifestResponse>(
      `/roms/${props.romId}/download-manifests`,
      payload.wholeFolder
        ? {
            whole_folder: true,
            ...(payload.selectedMemberIds.length
              ? { selected_member_ids: payload.selectedMemberIds }
              : {}),
          }
        : {
            archive_set_id: payload.archiveSetId,
            selected_member_ids: payload.selectedMemberIds,
            component_ids: payload.archiveSetId
              ? undefined
              : payload.componentIds,
          },
    );
    failure = "handoff";
    const started = await queue.start(response.data);
    if (!started) throw new Error("browser_handoff_unavailable");
  } catch (error) {
    console.error("[PcComponents] Could not start download", error);
    downloadError.value = manifestFailureMessage(error, failure);
    snackbar.error(downloadError.value);
  } finally {
    if (preparesFolderDownload) preparingFolderDownload.value = false;
  }
}

const COMPONENT_LABELS: Record<PcComponentSchema["kind"], string> = {
  base: "rom.pc-base-game",
  update: "rom.pc-updates",
  dlc: "rom.category-dlc",
  hotfix: "rom.pc-hotfixes",
  language_pack: "rom.pc-language-packs",
  extra: "rom.pc-extras",
  unresolved: "rom.pc-needs-classification",
  folder: "rom.file",
};
function componentLabel(component: PcComponentSchema) {
  return t(COMPONENT_LABELS[component.kind]);
}

function componentSearchLabel(component: PcComponentSchema) {
  const metadataName = component.component_metadata?.name?.trim();
  if (metadataName) return metadataName;
  const parentName = props.parentName?.trim();
  if (!parentName) return componentLabel(component);
  if (component.kind === "base") return parentName;

  // A component folder is often just "DLC". Its installer name, however,
  // normally carries the store title (for example ..._going_east.exe).
  const member = component.manifest_members[0]?.relative_path;
  const stem = member
    ?.split("/")
    .at(-1)
    ?.replace(/\.[^.]+$/, "")
    .replace(/^(?:setup|install|installer)[_. -]+/i, "")
    .replace(/(?:[_. -]+v?\d+(?:[._]\d+)+[a-z]*(?:[._ -]+\d+)*)$/i, "")
    .replace(/[_.-]+/g, " ")
    .trim();
  if (stem) {
    const parentWords = parentName.toLocaleLowerCase().split(/\s+/);
    const words = stem.toLocaleLowerCase().split(/\s+/);
    if (
      words.slice(0, parentWords.length).join(" ") === parentWords.join(" ") &&
      words.length > parentWords.length
    ) {
      return `${parentName} ${words
        .slice(parentWords.length)
        .map((word) => word.charAt(0).toUpperCase() + word.slice(1))
        .join(" ")}`;
    }
  }
  return `${parentName} ${componentLabel(component)}`;
}

function componentTitle(component: PcComponentSchema) {
  return component.component_metadata?.name ?? component.relative_path;
}

const GROUPS: Array<{ kind: PcComponentSchema["kind"]; label: string }> = [
  { kind: "base", label: "rom.pc-base-game" },
  { kind: "update", label: "rom.pc-updates" },
  { kind: "dlc", label: "rom.category-dlc" },
  { kind: "hotfix", label: "rom.pc-hotfixes" },
  { kind: "language_pack", label: "rom.pc-language-packs" },
  { kind: "extra", label: "rom.pc-extras" },
  { kind: "unresolved", label: "rom.pc-needs-classification" },
];

const groupedComponents = computed(() =>
  GROUPS.flatMap((group) => {
    const components = props.components.filter(
      (component) => component.kind === group.kind,
    );
    return components.length > 0
      ? [{ ...group, label: t(group.label), components }]
      : [];
  }),
);
</script>

<template>
  <section class="pc-components">
    <h3 class="pc-components__heading">{{ t("rom.game-downloads") }}</h3>
    <ZABtn
      class="align-self-start"
      data-testid="download-components"
      prepend-icon="mdi-download"
      :loading="archiveSetsState === 'loading' || preparingFolderDownload"
      :disabled="archiveSetsState === 'error' || preparingFolderDownload"
      @click="openDownloadSelection"
      >{{ t("rom.download-game") }}</ZABtn
    >
    <p v-if="archiveSetsState === 'error'" class="pc-components__error">
      {{ t("rom.download-failed-description") }}
    </p>
    <p v-if="downloadError" class="pc-components__error" role="alert">
      {{ downloadError }}
    </p>
    <DownloadSelectionDialog
      v-model="showDownload"
      :components="components"
      :folder-download="folderDownload"
      :prepared-selection="preparedSelection"
      :archive-sets="archiveSets"
      :rom-file-name="romFileName"
      :rom-name="parentName"
      :platform-name="platformName"
      @start="startDownload"
    />
    <DownloadManager :rom-id="romId" />

    <ZAEmptyState
      v-if="!folderDownload && groupedComponents.length === 0"
      icon="mdi-package-variant-closed"
      :title="t('rom.pc-no-components')"
    />

    <section
      v-if="!folderDownload"
      v-for="group in groupedComponents"
      :key="group.kind"
      class="pc-components__group"
      data-testid="pc-component-group"
    >
      <h4 class="pc-components__group-heading">{{ group.label }}</h4>
      <ZACollapsible
        v-for="component in group.components"
        :key="component.relative_path"
        :data-testid="`pc-component-${component.relative_path}`"
        :title="
          component.kind === 'base' ? group.label : componentTitle(component)
        "
        icon="mdi-folder-outline"
      >
        <div class="pc-components__manifest">
          <ZABtn
            v-if="component.kind === 'dlc'"
            data-testid="open-pc-dlc-details"
            size="small"
            variant="text"
            @click="openDlcDetails(component.id)"
          >
            {{ t("common.details") }}
          </ZABtn>
          <ZABtn
            v-if="component.kind !== 'unresolved'"
            :data-testid="`find-pc-component-metadata-${component.id}`"
            size="small"
            variant="text"
            prepend-icon="mdi-magnify"
            @click="openComponentMatcher(component)"
          >
            {{ t("rom.pc-find-metadata") }}
          </ZABtn>
          <div
            v-for="member in component.manifest_members"
            :key="member.relative_path"
            class="pc-components__member"
          >
            <span class="pc-components__path">{{ member.relative_path }}</span>
            <span class="pc-components__size">{{
              formatBytes(member.size_bytes)
            }}</span>
            <ZATag label="SHA-256" :text="member.sha256" mono />
          </div>
        </div>
      </ZACollapsible>
    </section>
  </section>
</template>

<style scoped>
.pc-components {
  display: flex;
  flex-direction: column;
  gap: var(--r-space-6);
}

.pc-components__heading,
.pc-components__group-heading {
  margin: 0;
  color: var(--r-color-fg);
}

.pc-components__heading {
  font-size: var(--r-font-size-md);
  font-weight: var(--r-font-weight-semibold);
}

.pc-components__error {
  margin: 0;
  color: var(--r-color-danger);
}

.pc-components__group {
  display: flex;
  flex-direction: column;
  gap: var(--r-space-3);
}

.pc-components__group-heading {
  font-size: var(--r-font-size-sm);
  font-weight: var(--r-font-weight-semibold);
  color: var(--r-color-fg-secondary);
}

.pc-components__manifest {
  display: flex;
  flex-direction: column;
  gap: var(--r-space-2);
  padding: var(--r-space-4) var(--r-space-5);
}

.pc-components__member {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--r-space-3);
  color: var(--r-color-fg-secondary);
  font-size: var(--r-font-size-sm);
}

.pc-components__path {
  flex: 1 1 14rem;
  overflow-wrap: anywhere;
}

.pc-components__size {
  color: var(--r-color-fg-muted);
}
</style>
