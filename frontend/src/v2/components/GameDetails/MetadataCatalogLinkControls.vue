<script setup lang="ts">
import { ZABtn } from "@v2/lib";
import { computed, ref } from "vue";
import { useI18n } from "vue-i18n";
import type { CatalogLinkStatusSchema } from "@/__generated__";
import { configApi } from "@/services/api/config";
import { useCan } from "@/v2/composables/useCan";
import { useConfirm } from "@/v2/composables/useConfirm";
import { useSnackbar } from "@/v2/composables/useSnackbar";

const props = defineProps<{
  romId?: number;
  componentId?: number;
  link: CatalogLinkStatusSchema | null | undefined;
}>();
const emit = defineEmits<{ changed: [] }>();
const { t } = useI18n();
const snackbar = useSnackbar();
const confirm = useConfirm();
const saving = ref(false);
const canManageCatalog = useCan("app.admin");
const hasAcceptedLink = computed(() => props.link?.state === "accepted");

async function rejectLink() {
  const link = props.link;
  if (!link || !hasAcceptedLink.value || saving.value) return;
  const confirmed = await confirm({
    title: t("settings.metadata-catalogs"),
    body: `${link.namespace} · ${link.catalog_id}`,
    confirmText: t("common.remove"),
  });
  if (!confirmed) return;
  const target =
    props.componentId !== undefined
      ? { component_id: props.componentId }
      : props.romId !== undefined
        ? { rom_id: props.romId }
        : null;
  if (!target) return;
  saving.value = true;
  try {
    await configApi.put("/metadata-catalog/links", {
      namespace: link.namespace,
      catalog_id: link.catalog_id,
      ...target,
      state: "rejected",
    });
    emit("changed");
  } catch (error) {
    console.error(error);
    snackbar.error(t("settings.failed"));
  } finally {
    saving.value = false;
  }
}
</script>

<template>
  <section class="metadata-catalog-link-controls" aria-live="polite">
    <p class="metadata-catalog-link-controls__label">
      {{ t("settings.metadata-catalogs") }}
    </p>
    <template v-if="link">
      <p class="metadata-catalog-link-controls__identity">
        {{ link.namespace }} · {{ link.catalog_id }}
      </p>
      <p class="metadata-catalog-link-controls__state">
        {{
          hasAcceptedLink
            ? t("settings.pc-automation.accepted")
            : t("common.not-linked")
        }}
      </p>
      <ZABtn
        v-if="hasAcceptedLink && canManageCatalog"
        color="warning"
        :loading="saving"
        @click="rejectLink"
      >
        {{ t("common.remove") }}
      </ZABtn>
    </template>
    <p v-else class="metadata-catalog-link-controls__state">
      {{ t("common.not-linked") }}
    </p>
  </section>
</template>

<style scoped>
.metadata-catalog-link-controls {
  margin: var(--r-space-3) 0;
  padding: var(--r-space-3);
  border: 1px solid var(--r-color-border);
  border-radius: var(--r-radius-md);
}
.metadata-catalog-link-controls__label,
.metadata-catalog-link-controls__identity,
.metadata-catalog-link-controls__state {
  margin: 0;
}
.metadata-catalog-link-controls__identity,
.metadata-catalog-link-controls__state {
  color: var(--r-color-fg-muted);
  overflow-wrap: anywhere;
}
.metadata-catalog-link-controls :deep(button) {
  margin-top: var(--r-space-2);
}
</style>
