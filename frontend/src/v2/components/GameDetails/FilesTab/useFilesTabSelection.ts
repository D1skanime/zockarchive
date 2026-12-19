import { computed, ref, watch, type ComputedRef, type Ref } from "vue";
import type { DetailedRomSchema, RomFileSchema } from "@/__generated__";
import { getDownloadLink } from "@/utils";
import romApi from "@/v2/data/adapters/legacy/services/api/rom";

type Translate = (key: string) => string;
type Notify = {
  success: (message: string, options: { icon: string }) => void;
  error: (message: string, options: { icon: string }) => void;
};

interface FilesTabSelectionOptions {
  rom: Ref<DetailedRomSchema>;
  filteredFiles: ComputedRef<RomFileSchema[]>;
  subTab: Ref<string>;
  t: Translate;
  snackbar: Notify;
}

export function useFilesTabSelection({
  rom,
  filteredFiles,
  subTab,
  t,
  snackbar,
}: FilesTabSelectionOptions) {
  const selectedIds = ref<Set<number>>(new Set());

  watch([subTab, () => rom.value.id], () => {
    selectedIds.value = new Set();
  });

  const selectedCount = computed(
    () =>
      filteredFiles.value.filter((file) => selectedIds.value.has(file.id))
        .length,
  );
  const filteredCount = computed(() => filteredFiles.value.length);
  const visibleAllSelected = computed(
    () =>
      filteredCount.value > 0 && selectedCount.value === filteredCount.value,
  );
  const visibleSomeSelected = computed(
    () => selectedCount.value > 0 && !visibleAllSelected.value,
  );
  const selectedFiles = computed(() =>
    filteredFiles.value.filter((file) => selectedIds.value.has(file.id)),
  );

  function isSelected(file: RomFileSchema) {
    return selectedIds.value.has(file.id);
  }

  function toggleFile(file: RomFileSchema) {
    const next = new Set(selectedIds.value);
    if (next.has(file.id)) next.delete(file.id);
    else next.add(file.id);
    selectedIds.value = next;
  }

  function toggleVisible() {
    const next = new Set(selectedIds.value);
    for (const file of filteredFiles.value) {
      if (visibleAllSelected.value) next.delete(file.id);
      else next.add(file.id);
    }
    selectedIds.value = next;
  }

  function clearSelection() {
    selectedIds.value = new Set();
  }

  async function copyDownloadLink(url: string) {
    try {
      await navigator.clipboard.writeText(url);
      snackbar.success(t("rom.download-link-copied"), {
        icon: "mdi-check-bold",
      });
    } catch {
      snackbar.error(t("rom.download-link-copy-failed"), {
        icon: "mdi-close-circle",
      });
    }
  }

  async function downloadFile(file: RomFileSchema) {
    await romApi.downloadRom({ rom: rom.value, fileIDs: [file.id] });
  }

  async function downloadSelected() {
    if (selectedCount.value === 0) return;
    await romApi.downloadRom({
      rom: rom.value,
      fileIDs: selectedFiles.value.map((file) => file.id),
    });
  }

  async function copyFileLink(file: RomFileSchema) {
    await copyDownloadLink(
      getDownloadLink({ rom: rom.value, fileIDs: [file.id] }),
    );
  }

  async function copySelectedLink() {
    if (selectedCount.value === 0) return;
    await copyDownloadLink(
      getDownloadLink({
        rom: rom.value,
        fileIDs: selectedFiles.value.map((file) => file.id),
      }),
    );
  }

  return {
    clearSelection,
    copyFileLink,
    copySelectedLink,
    downloadFile,
    downloadSelected,
    filteredCount,
    isSelected,
    selectedCount,
    selectedFiles,
    toggleFile,
    toggleVisible,
    visibleAllSelected,
    visibleSomeSelected,
  };
}
