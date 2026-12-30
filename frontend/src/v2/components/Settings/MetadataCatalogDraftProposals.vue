<script setup lang="ts">
import { ZABtn, ZASwitch } from "@v2/lib";
import { computed, ref, watch } from "vue";
import { useI18n } from "vue-i18n";
import { configApi } from "@/services/api/config";
import { useSnackbar } from "@/v2/composables/useSnackbar";

interface CatalogDraftField {
  field: string;
  locale: string;
  value: string;
  rights_confirmed: boolean;
  public_context_confirmed: boolean;
  review_status: string;
  revision: number;
}

interface CatalogDraft {
  id: number;
  catalog_id: string;
  exportable_fields: number;
  fields: CatalogDraftField[];
}

interface CatalogProposalField {
  field: string;
  locale: string;
  value: string;
  provenance: Record<string, string>;
}

const props = defineProps<{ draftId: number; fields: CatalogDraftField[] }>();
const emit = defineEmits<{ saved: [draft: CatalogDraft] }>();
const snackbar = useSnackbar();
const { t } = useI18n();
const proposals = ref<CatalogProposalField[]>([]);
const approved = ref<Record<string, boolean>>({});
const publicContext = ref<Record<string, boolean>>({});
const loading = ref(false);
const saving = ref<string | null>(null);

const hasProposals = computed(() => proposals.value.length > 0);

function errorText(error: unknown) {
  return error instanceof Error ? error.message : String(error);
}

function proposalLabel(proposal: CatalogProposalField) {
  return proposal.field.replaceAll("_", " ");
}

async function load() {
  loading.value = true;
  approved.value = {};
  publicContext.value = {};
  try {
    proposals.value = (
      await configApi.get<{ fields: CatalogProposalField[] }>(
        `/metadata-catalog/curation/drafts/${props.draftId}/proposals`,
      )
    ).data.fields;
  } catch (error) {
    proposals.value = [];
    snackbar.error(errorText(error));
  } finally {
    loading.value = false;
  }
}

async function saveProposal(proposal: CatalogProposalField) {
  if (!approved.value[proposal.field]) return;
  saving.value = proposal.field;
  try {
    const { data } = await configApi.put<CatalogDraft>(
      `/metadata-catalog/curation/drafts/${props.draftId}/fields`,
      {
        field: proposal.field,
        locale: proposal.locale,
        value: proposal.value,
        provenance: proposal.provenance,
        rights_confirmed: true,
        public_context_confirmed:
          proposal.field === "learning_evidence" &&
          !!publicContext.value[proposal.field],
        expected_revision:
          props.fields.find(
            (field) =>
              field.field === proposal.field &&
              field.locale === proposal.locale,
          )?.revision ?? 0,
      },
    );
    emit("saved", data);
    snackbar.success("Reviewed proposal saved.");
  } catch (error) {
    snackbar.error(errorText(error));
  } finally {
    saving.value = null;
  }
}

watch(() => props.draftId, load, { immediate: true });
</script>

<template>
  <section
    class="d-flex flex-column ga-3"
    aria-labelledby="catalog-proposals-title"
  >
    <div>
      <h4 id="catalog-proposals-title" class="text-subtitle-2">
        Confirmed local learning proposals
      </h4>
      <p class="ma-0 text-medium-emphasis">
        These private suggestions come from confirmed provider links. Review and
        explicitly approve each field before it can enter an export package.
      </p>
    </div>
    <p v-if="loading" class="ma-0 text-medium-emphasis">Loading proposals…</p>
    <p v-else-if="!hasProposals" class="ma-0 text-medium-emphasis">
      No portable confirmed learning links are available for this draft.
    </p>
    <article
      v-for="proposal in proposals"
      :key="proposal.field"
      class="d-flex flex-column ga-2 pa-3 border rounded"
    >
      <strong class="text-capitalize">{{ proposalLabel(proposal) }}</strong>
      <code class="text-body-2 text-wrap">{{ proposal.value }}</code>
      <ZASwitch
        v-model="approved[proposal.field]"
        :label="`I approve this ${proposalLabel(proposal)} field for local export`"
      />
      <ZASwitch
        v-if="proposal.field === 'learning_evidence'"
        v-model="publicContext[proposal.field]"
        :label="t('community.public-evidence-context-confirmation')"
      />
      <p v-if="proposal.field === 'learning_evidence'">
        {{ t("community.public-evidence-context-note") }}
      </p>
      <ZABtn
        size="small"
        :disabled="!approved[proposal.field]"
        :loading="saving === proposal.field"
        @click="saveProposal(proposal)"
      >
        Save approved proposal
      </ZABtn>
    </article>
  </section>
</template>
