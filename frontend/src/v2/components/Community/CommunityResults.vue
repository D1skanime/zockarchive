<script setup lang="ts">
defineProps<{ split: boolean }>();
</script>

<template>
  <div class="community-results" :class="{ 'community-results--split': split }">
    <div class="d-flex flex-column ga-2"><slot /></div>
    <div><slot name="detail" /></div>
  </div>
</template>

<style scoped>
.community-results {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: var(--r-space-4);
}
@media (min-width: 900px) {
  .community-results--split {
    grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
  }
}
</style>
