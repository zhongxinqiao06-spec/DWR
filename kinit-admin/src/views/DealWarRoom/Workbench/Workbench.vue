<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import {
  ElDescriptions,
  ElDescriptionsItem,
  ElDivider,
  ElInput,
  ElInputNumber,
  ElMessage,
  ElOption,
  ElSelect,
  ElSwitch,
  ElTabPane,
  ElTabs,
  ElTag,
  ElTimeline,
  ElTimelineItem
} from 'element-plus'
import { ContentWrap } from '@/components/ContentWrap'
import { BaseButton } from '@/components/Button'
import { getDealWorkflowOptionsApi } from '@/api/deal/agentConfig'
import {
  addInterventionApi,
  addRoundApi,
  dealWorkbenchApi,
  generateDecisionReportApi,
  getWorkbenchSummaryApi,
  runPressureTestApi,
  runVendorAssessmentApi,
  streamWorkbenchRunApi
} from '@/api/deal/workbench'

defineOptions({
  name: 'DealWorkbench'
})

type RunType = 'assessment' | 'pressure' | 'report'

const loading = ref(false)
const actionLoading = ref('')
const projects = ref<any[]>([])
const selectedProjectId = ref<number>()
const summary = ref<any>({})
const activeTab = ref('project')
const runtimeEvents = ref<any[]>([])
const runtimeText = ref('')
const workflowOptions = ref<any>({
  vendorAgents: [],
  buyerAgents: [],
  reviewAgents: [],
  runtimeProfiles: []
})
const seededRunConfig = ref(false)

const projectForm = reactive<any>({
  project_name: '',
  customer_name: '',
  customer_industry: '',
  customer_type: '',
  budget_range: '',
  expected_amount: undefined,
  expected_cycle_days: 90,
  project_stage: 'draft',
  source_channel: '',
  summary: ''
})

const runConfig = reactive<any>({
  vendor_agent_ids: [],
  buyer_agent_ids: [],
  review_agent_ids: [],
  runtime_profile_id: undefined,
  strict_config: true
})

const interventionForm = reactive<any>({
  intervention_type: 'baseline_update',
  buyer_feedback: '',
  selected_strategy: 'conditional_concession',
  baseline_changes_json: '',
  edited_reply: ''
})

const roundForm = reactive<any>({
  pressure_type: 'price',
  buyer_action: '',
  user_strategy: 'conditional_concession',
  external_reply: '',
  round_result: '',
  advisor_suggestion_json: ''
})

const selectedProject = computed(() => {
  return (
    projects.value.find((item) => item.id === selectedProjectId.value) ||
    summary.value.project ||
    null
  )
})

const enabledVendorAgents = computed(() => enabledAgents(workflowOptions.value.vendorAgents))
const enabledBuyerAgents = computed(() => enabledAgents(workflowOptions.value.buyerAgents))
const enabledReviewAgents = computed(() => enabledAgents(workflowOptions.value.reviewAgents))
const enabledRuntimeProfiles = computed(() => enabledAgents(workflowOptions.value.runtimeProfiles))

const enabledAgents = (rows: any[] = []) =>
  rows.filter((item) => item.enabled === 1 && item.status === 1)

const latest = (key: string) => {
  const rows = summary.value?.[key] || []
  return rows.length ? rows[0] : null
}

const compactJson = (value: any) => {
  if (!value) return '-'
  if (typeof value === 'string') return value
  return JSON.stringify(value, null, 2)
}

const agentLabel = (agent: any) => {
  const profile = agent.effective_runtime_profile
  const profileName = profile?.profile_name || 'Legacy'
  return `${agent.agent_name} / ${profileName}`
}

const eventTitle = (event: any) => {
  return event.agent_name || event.node_id || event.type || 'runtime'
}

const loadProjects = async () => {
  const res = await dealWorkbenchApi.list('projects', { page: 1, limit: 100 })
  projects.value = res.data || []
  if (!selectedProjectId.value && projects.value.length) {
    selectedProjectId.value = projects.value[0].id
  }
}

const loadWorkflowOptions = async () => {
  const res = await getDealWorkflowOptionsApi()
  workflowOptions.value = res.data || workflowOptions.value
  seedRunConfig()
}

const seedRunConfig = () => {
  if (seededRunConfig.value) return
  runConfig.vendor_agent_ids = enabledVendorAgents.value.map((item) => item.id)
  runConfig.buyer_agent_ids = enabledBuyerAgents.value.map((item) => item.id)
  runConfig.review_agent_ids = enabledReviewAgents.value.map((item) => item.id)
  seededRunConfig.value = true
}

const refreshSummary = async () => {
  if (!selectedProjectId.value) {
    summary.value = {}
    return
  }
  const res = await getWorkbenchSummaryApi(selectedProjectId.value)
  summary.value = res.data || {}
}

const reload = async () => {
  loading.value = true
  try {
    await Promise.all([loadProjects(), loadWorkflowOptions()])
    await refreshSummary()
  } finally {
    loading.value = false
  }
}

const createProject = async () => {
  actionLoading.value = 'project'
  try {
    const res = await dealWorkbenchApi.create('projects', projectForm)
    selectedProjectId.value = res.data?.id
    ElMessage.success('项目已创建')
    await reload()
  } finally {
    actionLoading.value = ''
  }
}

const buildRunPayload = (type: RunType) => {
  const payload: Record<string, any> = {
    strict_config: runConfig.strict_config
  }
  if (runConfig.runtime_profile_id) {
    payload.runtime_profile_id = runConfig.runtime_profile_id
  }
  if (type === 'assessment' && runConfig.vendor_agent_ids.length) {
    payload.vendor_agent_ids = runConfig.vendor_agent_ids
  }
  if (type === 'pressure' && runConfig.buyer_agent_ids.length) {
    payload.buyer_agent_ids = runConfig.buyer_agent_ids
  }
  if (type === 'report' && runConfig.review_agent_ids.length) {
    payload.review_agent_ids = runConfig.review_agent_ids
  }
  return payload
}

const runAction = async (type: RunType) => {
  if (!selectedProjectId.value) {
    ElMessage.warning('请先创建或选择项目')
    return
  }
  actionLoading.value = type
  runtimeEvents.value = []
  runtimeText.value = ''
  const payload = buildRunPayload(type)
  try {
    if (type === 'assessment') {
      const res = await runVendorAssessmentApi(selectedProjectId.value, payload)
      captureRuntimeEvents(res.data?.events || [])
      ElMessage.success('乙方初评已生成')
      activeTab.value = 'assessment'
    } else if (type === 'pressure') {
      const res = await runPressureTestApi(selectedProjectId.value, payload)
      captureRuntimeEvents(res.data?.events || [])
      ElMessage.success('甲方压力测试已生成')
      activeTab.value = 'pressure'
    } else {
      const res = await generateDecisionReportApi(selectedProjectId.value, payload)
      captureRuntimeEvents(res.data?.events || [])
      ElMessage.success('决策报告已生成')
      activeTab.value = 'report'
    }
    await refreshSummary()
  } finally {
    actionLoading.value = ''
  }
}

const captureRuntimeEvents = (events: any[]) => {
  runtimeEvents.value = events
  runtimeText.value = events
    .filter((event) => event.type === 'token' && event.content)
    .map((event) => event.content)
    .join('')
}

const runStreamAction = async (type: RunType) => {
  if (!selectedProjectId.value) {
    ElMessage.warning('请先创建或选择项目')
    return
  }
  actionLoading.value = `stream-${type}`
  runtimeEvents.value = []
  runtimeText.value = ''
  try {
    await streamWorkbenchRunApi(selectedProjectId.value, type, buildRunPayload(type), (event) => {
      runtimeEvents.value.push(event)
      if (event.type === 'token' && event.content) {
        runtimeText.value += event.content
      }
    })
    await refreshSummary()
  } finally {
    actionLoading.value = ''
  }
}

const saveIntervention = async () => {
  if (!selectedProjectId.value) return ElMessage.warning('请先选择项目')
  actionLoading.value = 'intervention'
  try {
    await addInterventionApi(selectedProjectId.value, interventionForm)
    ElMessage.success('用户介入已记录')
    await refreshSummary()
  } finally {
    actionLoading.value = ''
  }
}

const saveRound = async () => {
  if (!selectedProjectId.value) return ElMessage.warning('请先选择项目')
  actionLoading.value = 'round'
  try {
    await addRoundApi(selectedProjectId.value, roundForm)
    ElMessage.success('对抗回合已保存')
    await refreshSummary()
  } finally {
    actionLoading.value = ''
  }
}

onMounted(reload)
</script>

<template>
  <ContentWrap>
    <div v-loading="loading" class="deal-workbench">
      <div class="workbench-header">
        <div>
          <div class="workbench-kicker">乙方项目接单与甲方对抗推演 Agent</div>
          <h2>对抗工作台</h2>
          <p>项目导入、乙方初评、甲方压力测试、用户介入、回合记录、沟通话术和决策报告集中处理。</p>
        </div>
        <div class="workbench-actions">
          <ElSelect
            v-model="selectedProjectId"
            filterable
            clearable
            placeholder="选择项目"
            class="project-select"
            @change="refreshSummary"
          >
            <ElOption
              v-for="project in projects"
              :key="project.id"
              :label="project.project_name"
              :value="project.id"
            />
          </ElSelect>
          <BaseButton
            type="primary"
            :loading="actionLoading === 'assessment'"
            @click="runAction('assessment')"
          >
            运行初评
          </BaseButton>
          <BaseButton
            type="primary"
            :loading="actionLoading === 'pressure'"
            @click="runAction('pressure')"
          >
            运行压力测试
          </BaseButton>
          <BaseButton
            type="primary"
            :loading="actionLoading === 'report'"
            @click="runAction('report')"
          >
            生成决策报告
          </BaseButton>
          <BaseButton
            :loading="actionLoading === 'stream-assessment'"
            @click="runStreamAction('assessment')"
          >
            流式初评
          </BaseButton>
          <BaseButton
            :loading="actionLoading === 'stream-pressure'"
            @click="runStreamAction('pressure')"
          >
            流式压力
          </BaseButton>
          <BaseButton
            :loading="actionLoading === 'stream-report'"
            @click="runStreamAction('report')"
          >
            流式报告
          </BaseButton>
        </div>
      </div>

      <div v-if="selectedProject" class="project-strip">
        <span class="project-name">{{ selectedProject.project_name }}</span>
        <ElTag>{{ selectedProject.customer_name }}</ElTag>
        <ElTag type="info">{{ selectedProject.project_stage }}</ElTag>
        <span>报价 {{ selectedProject.expected_amount || '-' }}</span>
        <span>周期 {{ selectedProject.expected_cycle_days || '-' }} 天</span>
      </div>

      <div class="run-config-panel">
        <div class="run-config-title">Agent 运行配置</div>
        <div class="run-config-grid">
          <ElSelect
            v-model="runConfig.vendor_agent_ids"
            multiple
            collapse-tags
            collapse-tags-tooltip
            filterable
            placeholder="乙方顾问 Agent"
          >
            <ElOption
              v-for="agent in enabledVendorAgents"
              :key="agent.id"
              :label="agentLabel(agent)"
              :value="agent.id"
            />
          </ElSelect>
          <ElSelect
            v-model="runConfig.buyer_agent_ids"
            multiple
            collapse-tags
            collapse-tags-tooltip
            filterable
            placeholder="甲方对抗 Agent"
          >
            <ElOption
              v-for="agent in enabledBuyerAgents"
              :key="agent.id"
              :label="agentLabel(agent)"
              :value="agent.id"
            />
          </ElSelect>
          <ElSelect
            v-model="runConfig.review_agent_ids"
            multiple
            collapse-tags
            collapse-tags-tooltip
            filterable
            placeholder="裁判复盘 Agent"
          >
            <ElOption
              v-for="agent in enabledReviewAgents"
              :key="agent.id"
              :label="agentLabel(agent)"
              :value="agent.id"
            />
          </ElSelect>
          <ElSelect
            v-model="runConfig.runtime_profile_id"
            clearable
            filterable
            placeholder="临时指定 Runtime Profile"
          >
            <ElOption
              v-for="profile in enabledRuntimeProfiles"
              :key="profile.id"
              :label="`${profile.profile_name} / ${profile.agent_camp}`"
              :value="profile.id"
            />
          </ElSelect>
          <div class="strict-config">
            <span>严格校验配置</span>
            <ElSwitch v-model="runConfig.strict_config" />
          </div>
        </div>
      </div>

      <div v-if="runtimeEvents.length" class="runtime-panel">
        <pre class="runtime-text">{{ runtimeText || '等待模型输出...' }}</pre>
        <ElTimeline class="runtime-events">
          <ElTimelineItem
            v-for="event in runtimeEvents"
            :key="`${event.run_code || event.run_id}-${event.sequence}`"
            :timestamp="event.type"
          >
            <strong>{{ eventTitle(event) }}</strong>
            <span class="event-detail">
              {{ event.content || event.tool_code || event.message || event.sequence }}
            </span>
          </ElTimelineItem>
        </ElTimeline>
      </div>

      <ElTabs v-model="activeTab" class="workbench-tabs">
        <ElTabPane label="项目导入" name="project">
          <div class="section-grid">
            <div class="section-main">
              <div class="form-grid">
                <ElInput v-model="projectForm.project_name" placeholder="项目名称" />
                <ElInput v-model="projectForm.customer_name" placeholder="甲方名称" />
                <ElInput v-model="projectForm.customer_industry" placeholder="客户行业" />
                <ElInput v-model="projectForm.customer_type" placeholder="客户类型" />
                <ElInput v-model="projectForm.budget_range" placeholder="预算范围" />
                <ElInputNumber
                  v-model="projectForm.expected_amount"
                  placeholder="乙方预期报价"
                  class="full-input"
                />
                <ElInputNumber
                  v-model="projectForm.expected_cycle_days"
                  placeholder="预期周期天数"
                  class="full-input"
                />
                <ElInput v-model="projectForm.source_channel" placeholder="来源渠道" />
              </div>
              <ElInput
                v-model="projectForm.summary"
                type="textarea"
                :rows="4"
                placeholder="项目背景、甲方目标、已知压力"
              />
              <div class="section-actions">
                <BaseButton
                  type="primary"
                  :loading="actionLoading === 'project'"
                  @click="createProject"
                >
                  新建项目
                </BaseButton>
              </div>
            </div>
            <div class="section-side">
              <ElDescriptions :column="1" border>
                <ElDescriptionsItem label="当前项目">
                  {{ selectedProject?.project_name || '-' }}
                </ElDescriptionsItem>
                <ElDescriptionsItem label="甲方">
                  {{ selectedProject?.customer_name || '-' }}
                </ElDescriptionsItem>
                <ElDescriptionsItem label="阶段">
                  {{ selectedProject?.project_stage || '-' }}
                </ElDescriptionsItem>
                <ElDescriptionsItem label="摘要">
                  {{ selectedProject?.summary || '-' }}
                </ElDescriptionsItem>
              </ElDescriptions>
            </div>
          </div>
        </ElTabPane>

        <ElTabPane label="乙方初评" name="assessment">
          <pre class="json-panel">{{ compactJson(latest('assessments')) }}</pre>
        </ElTabPane>

        <ElTabPane label="甲方压力测试" name="pressure">
          <pre class="json-panel">{{ compactJson(latest('pressureTests')) }}</pre>
        </ElTabPane>

        <ElTabPane label="用户介入面板" name="intervention">
          <div class="section-grid">
            <div class="section-main">
              <div class="form-grid">
                <ElInput v-model="interventionForm.intervention_type" placeholder="介入类型" />
                <ElInput v-model="interventionForm.selected_strategy" placeholder="乙方策略" />
              </div>
              <ElInput
                v-model="interventionForm.buyer_feedback"
                type="textarea"
                :rows="3"
                placeholder="甲方新反馈"
              />
              <ElInput
                v-model="interventionForm.baseline_changes_json"
                type="textarea"
                :rows="3"
                placeholder="底线修改 JSON"
              />
              <ElInput
                v-model="interventionForm.edited_reply"
                type="textarea"
                :rows="4"
                placeholder="对外回复草稿"
              />
              <div class="section-actions">
                <BaseButton
                  type="primary"
                  :loading="actionLoading === 'intervention'"
                  @click="saveIntervention"
                >
                  保存介入
                </BaseButton>
              </div>
            </div>
            <div class="section-side">
              <ElTimeline>
                <ElTimelineItem
                  v-for="item in summary.interventions || []"
                  :key="item.id"
                  :timestamp="item.create_datetime"
                >
                  {{ item.intervention_type }}：{{ item.selected_strategy || '-' }}
                </ElTimelineItem>
              </ElTimeline>
            </div>
          </div>
        </ElTabPane>

        <ElTabPane label="对抗回合记录" name="rounds">
          <div class="section-grid">
            <div class="section-main">
              <div class="form-grid">
                <ElInput v-model="roundForm.pressure_type" placeholder="压力类型" />
                <ElInput v-model="roundForm.user_strategy" placeholder="用户策略" />
                <ElInput v-model="roundForm.round_result" placeholder="回合结果" />
              </div>
              <ElInput
                v-model="roundForm.buyer_action"
                type="textarea"
                :rows="3"
                placeholder="甲方动作"
              />
              <ElInput
                v-model="roundForm.advisor_suggestion_json"
                type="textarea"
                :rows="3"
                placeholder="乙方顾问建议 JSON"
              />
              <ElInput
                v-model="roundForm.external_reply"
                type="textarea"
                :rows="4"
                placeholder="对外回复"
              />
              <div class="section-actions">
                <BaseButton type="primary" :loading="actionLoading === 'round'" @click="saveRound">
                  保存回合
                </BaseButton>
              </div>
            </div>
            <div class="section-side">
              <ElTimeline>
                <ElTimelineItem
                  v-for="item in summary.rounds || []"
                  :key="item.id"
                  :timestamp="item.create_datetime"
                >
                  第 {{ item.round_no }} 轮 / {{ item.pressure_type }}：{{
                    item.round_result || '-'
                  }}
                </ElTimelineItem>
              </ElTimeline>
            </div>
          </div>
        </ElTabPane>

        <ElTabPane label="方案与底线管理" name="baseline">
          <pre class="json-panel">{{ compactJson(latest('baseline')) }}</pre>
        </ElTabPane>

        <ElTabPane label="最终沟通话术" name="scripts">
          <pre class="json-panel">{{ compactJson(latest('finalScripts')) }}</pre>
        </ElTabPane>

        <ElTabPane label="决策报告" name="report">
          <pre class="json-panel">{{ compactJson(latest('decisionReports')) }}</pre>
          <ElDivider />
          <ElTimeline>
            <ElTimelineItem
              v-for="trace in summary.traces || []"
              :key="trace.id"
              :timestamp="trace.create_datetime"
            >
              {{ trace.trace_type }}：{{ trace.summary }}
            </ElTimelineItem>
          </ElTimeline>
        </ElTabPane>
      </ElTabs>
    </div>
  </ContentWrap>
</template>

<style scoped lang="less">
.deal-workbench {
  min-height: 620px;
}

.workbench-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 18px;
  margin-bottom: 14px;

  h2 {
    margin: 2px 0 6px;
    font-size: 22px;
    font-weight: 700;
  }

  p {
    margin: 0;
    color: var(--el-text-color-secondary);
    line-height: 1.5;
  }
}

.workbench-kicker {
  color: var(--el-color-primary);
  font-size: 13px;
  font-weight: 600;
}

.workbench-actions {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  justify-content: flex-end;
}

.project-select {
  width: 280px;
}

.project-strip,
.run-config-panel {
  margin-bottom: 12px;
  border: 1px solid var(--el-border-color);
  border-radius: 6px;
  background: var(--el-fill-color-lighter);
}

.project-strip {
  display: flex;
  gap: 10px;
  align-items: center;
  flex-wrap: wrap;
  padding: 10px 12px;
}

.project-name {
  font-weight: 700;
}

.run-config-panel {
  padding: 12px;
}

.run-config-title {
  margin-bottom: 10px;
  font-weight: 700;
}

.run-config-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 10px;
  align-items: center;
}

.strict-config {
  display: flex;
  gap: 10px;
  align-items: center;
  color: var(--el-text-color-secondary);
}

.workbench-tabs {
  margin-top: 6px;
}

.runtime-panel {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 380px;
  gap: 14px;
  margin-bottom: 12px;
  padding: 12px;
  border: 1px solid var(--el-border-color);
  border-radius: 6px;
  background: var(--el-fill-color-lighter);
}

.runtime-text {
  min-height: 120px;
  margin: 0;
  white-space: pre-wrap;
  line-height: 1.6;
}

.runtime-events {
  max-height: 220px;
  overflow: auto;
}

.event-detail {
  margin-left: 6px;
  color: var(--el-text-color-secondary);
}

.section-grid {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 360px;
  gap: 16px;
  align-items: flex-start;
}

.section-main,
.section-side {
  min-width: 0;
}

.form-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
  margin-bottom: 10px;
}

.full-input {
  width: 100%;
}

.section-actions {
  margin-top: 12px;
  display: flex;
  justify-content: flex-end;
}

.json-panel {
  min-height: 220px;
  margin: 0;
  padding: 14px;
  overflow: auto;
  border: 1px solid var(--el-border-color);
  border-radius: 6px;
  background: var(--el-fill-color-lighter);
  color: var(--el-text-color-primary);
  line-height: 1.6;
  white-space: pre-wrap;
}

@media (max-width: 1100px) {
  .run-config-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 960px) {
  .workbench-header,
  .runtime-panel,
  .section-grid {
    display: block;
  }

  .workbench-actions,
  .project-select {
    width: 100%;
    margin-top: 10px;
  }

  .form-grid {
    grid-template-columns: 1fr;
  }

  .section-side,
  .runtime-events {
    margin-top: 14px;
  }
}
</style>
