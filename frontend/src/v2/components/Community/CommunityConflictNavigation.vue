<script setup lang="ts">
import { ZABtn } from "@v2/lib";
import { useI18n } from "vue-i18n";
import { useRoute, useRouter } from "vue-router";

const props = defineProps<{
  source: "contribution" | "evidence";
  id: string;
}>();
const { t } = useI18n();
const route = useRoute();
const router = useRouter();
function open() {
  const evidence = props.source === "evidence";
  const keys = evidence
    ? [
        "evidence_generation",
        "evidence_cursor",
        "ecatalog",
        "eplatform",
        "eprovider",
        "esource",
        "elanguage",
        "eregion",
        "estate",
        "ereview",
        "evalidity",
        "ecategory",
      ]
    : [
        "contribution_cursor",
        "cq",
        "cfield",
        "clocale",
        "cplatform",
        "cprovider",
        "cstatus",
      ];
  void router.push({
    query: {
      ...route.query,
      ...Object.fromEntries(keys.map((key) => [key, undefined])),
      tab: evidence ? "evidence" : "contributions",
      [evidence ? "eid" : "contribution_id"]: props.id,
    },
  });
}
</script>

<template>
  <ZABtn size="small" variant="text" @click="open">{{
    t("common.details")
  }}</ZABtn>
</template>
