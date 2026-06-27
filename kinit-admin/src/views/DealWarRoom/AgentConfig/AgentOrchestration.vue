<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { ElDescriptions, ElDescriptionsItem, ElTabPane, ElTabs, ElTag } from 'element-plus'
import { ContentWrap } from '@/components/ContentWrap'
import { BaseButton } from '@/components/Button'
import { getDealWorkflowOptionsApi } from '@/api/deal/agentConfig'
import DealCrudPage from '../components/DealCrudPage.vue'

defineOptions({ name: 'DealAgentOrchestration' })

const loading = ref(false)
const activeTab = ref('vendor-advisor-agents')
const options = ref<any>({
  vendorAgents: [],
  buyerAgents: [],
  reviewAgents: [],
  runtimeProfiles: []
})

const agentGroups = computed(() => [
  { title: '乙方顾问', items: options.value.vendorAgents || [] },
  { title: '甲方对抗', items: options.value.buyerAgents || [] },
  { title: '裁判复盘', items: options.value.reviewAgents || [] }
])

const enabledCount = (items: any[]) =>
  items.filter((item) => item.enabled === 1 && item.status === 1).length

const loadOptions = async () => {
  loading.value = true
  try {
    const res = await getDealWorkflowOptionsApi()
    options.value = res.data || options.value
  } finally {
    loading.value = false
  }
}

const profileLabel = (agent: any) => {
  const profile = agent.effective_runtime_profile
  return profile?.profile_name || agent.effective_runtime_profile_source || '未配置'
}

const modelLabel = (agent: any) => {
  const profile = agent.effective_runtime_profile
  return (
    profile?.model_deployment?.model_name ||
    profile?.model_param?.model_name ||
    agent.legacy_model_param?.model_name ||
    '-'
  )
}

onMounted(loadOptions)
</script>

<template>
  <ContentWrap>
    <div class="agent-center-header">
      <div>
        <div class="deal-page-kicker">Agent 角色配置</div>
        <h2>Agent 编排中心</h2>
        <p>统一维护乙方顾问、甲方对抗、裁判复盘 Agent，并确认每个 Agent 实际生效的 Runtime Profile。</p>
      </div>
      <BaseButton type="primary" :loading="loading" @click="loadOptions">刷新</BaseButton>
    </div>

    <div v-loading="loading" class="agent-summary-grid">
      <div v-for="group in agentGroups" :key="group.title" class="agent-summary">
        <div class="summary-title">
          <strong>{{ group.title }}</strong>
          <ElTag size="small" type="success">{{ enabledCount(group.items) }} 启用</ElTag>
        </div>
        <ElDescriptions :column="1" border size="small">
          <ElDescriptionsItem v-for="agent in group.items.slice(0, 4)" :key="agent.id">
            <template #label>{{ agent.agent_name }}</template>
            <span class="summary-line">{{ profileLabel(agent) }} / {{ modelLabel(agent) }}</span>
          </ElDescriptionsItem>
        </ElDescriptions>
      </div>
    </div>
  </ContentWrap>

  <ElTabs v-model="activeTab" class="agent-tabs">
    <ElTabPane label="乙方顾问 Agent" name="vendor-advisor-agents">
      <DealCrudPage resource="vendor-advisor-agents" />
    </ElTabPane>
    <ElTabPane label="甲方对抗 Agent" name="buyer-opponent-agents">
      <DealCrudPage resource="buyer-opponent-agents" />
    </ElTabPane>
    <ElTabPane label="裁判复盘 Agent" name="review-agents">
      <DealCrudPage resource="review-agents" />
    </ElTabPane>
    <ElTabPane label="Runtime Profile" name="runtime-profiles">
      <DealCrudPage resource="runtime-profiles" />
    </ElTabPane>
  </ElTabs>
</template>

<style scoped lang="less">
.agent-center-header {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  align-items: flex-start;

  h2 {
    margin: 2px 0 6px;
    font-size: 20px;
    font-weight: 700;
  }

  p {
    margin: 0;
    color: var(--el-text-color-secondary);
    line-height: 1.5;
  }
}

.deal-page-kicker {
  color: var(--el-color-primary);
  font-size: 13px;
  font-weight: 600;
}

.agent-summary-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 12px;
  margin-top: 16px;
}

.agent-summary {
  min-width: 0;
}

.summary-title {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 8px;
}

.summary-line {
  display: inline-block;
  max-width: 100%;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  vertical-align: bottom;
}

.agent-tabs {
  margin-top: 12px;
}

@media (max-width: 960px) {
  .agent-center-header {
    flex-direction: column;
  }

  .agent-summary-grid {
    grid-template-columns: 1fr;
  }
}
</style>
