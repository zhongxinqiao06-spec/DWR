<script setup lang="ts">
import { ref } from 'vue'
import { ElTabPane, ElTabs } from 'element-plus'
import DealCrudPage from '../components/DealCrudPage.vue'

defineOptions({ name: 'DealToolPermission' })

const activeTab = ref('tool-permissions')
</script>

<template>
  <ElTabs v-model="activeTab">
    <ElTabPane label="基础工具权限" name="tool-permissions">
      <DealCrudPage resource="tool-permissions" />
    </ElTabPane>
    <ElTabPane label="MCP Server" name="mcp-servers">
      <DealCrudPage resource="mcp-servers" />
    </ElTabPane>
    <ElTabPane label="MCP Tool" name="mcp-tools">
      <DealCrudPage resource="mcp-tools" />
    </ElTabPane>
    <ElTabPane label="权限策略" name="mcp-policies">
      <DealCrudPage resource="mcp-policies" />
    </ElTabPane>
  </ElTabs>
</template>
