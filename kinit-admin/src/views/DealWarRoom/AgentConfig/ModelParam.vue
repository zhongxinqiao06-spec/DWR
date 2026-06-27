<script setup lang="ts">
import { ref } from 'vue'
import { ElTabPane, ElTabs } from 'element-plus'
import DealCrudPage from '../components/DealCrudPage.vue'

defineOptions({ name: 'DealModelParam' })

const activeTab = ref('model-params')
</script>

<template>
  <ElTabs v-model="activeTab">
    <ElTabPane label="调用参数" name="model-params">
      <DealCrudPage resource="model-params" />
    </ElTabPane>
    <ElTabPane label="模型部署" name="model-deployments">
      <DealCrudPage resource="model-deployments" />
    </ElTabPane>
  </ElTabs>
</template>
