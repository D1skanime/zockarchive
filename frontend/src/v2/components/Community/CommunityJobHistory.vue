<script setup lang="ts">
import { ZAAlert, ZABtn } from "@v2/lib";
import { storeToRefs } from "pinia";
import { onMounted, ref } from "vue";
import { useI18n } from "vue-i18n";
import type { EditorialJobPage } from "@/__generated__";
import { configApi } from "@/services/api/config";
import CommunityJob from "@/v2/components/Community/CommunityJob.vue";
import { communityErrorKey } from "@/v2/components/Community/communityError";
import storeAuth from "@/v2/data/adapters/legacy/stores/auth";

const { t } = useI18n();
const { scopes } = storeToRefs(storeAuth());
const page = ref<EditorialJobPage | null>(null);
const selected = ref("");
const loading = ref(false);
const error = ref("");
async function load(after = "") {
  loading.value = true;
  error.value = "";
  try {
    page.value = (
      await configApi.get<EditorialJobPage>(
        "/metadata-catalog/curation/editorial-jobs",
        { params: { after: after || undefined, limit: 50 } },
      )
    ).data;
  } catch (cause) {
    error.value = communityErrorKey(cause);
  } finally {
    loading.value = false;
  }
}
onMounted(() => {
  if (scopes.value.includes("users.write")) void load();
});
</script>

<template>
  <section
    v-if="scopes.includes('users.write')"
    class="d-flex flex-column ga-2"
  >
    <h3>{{ t("settings.tasks") }}</h3>
    <ZAAlert v-if="error" type="error">{{ t(error) }}</ZAAlert>
    <p v-if="page && !page.items.length">{{ t("common.no-results") }}</p>
    <div
      v-for="job in page?.items"
      :key="job.id"
      class="d-flex flex-wrap ga-2 align-center"
    >
      <span
        >{{ job.created_at }} ·
        {{
          job.action === "translation_assignment"
            ? t("community.assign-translation")
            : t("community.review-start")
        }}</span
      >
      <ZABtn size="small" variant="text" @click="selected = job.id">{{
        t("common.details")
      }}</ZABtn>
    </div>
    <div class="d-flex ga-2">
      <ZABtn variant="text" :loading="loading" @click="load()">{{
        t("common.refresh")
      }}</ZABtn>
      <ZABtn
        v-if="page?.next_after"
        variant="text"
        @click="load(page.next_after)"
        >{{ t("common.next-page") }}</ZABtn
      >
    </div>
    <CommunityJob v-if="selected" :id="selected" @close="selected = ''" />
  </section>
</template>
