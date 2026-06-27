<script setup lang="ts">
import DealCrudPage from '../components/DealCrudPage.vue'

defineOptions({ name: 'DealVectorStore' })
</script>

<template>
  <DealCrudPage resource="vector-collections" />
</template>
