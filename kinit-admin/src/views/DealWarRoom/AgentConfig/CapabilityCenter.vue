<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { ElAlert, ElTabPane, ElTabs, ElTag } from 'element-plus'
import { ContentWrap } from '@/components/ContentWrap'
import { BaseButton } from '@/components/Button'
import { getDealWorkflowOptionsApi } from '@/api/deal/agentConfig'
import DealCrudPage from '../components/DealCrudPage.vue'

defineOptions({ name: 'DealCapabilityCenter' })

const loading = ref(false)
const activeTab = ref('prompt-templates')
const options = ref<any>({
  prompts: [],
  schemas: [],
  skillDags: [],
  ragProfiles: [],
  mcpPolicies: []
})

const healthItems = computed(() => [
  { label: 'Prompt', count: options.value.prompts?.length || 0 },
  { label: 'Schema', count: options.value.schemas?.length || 0 },
  { label: 'SkillDAG', count: options.value.skillDags?.length || 0 },
  { label: 'RAG', count: options.value.ragProfiles?.length || 0 },
  { label: 'MCP Policy', count: options.value.mcpPolicies?.length || 0 }
])

const loadOptions = async () => {
  loading.value = true
  try {
    const res = await getDealWorkflowOptionsApi()
    options.value = res.data || options.value
  } finally {
    loading.value = false
  }
}

onMounted(loadOptions)
</script>

<template>
  <ContentWrap>
    <div class="capability-header">
      <div>
        <div class="deal-page-kicker">Agent 角色配置</div>
        <h2>能力编排中心</h2>
        <p>集中维护 Prompt、Output Schema、Skill DAG、MCP 权限和 RedisKV RAG 调度配置。</p>
      </div>
      <BaseButton type="primary" :loading="loading" @click="loadOptions">刷新</BaseButton>
    </div>

    <div v-loading="loading" class="capability-health">
      <ElTag v-for="item in healthItems" :key="item.label" type="success">
        {{ item.label }}：{{ item.count }}
      </ElTag>
    </div>
    <ElAlert
      class="capability-alert"
      title="SkillDAG 节点可引用 llm、rag、mcp_tool、skill、condition、human_gate、output；运行时会校验循环依赖、工具权限和 Schema。"
      type="info"
      :closable="false"
    />
  </ContentWrap>

  <ElTabs v-model="activeTab" class="capability-tabs">
    <ElTabPane label="Prompt 模板" name="prompt-templates">
      <DealCrudPage resource="prompt-templates" />
    </ElTabPane>
    <ElTabPane label="输出 Schema" name="output-schemas">
      <DealCrudPage resource="output-schemas" />
    </ElTabPane>
    <ElTabPane label="Skill 定义" name="skills">
      <DealCrudPage resource="skills" />
    </ElTabPane>
    <ElTabPane label="Skill DAG" name="skill-dags">
      <DealCrudPage resource="skill-dags" />
    </ElTabPane>
    <ElTabPane label="MCP Server" name="mcp-servers">
      <DealCrudPage resource="mcp-servers" />
    </ElTabPane>
    <ElTabPane label="MCP Tool" name="mcp-tools">
      <DealCrudPage resource="mcp-tools" />
    </ElTabPane>
    <ElTabPane label="MCP 权限策略" name="mcp-policies">
      <DealCrudPage resource="mcp-policies" />
    </ElTabPane>
    <ElTabPane label="RAG 调度" name="rag-profiles">
      <DealCrudPage resource="rag-profiles" />
    </ElTabPane>
  </ElTabs>
</template>

<style scoped lang="less">
.capability-header {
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

.capability-health {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  margin-top: 16px;
}

.capability-alert {
  margin-top: 12px;
}

.capability-tabs {
  margin-top: 12px;
}

@media (max-width: 768px) {
  .capability-header {
    flex-direction: column;
  }
}
</style>
