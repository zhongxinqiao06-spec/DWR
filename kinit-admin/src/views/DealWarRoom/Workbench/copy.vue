<script setup lang="ts">
import { computed, nextTick, onMounted, ref } from 'vue'
import { ElDialog, ElMessage, ElOption, ElSelect } from 'element-plus'
import {
  addInterventionApi,
  addRoundApi,
  dealWorkbenchApi,
  DealRuntimeEvent,
  streamWorkbenchRunApi
} from '@/api/deal/workbench'
import { getDealWorkflowOptionsApi } from '@/api/deal/agentConfig'
import { negotiationScenarios, NegotiationScenario, TalkOption } from './scenarios'

defineOptions({ name: 'DealWorkbench' })

interface DialogueRound {
  round: number
  scenario: NegotiationScenario
  vendorReply?: string
  runtimeOutput?: Record<string, any>
}

type RuntimeType = 'assessment' | 'pressure' | 'report'

const angleNames = ['采购视角', '项目视角', '业务视角', '财务视角', '法务视角']
const angleMarks = ['采', '项', '业', '财', '法']
const scenes = ['预算试探', '乙方回应', '条件交换', '付款验收', '收口促成']
const quickInterventions = [
  { label: '柔和但不让价', value: '语气柔和，但不要继续让价。' },
  { label: '降价换范围', value: '允许降价，但必须砍掉移动端和大屏。' },
  { label: '强化付款', value: '首付款必须 30%，否则不接。' },
  { label: '改成 MVP', value: '90 天只承诺 MVP，完整范围二期。' },
  { label: '卡验收', value: '拒绝主观验收，必须绑定清单和测试用例。' }
]

const cloneScenario = (scenario: NegotiationScenario): NegotiationScenario =>
<<<<<<< HEAD
  JSON.parse(JSON.stringify(scenario)) as NegotiationScenario
=======
  JSON.parse(JSON.stringify(scenario))
>>>>>>> 9fd951064840c8cc323aeabb5c6ad65f562cc241

const scenarios = ref<NegotiationScenario[]>(negotiationScenarios.map(cloneScenario))
const dialogueRounds = ref<DialogueRound[]>([])
const scenarioIndex = ref(0)
const selectedOption = ref(-1)
const replyDraft = ref('请从右侧选择一条 Agent 提供的话术，或直接输入乙方回应。')
const intervention = ref('')
const reportVisible = ref(false)
const talkBoard = ref<HTMLElement>()
const loading = ref(false)
const runningType = ref<RuntimeType | ''>('')
const projects = ref<any[]>([])
const workflowOptions = ref<Record<string, any>>({})
const selectedProjectId = ref<number>()
const selectedVendorAgentIds = ref<number[]>([])
const selectedBuyerAgentIds = ref<number[]>([])
const selectedReviewAgentIds = ref<number[]>([])
const runtimeEvents = ref<DealRuntimeEvent[]>([])
const tokenBlocks = ref<Record<string, { key: string; title: string; content: string }>>({})
const assessmentOutput = ref<Record<string, any>>()
const pressureOutput = ref<Record<string, any>>()
const reportOutput = ref<Record<string, any>>()

const currentProject = computed(() =>
  projects.value.find((item) => item.id === selectedProjectId.value)
)
const currentScenario = computed(
  () => dialogueRounds.value.at(-1)?.scenario || scenarios.value[scenarioIndex.value]
)
const currentRound = computed(() => dialogueRounds.value.length)
const activeAngle = computed(() => Math.max(...currentScenario.value.weights))
const isRunning = computed(() => Boolean(runningType.value))
const mainStatus = computed(() => {
  const current = dialogueRounds.value.at(-1)
  if (isRunning.value) return 'Agent 正在流式运行'
  if (!current) return '等待甲方压力测试'
  return current?.vendorReply ? '乙方已回应，等待甲方继续发难' : '等待乙方手动回应'
})
const vendorAgents = computed(() => enabledAgents(workflowOptions.value.vendorAgents || []))
const buyerAgents = computed(() => enabledAgents(workflowOptions.value.buyerAgents || []))
const reviewAgents = computed(() => enabledAgents(workflowOptions.value.reviewAgents || []))
const traceItems = computed(() => runtimeEvents.value.slice(-80).reverse())
const tokenBlockList = computed(() => Object.values(tokenBlocks.value))
const reportDecisionText = computed(() => {
  const decision = reportOutput.value?.decision || 'conditional_accept'
  const score = reportOutput.value?.decision_score
  return `${decision}${score ? ` / ${score} 分` : ''}`
})

const riskClass = (risk: string) => {
  if (risk === '推荐' || risk === '稳健') return 'green'
  if (risk === '强硬') return 'red'
  return 'warn'
}

<<<<<<< HEAD
const sceneStatus = (index: number) => {
  const activeIndex = Math.min(Math.floor((currentRound.value - 1) / 2), scenes.length - 1)
  if (index < activeIndex) return 'done'
  if (index === activeIndex) return 'on'
  return ''
=======
const enabledAgents = (rows: any[]) =>
  rows.filter((item) => item.enabled === 1 && item.status === 1)

const agentRuntimeProfile = (agent: any) => agent.effective_runtime_profile || {}

const agentModelLabel = (agent: any) => {
  const profile = agentRuntimeProfile(agent)
  const deployment = profile.model_deployment || {}
  const provider = deployment.provider_name || deployment.provider_code || '未解析供应商'
  const model =
    deployment.model_name ||
    deployment.model_code ||
    profile.model_param?.model_name ||
    '未绑定模型'
  return `${provider} / ${model}`
}

const agentOptionLabel = (agent: any) =>
  `${agent.agent_name}｜${agent.advisor_type || agent.agent_type || 'agent'}｜${agentModelLabel(agent)}`

const shortJson = (value: any) => {
  if (!value) return ''
  if (typeof value === 'string') return value
  return JSON.stringify(value, null, 2)
>>>>>>> 9fd951064840c8cc323aeabb5c6ad65f562cc241
}

const scrollToLatest = async () => {
  await nextTick()
  if (talkBoard.value) talkBoard.value.scrollTop = talkBoard.value.scrollHeight
}

const setDefaultAgentSelections = () => {
  if (!selectedVendorAgentIds.value.length) {
    selectedVendorAgentIds.value = vendorAgents.value.map((item) => item.id)
  }
  if (!selectedBuyerAgentIds.value.length) {
    selectedBuyerAgentIds.value = buyerAgents.value.map((item) => item.id)
  }
  if (!selectedReviewAgentIds.value.length) {
    selectedReviewAgentIds.value = reviewAgents.value.map((item) => item.id)
  }
}

const loadWorkbenchData = async () => {
  loading.value = true
  try {
    const [projectRes, optionRes] = await Promise.all([
      dealWorkbenchApi.list('projects', { limit: 200, v_order_field: 'sort' }),
      getDealWorkflowOptionsApi()
    ])
    projects.value = projectRes.data || []
    workflowOptions.value = optionRes.data || {}
    if (!selectedProjectId.value && projects.value.length) {
      selectedProjectId.value = projects.value[0].id
    }
    setDefaultAgentSelections()
  } catch (error: any) {
    ElMessage.error(error?.message || '加载工作台配置失败')
  } finally {
    loading.value = false
  }
}

const ensureProject = () => {
  if (!selectedProjectId.value) {
    ElMessage.warning('请先选择项目')
    return false
  }
  return true
}

const conversationPayload = () =>
  dialogueRounds.value.map((item) => ({
    round: item.round,
    buyer_action: item.scenario.buyer,
    pressure_tags: item.scenario.tags,
    vendor_reply: item.vendorReply,
    runtime_output: item.runtimeOutput
  }))

const selectedStrategy = () =>
  selectedOption.value >= 0 ? currentScenario.value.options[selectedOption.value]?.title : undefined

const runtimePayload = (type: RuntimeType) => ({
  strict_config: true,
  query: `${currentProject.value?.project_name || ''} ${currentScenario.value.intent || ''}`.trim(),
  buyer_feedback: currentScenario.value.buyer,
  selected_strategy: selectedStrategy(),
  baseline: {
    user_intervention: intervention.value,
    reply_draft: replyDraft.value,
    project: currentProject.value
  },
  conversation: conversationPayload(),
  ...(type === 'assessment' ? { vendor_agent_ids: selectedVendorAgentIds.value } : {}),
  ...(type === 'pressure'
    ? {
        buyer_agent_ids: selectedBuyerAgentIds.value,
        pressure_types_json: currentScenario.value.tags
      }
    : {}),
  ...(type === 'report' ? { review_agent_ids: selectedReviewAgentIds.value } : {})
})

const resetRuntimeTrace = () => {
  runtimeEvents.value = []
  tokenBlocks.value = {}
}

const traceTitle = (event: DealRuntimeEvent) => {
  const agentName = event.agent_name ? `${event.agent_name} · ` : ''
  return `${agentName}${event.type}${event.node_id ? ` / ${event.node_id}` : ''}`
}

const handleRuntimeEvent = (type: RuntimeType, event: DealRuntimeEvent) => {
  runtimeEvents.value.push(event)
  if (event.type === 'token') {
    const key = `${event.agent_id || event.agent_name || 'agent'}:${event.node_id || 'llm'}`
    const title = `${event.agent_name || 'Agent'} / ${event.node_id || 'llm'}`
    tokenBlocks.value[key] = {
      key,
      title,
      content: `${tokenBlocks.value[key]?.content || ''}${event.content || ''}`
    }
  }
  if (event.type === 'error') {
    ElMessage.error(event.message || 'Agent 运行链路执行失败')
  }
  if (event.type === 'done') {
    applyRuntimeOutput(type, event.output || {})
  }
}

const applyRuntimeOutput = (type: RuntimeType, output: Record<string, any>) => {
  if (type === 'assessment') {
    assessmentOutput.value = output
    currentScenario.value.tips = buildAssessmentTips(output)
    return
  }
  if (type === 'pressure') {
    pressureOutput.value = output
    appendPressureRound(output)
    return
  }
  reportOutput.value = output
  reportVisible.value = true
}

const buildAssessmentTips = (output: Record<string, any>) =>
  ['technical', 'delivery', 'finance', 'legal', 'sales', 'executive']
    .map((key) => {
      const item = output[key]
      if (!item) return ''
      return `${key}：${item.risk || item.suggestion || item.strategy || item.reason || item.level || item.decision}`
    })
    .filter(Boolean)

const pressureWeights = (types: string[] = []) => {
  const set = new Set(types)
  return [
    set.has('price') ? 92 : 42,
    set.has('schedule') ? 88 : 38,
    set.has('scope') ? 86 : 44,
    set.has('payment') ? 84 : 36,
    set.has('acceptance') || set.has('challenge') ? 80 : 32
  ]
}

const buildTalkOptionsFromPressure = (output: Record<string, any>): TalkOption[] => {
  const buyerAction = output.buyer_action || '甲方提出新的价格、周期、范围或付款压力。'
  const finance = assessmentOutput.value?.finance || {}
  const delivery = assessmentOutput.value?.delivery || {}
  return [
    {
      title: '守住底线，条件交换',
      risk: '推荐',
      text: `针对“${buyerAction}”，建议保持合作态度，但把任何让步绑定到范围、付款或验收条件上。${finance.suggestion || ''}`,
      meta: ['守底线', '条件交换', '用户确认']
    },
    {
      title: '拆分一期范围',
      risk: '稳健',
      text: `可以接受甲方部分目标，但一期只承诺核心范围。${delivery.risk || '周期、范围和验收标准需要同步冻结。'}`,
      meta: ['拆范围', '稳交付', '降风险']
    },
    {
      title: '强边界回应',
      risk: '强硬',
      text: '如果甲方坚持低价、压周期和扩范围同时成立，乙方不建议贸然承诺，应明确该组合会影响交付质量和项目现金流。',
      meta: ['防亏损', '防失控', '高压回应']
    }
  ]
}

const appendPressureRound = (output: Record<string, any>) => {
  const types = output.pressure_types || ['price', 'schedule', 'scope']
  const tags = Array.isArray(types) ? types : ['pressure']
  const scenario: NegotiationScenario = {
    intent: '甲方对抗 Agent 已基于当前项目和历史对话生成新的压力测试。',
    buyer: output.buyer_action || cloneScenario(scenarios.value[0]).buyer,
    tags,
    weights: pressureWeights(tags),
    angles: [
      output.price_pressure?.script || '甲方尝试继续压低价格。',
      output.schedule_pressure?.script || '甲方要求压缩上线周期。',
      output.scope_pressure?.script || '甲方要求扩展一期范围。',
      output.payment_pressure?.script || '甲方试图压低首付款或拉长尾款账期。',
      output.acceptance_pressure?.script || output.challenge?.script || '甲方对报价和验收提出质疑。'
    ],
    options: buildTalkOptionsFromPressure(output),
    tips: buildAssessmentTips(assessmentOutput.value || {})
  }
  scenarioIndex.value = dialogueRounds.value.length % scenarios.value.length
  dialogueRounds.value.push({
    round: dialogueRounds.value.length + 1,
<<<<<<< HEAD
    scenario: cloneScenario(scenarios.value[nextIndex])
=======
    scenario,
    runtimeOutput: output
>>>>>>> 9fd951064840c8cc323aeabb5c6ad65f562cc241
  })
  selectedOption.value = -1
  replyDraft.value = '请选择右侧 Agent 提供的话术，或手动输入乙方回应。'
  scrollToLatest()
}

const runRuntime = async (type: RuntimeType) => {
  if (isRunning.value || !ensureProject()) return
  if (type === 'assessment' && !selectedVendorAgentIds.value.length) {
    ElMessage.warning('请至少选择一个乙方顾问 Agent')
    return
  }
  if (type === 'pressure' && !selectedBuyerAgentIds.value.length) {
    ElMessage.warning('请至少选择一个甲方对抗 Agent')
    return
  }
  if (type === 'report' && !selectedReviewAgentIds.value.length) {
    ElMessage.warning('请至少选择一个裁判复盘 Agent')
    return
  }
  resetRuntimeTrace()
  runningType.value = type
  try {
    await streamWorkbenchRunApi(selectedProjectId.value!, type, runtimePayload(type), (event) =>
      handleRuntimeEvent(type, event)
    )
  } catch (error: any) {
    const message = error?.message || 'Agent 运行链路连接失败'
    runtimeEvents.value.push({ type: 'error', message })
    ElMessage.error(message)
  } finally {
    runningType.value = ''
  }
}

const buyerNext = () => {
  runRuntime('pressure')
}

const selectOption = (option: TalkOption, index: number) => {
  selectedOption.value = index
  replyDraft.value = option.text
}

const applyQuickIntervention = (value: string) => {
  intervention.value = value
}

const rewriteOptions = () => {
  const requirement = intervention.value.trim()
  if (!requirement) {
    ElMessage.warning('请先输入或选择干预要求')
    return
  }

  currentScenario.value.options = currentScenario.value.options.map((option, index) => ({
    ...option,
    title:
      index === 0 && !option.title.includes('已修订') ? `${option.title}（已修订）` : option.title,
    text: option.text.includes('【乙方操作者要求】')
      ? option.text.replace(/【乙方操作者要求】[\s\S]*$/, `【乙方操作者要求】${requirement}`)
      : `${option.text}\n\n【乙方操作者要求】${requirement}`
  }))
  selectedOption.value = 0
  replyDraft.value = currentScenario.value.options[0].text
  intervention.value = ''
  ElMessage.success('候选话术已按干预要求改写')
}

const sendVendor = async () => {
  const latest = dialogueRounds.value.at(-1)
  const text = replyDraft.value.trim()
  if (!ensureProject()) return
  if (!latest) return
  if (!text || text.startsWith('请选择')) {
    ElMessage.warning('请先选择或编辑乙方回应')
    return
  }
  try {
    await addInterventionApi(selectedProjectId.value!, {
      intervention_type: 'vendor_reply',
      buyer_feedback: latest.scenario.buyer,
      selected_strategy: selectedStrategy(),
      edited_reply: text,
      baseline_changes_json: {
        intervention: intervention.value,
        selected_option: currentScenario.value.options[selectedOption.value]
      }
    })
    await addRoundApi(selectedProjectId.value!, {
      pressure_type: latest.scenario.tags[0] || 'pressure',
      buyer_action: latest.scenario.buyer,
      advisor_suggestion_json: {
        options: currentScenario.value.options,
        assessment: assessmentOutput.value,
        pressure: latest.runtimeOutput
      },
      user_strategy: selectedStrategy(),
      external_reply: text,
      round_result: 'vendor_replied',
      risk_delta_json: {
        pressure_level: pressureOutput.value?.pressure_level,
        tags: latest.scenario.tags
      }
    })
    latest.vendorReply = text
    ElMessage.success('乙方回应已进入谈判记录')
    scrollToLatest()
  } catch (error: any) {
    ElMessage.error(error?.message || '保存乙方回应失败')
  }
}

const clearDraft = () => {
  replyDraft.value = ''
  selectedOption.value = -1
}

onMounted(loadWorkbenchData)
</script>

<template>
  <div class="workbench-page">
<<<<<<< HEAD
    <div class="bg-circuit" aria-hidden="true"></div>
    <div class="bg-vortex" aria-hidden="true"></div>
    <div class="ambient ambient-a" aria-hidden="true"></div>
    <div class="ambient ambient-b" aria-hidden="true"></div>
    <div class="lens-flare lens-flare--h" aria-hidden="true"></div>
    <div class="lens-flare lens-flare--v" aria-hidden="true"></div>
    <div class="star-dust" aria-hidden="true"></div>
    <header class="workbench-header">
=======
    <header class="workbench-header" v-loading="loading">
>>>>>>> 9fd951064840c8cc323aeabb5c6ad65f562cc241
      <div class="brand">
        <div class="logo">DW</div>
        <div class="brand-copy">
          <div class="brand-title">DealWarRoom｜真实 Agent 对抗调试台</div>
          <div class="brand-sub"
            >Agent 读取已配置运行配置档案、模型、SkillDAG、RAG 和
            MCP；乙方仍由用户确认后发言</div
          >
        </div>
      </div>
      <div class="top-meta">
        <span class="pill">{{ currentProject?.project_name || '未选择项目' }}</span>
        <span class="pill red">风险：高</span>
        <span class="pill warn">第 {{ currentRound }} 轮</span>
<<<<<<< HEAD
        <button type="button" class="btn btn-ghost" @click="buyerNext">甲方继续发难</button>
        <button type="button" class="btn btn-neon" @click="reportVisible = true">生成谈判预案</button>
=======
        <button type="button" :disabled="isRunning || !selectedProjectId" @click="buyerNext"
          >甲方继续发难</button
        >
        <button
          type="button"
          class="primary"
          :disabled="isRunning || !selectedProjectId"
          @click="runRuntime('report')"
          >生成谈判预案</button
        >
>>>>>>> 9fd951064840c8cc323aeabb5c6ad65f562cc241
      </div>
    </header>

    <section class="runtime-config">
      <div class="config-field project-field">
        <label>项目</label>
        <ElSelect
          v-model="selectedProjectId"
          filterable
          placeholder="选择项目"
          no-data-text="请先在项目导入中创建项目"
        >
          <ElOption
            v-for="project in projects"
            :key="project.id"
            :label="`${project.project_name} / ${project.customer_name || '-'}`"
            :value="project.id"
          />
        </ElSelect>
      </div>
      <div class="config-field">
        <label>乙方顾问 Agent</label>
        <ElSelect
          v-model="selectedVendorAgentIds"
          multiple
          collapse-tags
          collapse-tags-tooltip
          filterable
          placeholder="选择乙方顾问"
        >
          <ElOption
            v-for="agent in vendorAgents"
            :key="agent.id"
            :label="agentOptionLabel(agent)"
            :value="agent.id"
          />
        </ElSelect>
      </div>
      <div class="config-field">
        <label>甲方对抗 Agent</label>
        <ElSelect
          v-model="selectedBuyerAgentIds"
          multiple
          collapse-tags
          collapse-tags-tooltip
          filterable
          placeholder="选择甲方 Agent"
        >
          <ElOption
            v-for="agent in buyerAgents"
            :key="agent.id"
            :label="agentOptionLabel(agent)"
            :value="agent.id"
          />
        </ElSelect>
      </div>
      <div class="config-field">
        <label>裁判复盘 Agent</label>
        <ElSelect
          v-model="selectedReviewAgentIds"
          multiple
          collapse-tags
          collapse-tags-tooltip
          filterable
          placeholder="选择裁判 Agent"
        >
          <ElOption
            v-for="agent in reviewAgents"
            :key="agent.id"
            :label="agentOptionLabel(agent)"
            :value="agent.id"
          />
        </ElSelect>
      </div>
      <div class="config-actions">
        <button
          type="button"
          class="green"
          :disabled="isRunning || !selectedProjectId"
          @click="runRuntime('assessment')"
        >
          {{ runningType === 'assessment' ? '初评运行中' : '运行乙方初评' }}
        </button>
        <button type="button" :disabled="isRunning" @click="loadWorkbenchData">刷新配置</button>
      </div>
    </section>

    <main class="workbench-grid">
      <section class="panel left-think glass-panel glass-panel--left">
        <div class="panel-hd glass-hd"><span>甲方思考角度</span><span class="pill red">内部推演</span></div>
        <div class="panel-bd">
<<<<<<< HEAD
          <div class="intent-glass">
            <div class="intent-label">当前甲方综合意图</div>
=======
          <div v-if="assessmentOutput" class="assessment-box">
            <h3>乙方初评摘要</h3>
            <div
              v-for="key in ['technical', 'delivery', 'finance', 'legal', 'sales', 'executive']"
              :key="key"
              class="assessment-row"
            >
              <strong>{{ key }}</strong>
              <span>{{ shortJson(assessmentOutput[key]) }}</span>
            </div>
          </div>
          <div class="thought-summary">
            <h3>当前甲方综合意图</h3>
>>>>>>> 9fd951064840c8cc323aeabb5c6ad65f562cc241
            <p>{{ currentScenario.intent }}</p>
          </div>
          <ul class="angle-stack">
            <li
              v-for="(angle, index) in currentScenario.angles"
              :key="angleNames[index]"
              class="angle-row"
              :class="{ active: currentScenario.weights[index] === activeAngle }"
            >
              <span class="angle-mark">{{ angleMarks[index] }}</span>
              <div class="angle-content">
                <div class="angle-title">{{ angleNames[index] }}</div>
                <p>{{ angle }}</p>
                <div class="weight-track">
                  <span :style="{ width: `${currentScenario.weights[index]}%` }"></span>
                </div>
              </div>
              <span class="weight-val">{{ currentScenario.weights[index] }}</span>
            </li>
          </ul>
        </div>
      </section>

      <section class="panel main-talk glass-panel glass-panel--center">
        <div class="panel-hd glass-hd"
          ><span>正式谈判对话区</span><span class="pill purple">{{ mainStatus }}</span></div
        >
        <div class="stage-body">
          <div class="scene-strip">
            <div
              v-for="(scene, index) in scenes"
              :key="scene"
              class="scene"
              :class="sceneStatus(index)"
            >
              {{ index + 1 }} {{ scene }}
            </div>
          </div>
          <div ref="talkBoard" class="talk-board">
            <div class="lane-title">
              <div class="buyer-head"><span class="head-dot">甲</span>甲方正式发言</div>
              <div class="vendor-head"
                ><span class="head-dot">乙</span>乙方正式发言（用户手动）</div
              >
            </div>
            <div v-if="!dialogueRounds.length" class="empty-talk">
              请选择项目和甲方对抗 Agent，点击“甲方继续发难”开始真实压力测试。
            </div>
            <div
              v-for="item in dialogueRounds"
              :key="item.round"
              class="dialog-row"
              :class="{ 'current-row': item.round === currentRound }"
            >
              <div class="round-tag">第 {{ item.round }} 轮</div>
              <div class="slot">
                <div class="official-card buyer">
                  <div class="card-top">
                    <div class="identity"
                      ><span class="id-badge buyer">甲</span>甲方代表 · 汇总发言</div
                    >
                    <span class="time">{{ item.scenario.tags.join(' / ') }}</span>
                  </div>
                  <p>{{ item.scenario.buyer }}</p>
                  <div class="tags"
                    ><span v-for="tag in item.scenario.tags" :key="tag" class="tag-mini red">{{
                      tag
                    }}</span></div
                  >
                </div>
              </div>
              <div class="slot">
                <div v-if="item.vendorReply" class="official-card vendor">
                  <div class="card-top">
                    <div class="identity"
                      ><span class="id-badge vendor">乙</span>乙方正式回应 · 用户手动发言</div
                    >
                    <span class="time">已发出</span>
                  </div>
                  <p>{{ item.vendorReply }}</p>
                  <div class="tags"
                    ><span
                      v-for="tag in ['用户确认', '正式回应', '进入记录']"
                      :key="tag"
                      class="tag-mini blue"
                      >{{ tag }}</span
                    ></div
                  >
                </div>
                <div v-else class="official-card empty">等待乙方选择话术并手动发言</div>
              </div>
            </div>
          </div>
        </div>
      </section>

<<<<<<< HEAD
      <section class="panel right-options glass-panel glass-panel--right">
        <div class="panel-hd glass-hd"
          ><span>乙方 Agent 话术库</span><span class="pill green">候选话术</span></div
        >
        <div class="panel-bd">
          <p class="side-tip">Agent 只提供话术，不自动替乙方发言。选择后编辑，再点击「作为乙方发言」。</p>
          <ul class="script-stack">
            <li
              v-for="(option, index) in currentScenario.options"
              :key="option.title"
              class="script-row"
              :class="{ selected: selectedOption === index }"
              @click="selectOption(option, index)"
=======
      <section class="panel right-options">
        <div class="panel-hd"
          ><span>乙方 Agent 话术库</span
          ><span class="pill green">{{ isRunning ? '实时运行' : '候选话术' }}</span></div
        >
        <div class="panel-bd">
          <div class="option-intro">
            <h3>Agent 只提供建议，不自动替乙方发言</h3>
            <p>甲方压力来自真实运行链路；你需要选择、编辑并点击“作为乙方发言”。</p>
          </div>
          <button
            v-for="(option, index) in currentScenario.options"
            :key="option.title"
            type="button"
            class="option-card"
            :class="{ selected: selectedOption === index }"
            @click="selectOption(option, index)"
          >
            <span class="option-head"
              ><strong>{{ option.title }}</strong
              ><span class="pill" :class="riskClass(option.risk)">{{ option.risk }}</span></span
            >
            <span class="option-copy">{{ option.text }}</span>
            <span class="option-meta"
              ><span v-for="meta in option.meta" :key="meta" class="meta-pill">{{
                meta
              }}</span></span
            >
          </button>
          <div class="agent-advice">
            <h4>多角度提醒</h4>
            <ul
              ><li v-for="tip in currentScenario.tips" :key="tip">{{ tip }}</li></ul
>>>>>>> 9fd951064840c8cc323aeabb5c6ad65f562cc241
            >
              <div class="script-row-head">
                <strong>{{ option.title }}</strong>
                <span class="pill" :class="riskClass(option.risk)">{{ option.risk }}</span>
              </div>
              <p class="script-row-text">{{ option.text }}</p>
              <div class="script-row-meta">
                <span v-for="meta in option.meta" :key="meta" class="meta-pill">{{ meta }}</span>
              </div>
            </li>
          </ul>
          <div class="tips-glass">
            <div class="tips-label">多角度提醒</div>
            <ul>
              <li v-for="tip in currentScenario.tips" :key="tip">{{ tip }}</li>
            </ul>
          </div>
          <div class="runtime-trace">
            <h4>Agent Trace</h4>
            <div v-if="tokenBlockList.length" class="token-blocks">
              <div v-for="block in tokenBlockList" :key="block.key" class="token-block">
                <strong>{{ block.title }}</strong>
                <p>{{ block.content }}</p>
              </div>
            </div>
            <div v-if="traceItems.length" class="trace-list">
              <div
                v-for="event in traceItems"
                :key="`${event.sequence}-${event.type}`"
                class="trace-item"
              >
                <span>{{ traceTitle(event) }}</span>
                <em>{{ event.content || event.message || event.pressure_level || '' }}</em>
              </div>
            </div>
            <div v-else class="trace-empty">暂无运行事件</div>
          </div>
        </div>
      </section>

      <section class="panel operator glass-panel glass-panel--bottom">
        <div class="panel-hd glass-hd"
          ><span>乙方操作者发言台</span><span class="pill">你代表乙方发言</span></div
        >
        <div class="operator-body">
          <div class="draft-area">
            <label for="replyDraft">当前选择的话术草稿，可手动编辑</label>
            <textarea id="replyDraft" v-model="replyDraft"></textarea>
          </div>
          <div class="intervene-area">
            <label for="intervention">你的干预要求，会用于改写候选话术</label>
            <textarea
              id="intervention"
              v-model="intervention"
              placeholder="例如：甲方是战略客户，语气柔和；但报价不能低于 120 万，90 天只能做 MVP。"
            ></textarea>
            <div class="quick">
              <button
                v-for="item in quickInterventions"
                :key="item.label"
                type="button"
                class="btn btn-chip"
                @click="applyQuickIntervention(item.value)"
                >{{ item.label }}</button
              >
            </div>
          </div>
          <div class="action-area">
<<<<<<< HEAD
            <button type="button" class="btn btn-neon btn-block" @click="rewriteOptions">按干预改写话术</button>
            <button type="button" class="btn btn-pulse btn-block" @click="sendVendor">作为乙方发言</button>
            <button type="button" class="btn btn-ghost btn-block" @click="buyerNext">甲方继续发难</button>
            <button type="button" class="btn btn-link btn-block" @click="clearDraft">清空草稿</button>
=======
            <button type="button" class="primary" :disabled="isRunning" @click="rewriteOptions"
              >按干预改写话术</button
            >
            <button
              type="button"
              class="green"
              :disabled="isRunning || !selectedProjectId"
              @click="sendVendor"
              >作为乙方发言</button
            >
            <button type="button" :disabled="isRunning || !selectedProjectId" @click="buyerNext"
              >甲方继续发难</button
            >
            <button type="button" class="danger" @click="clearDraft">清空草稿</button>
>>>>>>> 9fd951064840c8cc323aeabb5c6ad65f562cc241
          </div>
        </div>
      </section>
    </main>

    <ElDialog v-model="reportVisible" title="谈判预案报告" width="780px" align-center>
      <div class="report-copy">
        <p><strong>接单建议：</strong>{{ reportDecisionText }}</p>
        <p><strong>报价策略：</strong>{{ shortJson(reportOutput?.pricing_strategy) || '暂无' }}</p>
        <p><strong>让步路径：</strong>{{ shortJson(reportOutput?.concession_path) || '暂无' }}</p>
        <p><strong>风险红线：</strong>{{ shortJson(reportOutput?.risk_redlines) || '暂无' }}</p>
        <p
          ><strong>沟通摘要：</strong
          >{{
            reportOutput?.communication_summary ||
            '保持合作态度，但坚持价格、范围、付款、验收四条底线。'
          }}</p
        >
      </div>
    </ElDialog>
  </div>
</template>

<style scoped lang="less">
.workbench-page {
  --bg-deep: #0a0b14;
  --bg-mid: #111322;
  --bg-surface: #161827;
  --neon: #bf5eff;
  --neon-dim: rgba(191, 94, 255, 0.15);
  --neon-border: rgba(191, 94, 255, 0.45);
  --neon-glow: rgba(191, 94, 255, 0.35);
  --glass: rgba(18, 12, 32, 0.65);
  --glass-border: rgba(191, 94, 255, 0.28);
  --glass-edge: rgba(255, 255, 255, 0.12);
  --text: #f0f0f5;
  --muted: rgba(255, 255, 255, 0.48);
  --accent: #a855f7;
  --accent-light: #d8b4fe;
  --accent-vivid: #7c3aed;
  --accent-dim: rgba(168, 85, 247, 0.18);
  --gold: #f5c518;
  --gold-bright: #fde047;
  --gold-dim: rgba(245, 197, 24, 0.14);
  --gold-line: rgba(245, 197, 24, 0.5);
  --cyan: #22d3ee;
  --cyan-dim: rgba(34, 211, 238, 0.2);
  --orange: #fb923c;
  --green: #4ade80;
  --pink: #f472b6;
  --purple: #c084fc;
  --purple-soft: rgba(192, 132, 252, 0.14);
  --vendor: #c084fc;
  --vendor-soft: rgba(168, 85, 247, 0.12);
  --vendor-line: rgba(192, 132, 252, 0.35);
  --warn: var(--gold-bright);
  --warn-soft: var(--gold-dim);
  position: relative;
  min-width: 1160px;
  height: calc(100vh - 86px);
  min-height: 860px;
  overflow: auto;
  color: var(--text);
  background:
    radial-gradient(ellipse 70% 50% at 50% 0%, rgba(124, 58, 237, 0.12), transparent 55%),
    linear-gradient(180deg, var(--bg-deep) 0%, var(--bg-mid) 50%, var(--bg-surface) 100%);
}
.bg-circuit {
  display: none;
}
.bg-vortex {
  position: fixed;
  width: 600px;
  height: 600px;
  left: 50%;
  top: 40%;
  transform: translate(-50%, -50%);
  pointer-events: none;
  z-index: 0;
  opacity: 0.08;
  background: radial-gradient(circle, rgba(191, 94, 255, 0.3) 0%, transparent 70%);
  filter: blur(60px);
}
.star-dust {
  position: fixed;
  inset: 0;
  pointer-events: none;
  z-index: 0;
  opacity: 0.35;
  background-image: radial-gradient(rgba(255, 255, 255, 0.15) 1px, transparent 1px);
  background-size: 24px 24px;
}
.lens-flare {
  position: fixed;
  pointer-events: none;
  z-index: 0;
  filter: blur(1px);
}
.lens-flare--h {
  display: none;
}
.lens-flare--v {
  display: none;
}
.ambient {
  position: fixed;
  border-radius: 50%;
  filter: blur(100px);
  pointer-events: none;
  z-index: 0;
}
.ambient-a {
  width: 400px;
  height: 400px;
  top: -80px;
  left: 20%;
  background: rgba(124, 58, 237, 0.1);
}
.ambient-b {
  width: 320px;
  height: 320px;
  bottom: -40px;
  right: 15%;
  background: rgba(191, 94, 255, 0.06);
  animation-delay: -4s;
}
* {
  box-sizing: border-box;
}
.workbench-header {
  position: relative;
  z-index: 2;
  height: 68px;
  background: rgba(14, 12, 28, 0.75);
  backdrop-filter: blur(16px) saturate(1.3);
  -webkit-backdrop-filter: blur(16px) saturate(1.3);
  border-bottom: 1px solid var(--neon-border);
  box-shadow: 0 0 20px rgba(191, 94, 255, 0.08);
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 20px;
  padding: 0 22px;
}
.brand {
  display: flex;
  align-items: center;
  gap: 14px;
  min-width: 430px;
}
.logo {
  width: 42px;
  height: 42px;
  flex: 0 0 42px;
  border-radius: 14px;
  background: var(--accent-vivid);
  color: #fff;
  font-weight: 800;
  font-size: 14px;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 0 16px var(--neon-glow);
}
.brand-title {
  font-size: 17px;
  font-weight: 700;
  color: #fafafa;
}
.brand-sub {
  margin-top: 3px;
  color: var(--muted);
  font-size: 12px;
  white-space: nowrap;
}
.top-meta {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 8px;
  flex-wrap: wrap;
}
.pill {
  display: inline-flex;
  align-items: center;
  padding: 5px 12px;
  border-radius: 999px;
  font-size: 11px;
  font-weight: 600;
  white-space: nowrap;
  border: 1px solid var(--glass-border);
  background: rgba(255, 255, 255, 0.06);
  color: rgba(255, 255, 255, 0.75);
  box-shadow: 0 1px 0 rgba(255, 255, 255, 0.08) inset;
}
.pill.red {
  border-color: rgba(255, 255, 255, 0.2);
  background: rgba(255, 255, 255, 0.06);
  color: rgba(255, 255, 255, 0.85);
}
.pill.warn {
  border-color: var(--gold-line);
  background: var(--gold-dim);
  color: var(--gold-bright);
}
.pill.green {
  border-color: rgba(157, 80, 187, 0.35);
  background: var(--purple-soft);
  color: var(--purple);
}
.pill.purple {
  border-color: var(--neon-border);
  background: var(--neon-dim);
  color: var(--accent-light);
}
.btn {
  position: relative;
  padding: 8px 18px;
  font: inherit;
  font-size: 13px;
  font-weight: 600;
  border-radius: 999px;
  cursor: pointer;
  overflow: hidden;
  transition: transform 0.25s ease, box-shadow 0.25s ease, background 0.25s ease;
  &:active {
    transform: scale(0.98);
  }
}
.btn-ghost {
  border: 1px solid rgba(255, 255, 255, 0.18);
  background: rgba(255, 255, 255, 0.05);
  color: rgba(255, 255, 255, 0.8);
  &:hover {
    border-color: rgba(255, 255, 255, 0.3);
    background: rgba(255, 255, 255, 0.1);
  }
}
<<<<<<< HEAD
.btn-neon {
  border: 1px solid var(--neon-border);
=======
button:disabled {
  cursor: not-allowed;
  opacity: 0.58;
  transform: none;
  box-shadow: none;
}
.primary {
  background: var(--blue);
  border-color: var(--blue);
>>>>>>> 9fd951064840c8cc323aeabb5c6ad65f562cc241
  color: #fff;
  background: rgba(124, 58, 237, 0.5);
  box-shadow: 0 0 18px var(--neon-glow);
  &:hover {
    background: rgba(124, 58, 237, 0.65);
    box-shadow: 0 0 24px rgba(191, 94, 255, 0.5);
    transform: translateY(-1px);
  }
}
.btn-pulse {
  border: none;
  color: #1a1025;
  background: var(--gold);
  font-weight: 700;
  box-shadow: 0 0 20px rgba(245, 197, 24, 0.35);
  &:hover {
    background: var(--gold-bright);
    box-shadow: 0 0 28px rgba(245, 197, 24, 0.5);
    transform: translateY(-1px);
  }
}
.btn-link {
  border: none;
  background: transparent;
  color: var(--muted);
  &:hover {
    color: var(--accent-light);
  }
}
.btn-chip {
  border: 1px solid rgba(255, 255, 255, 0.14);
  background: rgba(255, 255, 255, 0.04);
  color: var(--muted);
  padding: 6px 14px;
  font-size: 12px;
  font-weight: 500;
  &:hover {
    border-color: rgba(255, 255, 255, 0.25);
    color: var(--text);
    background: rgba(255, 255, 255, 0.08);
  }
}
.btn-block {
  width: 100%;
}
.runtime-config {
  height: 104px;
  display: grid;
  grid-template-columns: minmax(220px, 1.1fr) repeat(3, minmax(190px, 1fr)) auto;
  gap: 10px;
  align-items: end;
  padding: 12px;
  border-bottom: 1px solid var(--line);
  background: #fff;
}
.config-field {
  min-width: 0;
}
.config-field label {
  display: block;
  margin-bottom: 6px;
  color: var(--muted);
  font-size: 12px;
  font-weight: 800;
}
.config-field :deep(.el-select) {
  width: 100%;
}
.config-actions {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  justify-content: flex-end;
}
.workbench-grid {
<<<<<<< HEAD
  position: relative;
  z-index: 1;
  height: calc(100% - 68px);
  min-height: 692px;
=======
  height: calc(100% - 174px);
  min-height: 690px;
>>>>>>> 9fd951064840c8cc323aeabb5c6ad65f562cc241
  display: grid;
  grid-template-columns: 260px minmax(620px, 1fr) 340px;
  grid-template-rows: minmax(430px, 1fr) 222px;
  gap: 16px;
  padding: 16px;
}
.glass-panel {
  position: relative;
  min-height: 0;
  overflow: hidden;
  border-radius: 16px;
  border: 1px solid var(--neon-border);
  background: var(--glass);
  backdrop-filter: blur(14px) saturate(1.25);
  -webkit-backdrop-filter: blur(14px) saturate(1.25);
  box-shadow:
    0 0 24px rgba(191, 94, 255, 0.1),
    inset 0 1px 0 rgba(255, 255, 255, 0.06);
}
.glass-panel--left {
  border-color: rgba(255, 255, 255, 0.12);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.06);
  .glass-hd {
    color: rgba(255, 255, 255, 0.9);
  }
}
.glass-panel--center {
  border-color: var(--neon-border);
  box-shadow:
    0 0 32px rgba(191, 94, 255, 0.18),
    inset 0 1px 0 rgba(255, 255, 255, 0.08);
  .glass-hd {
    color: var(--accent-light);
  }
}
.glass-panel--right {
  border-color: rgba(255, 255, 255, 0.12);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.06);
  .glass-hd {
    color: rgba(255, 255, 255, 0.88);
  }
}
.glass-panel--bottom {
  border-color: var(--neon-border);
  .glass-hd {
    color: #fff;
  }
}
.glass-hd {
  position: relative;
  z-index: 1;
  height: 50px;
  padding: 0 18px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  border-bottom: 1px solid rgba(191, 94, 255, 0.15);
  background: rgba(255, 255, 255, 0.03);
  font-weight: 700;
  font-size: 14px;
}
.panel-bd {
  position: relative;
  z-index: 1;
  height: calc(100% - 50px);
  overflow: auto;
  padding: 14px;
  &::-webkit-scrollbar {
    width: 4px;
  }
  &::-webkit-scrollbar-thumb {
    background: rgba(157, 80, 187, 0.35);
    border-radius: 4px;
  }
}
.left-think .panel-bd::-webkit-scrollbar-thumb,
.right-options .panel-bd::-webkit-scrollbar-thumb {
  background: rgba(255, 255, 255, 0.2);
}
.left-think {
  grid-column: 1;
  grid-row: 1 / span 2;
}
.main-talk {
  grid-column: 2;
  grid-row: 1;
}
.right-options {
  grid-column: 3;
  grid-row: 1;
}
.operator {
  grid-column: 2 / span 2;
  grid-row: 2;
}
<<<<<<< HEAD
.intent-glass {
  margin-bottom: 14px;
  padding: 14px 16px;
  border-radius: 12px;
  background: rgba(255, 255, 255, 0.04);
  border: 1px solid rgba(191, 94, 255, 0.2);
  backdrop-filter: blur(10px);
  -webkit-backdrop-filter: blur(10px);
=======
.assessment-box {
  margin-bottom: 12px;
  padding: 12px;
  border: 1px solid var(--blue-line);
  border-radius: 8px;
  background: #f7faff;
}
.assessment-box h3 {
  margin: 0 0 10px;
  color: var(--blue);
  font-size: 14px;
}
.assessment-row {
  display: grid;
  grid-template-columns: 72px 1fr;
  gap: 8px;
  padding: 7px 0;
  border-top: 1px solid #e5ecff;
  font-size: 12px;
}
.assessment-row strong {
  color: #2459d6;
}
.assessment-row span {
  color: var(--muted);
  line-height: 1.45;
  word-break: break-word;
}
.thought-summary {
  margin-bottom: 12px;
  padding: 12px;
  border: 1px solid var(--red-line);
  border-radius: 8px;
  background: linear-gradient(180deg, #fff7f7, #fff);
>>>>>>> 9fd951064840c8cc323aeabb5c6ad65f562cc241
}
.intent-label {
  margin-bottom: 6px;
  font-size: 12px;
  font-weight: 700;
  color: var(--cyan);
}
.intent-glass p {
  margin: 0;
  color: rgba(255, 255, 255, 0.88);
  font-size: 12px;
  line-height: 1.6;
}
.angle-stack {
  margin: 0;
  padding: 0;
  list-style: none;
}
.angle-row {
  display: grid;
  grid-template-columns: 32px 1fr auto;
  gap: 10px;
  align-items: start;
  padding: 11px 0;
  border-bottom: 1px solid rgba(255, 255, 255, 0.06);
  transition: background 0.3s ease, padding 0.3s ease;
  &:last-child {
    border-bottom: none;
  }
  &.active {
    padding-left: 10px;
    margin-left: -10px;
    margin-right: -10px;
    padding-right: 10px;
    border-radius: 12px;
    background: rgba(255, 255, 255, 0.05);
    border: 1px solid rgba(255, 255, 255, 0.1);
    .angle-mark {
      color: #0a0b14;
      font-weight: 800;
    }
  }
  &:nth-child(1) {
    .weight-track span {
      background: var(--cyan);
      box-shadow: 0 0 8px rgba(34, 211, 238, 0.4);
    }
    .weight-val {
      color: var(--cyan);
    }
    &.active .angle-mark {
      background: var(--cyan);
    }
  }
  &:nth-child(2) {
    .weight-track span {
      background: var(--accent);
      box-shadow: 0 0 8px var(--neon-glow);
    }
    .weight-val {
      color: var(--accent-light);
    }
    &.active .angle-mark {
      background: var(--accent);
      color: #fff;
    }
  }
  &:nth-child(3) {
    .weight-track span {
      background: var(--gold);
      box-shadow: 0 0 8px rgba(245, 197, 24, 0.35);
    }
    .weight-val {
      color: var(--gold-bright);
    }
    &.active .angle-mark {
      background: var(--gold);
      color: #1a1025;
    }
  }
  &:nth-child(4) {
    .weight-track span {
      background: var(--orange);
      box-shadow: 0 0 8px rgba(251, 146, 60, 0.35);
    }
    .weight-val {
      color: var(--orange);
    }
    &.active .angle-mark {
      background: var(--orange);
      color: #1a1025;
    }
  }
  &:nth-child(5) {
    .weight-track span {
      background: var(--green);
      box-shadow: 0 0 8px rgba(74, 222, 128, 0.35);
    }
    .weight-val {
      color: var(--green);
    }
    &.active .angle-mark {
      background: var(--green);
      color: #0a0b14;
    }
  }
}
.angle-mark {
  width: 32px;
  height: 32px;
  border-radius: 8px;
  background: rgba(255, 255, 255, 0.08);
  color: var(--muted);
  border: 1px solid rgba(255, 255, 255, 0.1);
  font-size: 12px;
  font-weight: 800;
  display: flex;
  align-items: center;
  justify-content: center;
}
.angle-title {
  font-size: 13px;
  font-weight: 700;
  margin-bottom: 4px;
}
.angle-content p {
  margin: 0;
  color: var(--muted);
  font-size: 12px;
  line-height: 1.45;
}
.weight-track {
  height: 6px;
  margin-top: 8px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.06);
  overflow: hidden;
  span {
    display: block;
    height: 100%;
    border-radius: 999px;
    transition: width 0.5s ease;
  }
}
.weight-val {
  font-size: 13px;
  font-weight: 800;
  line-height: 32px;
  min-width: 28px;
  text-align: right;
}
.stage-body {
  position: relative;
  z-index: 1;
  height: calc(100% - 50px);
  display: grid;
  grid-template-rows: 58px 1fr;
  min-height: 0;
}
.scene-strip {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 14px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.08);
  background: rgba(255, 255, 255, 0.03);
}
.scene {
  flex: 1;
  padding: 8px 10px;
  border-radius: 999px;
  background: transparent;
  border: 1px solid rgba(255, 255, 255, 0.12);
  color: var(--muted);
  font-size: 11px;
  text-align: center;
  transition: border-color 0.25s ease, box-shadow 0.25s ease, color 0.25s ease;
}
.scene.on {
  background: rgba(124, 58, 237, 0.15);
  border: 2px solid var(--neon);
  color: #fff;
  font-weight: 700;
  box-shadow: 0 0 20px var(--neon-glow);
}
.scene.done {
  background: rgba(245, 197, 24, 0.1);
  border-color: var(--gold-line);
  color: var(--gold-bright);
}
.talk-board {
  height: 100%;
  overflow: auto;
  padding: 16px 18px 20px;
  background: rgba(255, 255, 255, 0.02);
  &::-webkit-scrollbar {
    width: 5px;
  }
  &::-webkit-scrollbar-thumb {
    background: rgba(157, 80, 187, 0.45);
    border-radius: 4px;
  }
}
.empty-talk {
  min-height: 180px;
  display: flex;
  align-items: center;
  justify-content: center;
  border: 1px dashed var(--line);
  border-radius: 8px;
  background: rgba(255, 255, 255, 0.72);
  color: var(--muted);
  font-size: 13px;
  font-weight: 700;
}
.lane-title {
  position: sticky;
  top: 0;
  z-index: 3;
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14px;
  margin-bottom: 14px;
  > div {
    height: 42px;
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 8px;
    border-radius: 12px;
    font-size: 13px;
    font-weight: 700;
  }
}
.buyer-head {
  color: rgba(255, 255, 255, 0.85);
  border: 1px solid rgba(255, 255, 255, 0.12);
  background: rgba(255, 255, 255, 0.04);
}
.vendor-head {
  color: var(--accent-light);
  border: 1px solid var(--neon-border);
  background: var(--neon-dim);
}
.head-dot {
  width: 26px;
  height: 26px;
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.08);
  border: 1px solid rgba(255, 255, 255, 0.15);
  box-shadow: 0 1px 0 rgba(255, 255, 255, 0.15) inset;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
}
.dialog-row {
  position: relative;
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14px;
  align-items: start;
  margin-bottom: 16px;
  animation: row-in 0.35s ease;
  &::before {
    content: '';
    position: absolute;
    left: 50%;
    top: 0;
    bottom: -16px;
    width: 1px;
    transform: translateX(-50%);
    background: rgba(191, 94, 255, 0.3);
  }
  &.current-row::after {
    content: '';
    position: absolute;
    inset: -4px -2px;
    border-radius: 16px;
    border: 1px solid var(--neon-border);
    box-shadow: 0 0 24px var(--neon-glow);
    pointer-events: none;
  }
}
.round-tag {
  position: absolute;
  left: 50%;
  top: -8px;
  z-index: 2;
  transform: translateX(-50%);
  padding: 4px 14px;
  border-radius: 999px;
  background: #1a1025;
  border: 1px solid var(--gold);
  color: var(--gold-bright);
  font-size: 11px;
  font-weight: 700;
  box-shadow: 0 0 12px rgba(245, 197, 24, 0.3);
}
.slot {
  position: relative;
  z-index: 1;
  min-height: 120px;
}
.official-card {
  min-height: 120px;
  padding: 14px 15px;
  border-radius: 16px;
  border: 1px solid rgba(255, 255, 255, 0.1);
  background: rgba(255, 255, 255, 0.05);
  backdrop-filter: blur(12px);
  -webkit-backdrop-filter: blur(12px);
  transition: transform 0.2s ease;
  &:hover {
    transform: translateY(-2px);
  }
}
.official-card.buyer {
  background: #f5f5f7;
  border: 2px solid var(--neon);
  box-shadow: 0 0 20px var(--neon-glow);
  .identity,
  .time {
    color: #1a1025;
  }
  p {
    color: #1a1025;
  }
  .tag-mini.red {
    border-color: rgba(26, 16, 37, 0.12);
    color: #4a4458;
    background: rgba(26, 16, 37, 0.06);
  }
}
.official-card.vendor {
  border: 1px solid var(--neon-border);
  background: rgba(14, 12, 28, 0.6);
}
.official-card.empty {
  border: 2px dashed rgba(191, 94, 255, 0.35);
  background: rgba(14, 12, 28, 0.4);
  color: var(--muted);
  font-size: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
}
.card-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 8px;
}
.identity {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 13px;
  font-weight: 800;
}
.id-badge {
  width: 28px;
  height: 28px;
  border-radius: 50%;
  color: #fff;
  font-weight: 800;
  font-size: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  &.buyer {
    background: #1a1025;
    color: #fff;
  }
  &.vendor {
    background: var(--accent-vivid);
  }
}
.time {
  color: var(--muted);
  font-size: 11px;
  font-weight: 700;
}
.official-card p {
  margin: 0;
  white-space: pre-wrap;
  font-size: 13px;
  line-height: 1.62;
  color: rgba(255, 255, 255, 0.92);
}
.tags {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-top: 10px;
}
.tag-mini,
.meta-pill {
  padding: 3px 10px;
  border-radius: 999px;
  font-size: 11px;
  font-weight: 600;
  border: 1px solid var(--glass-border);
  background: rgba(255, 255, 255, 0.05);
  color: var(--muted);
}
.tag-mini.red {
  border-color: rgba(255, 255, 255, 0.2);
  color: rgba(255, 255, 255, 0.85);
  background: rgba(255, 255, 255, 0.06);
}
.tag-mini.blue {
  border-color: rgba(157, 80, 187, 0.35);
  color: var(--accent-light);
  background: var(--accent-dim);
}
.tips-label {
  font-size: 12px;
  font-weight: 700;
  color: var(--gold-bright);
  margin-bottom: 8px;
}
.side-tip {
  margin: 0 0 12px;
  padding-bottom: 12px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.08);
  color: var(--muted);
  font-size: 12px;
  line-height: 1.55;
}
.script-stack {
  margin: 0;
  padding: 0;
  list-style: none;
}
.script-row {
  padding: 12px 0;
  border-bottom: 1px solid rgba(255, 255, 255, 0.06);
  cursor: pointer;
  transition: background 0.2s, transform 0.2s;
  &:last-child {
    border-bottom: none;
  }
  &:hover {
    background: rgba(255, 255, 255, 0.04);
  }
  &.selected {
    padding-left: 12px;
    margin-left: -12px;
    margin-right: -12px;
    padding-right: 12px;
    border-radius: 14px;
    background: var(--neon-dim);
    border-left: 2px solid var(--neon);
    box-shadow: 0 0 16px var(--neon-glow);
  }
}
.script-row-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 6px;
  strong {
    font-size: 13px;
    font-weight: 700;
  }
}
.script-row-text {
  margin: 0;
  white-space: pre-wrap;
  color: var(--muted);
  font-size: 12px;
  line-height: 1.55;
}
.script-row-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-top: 8px;
}
.tips-glass {
  margin-top: 12px;
  padding-top: 12px;
  border-top: 1px solid rgba(255, 255, 255, 0.08);
}
.tips-glass ul {
  margin: 0;
  padding-left: 18px;
  color: var(--muted);
  font-size: 12px;
  line-height: 1.65;
}
.runtime-trace {
  margin-top: 12px;
  padding: 12px;
  border: 1px solid #dfe7f5;
  border-radius: 8px;
  background: #fbfcff;
}
.runtime-trace h4 {
  margin: 0 0 10px;
  font-size: 13px;
}
.token-block {
  margin-bottom: 8px;
  padding: 9px;
  border: 1px solid var(--blue-line);
  border-radius: 8px;
  background: #fff;
}
.token-block strong {
  display: block;
  margin-bottom: 5px;
  color: var(--blue);
  font-size: 12px;
}
.token-block p {
  max-height: 90px;
  margin: 0;
  overflow: auto;
  white-space: pre-wrap;
  color: var(--text);
  font-size: 12px;
  line-height: 1.5;
}
.trace-list {
  display: grid;
  gap: 6px;
  max-height: 220px;
  overflow: auto;
}
.trace-item {
  display: grid;
  gap: 3px;
  padding: 8px;
  border: 1px solid #edf0f5;
  border-radius: 8px;
  background: #fff;
}
.trace-item span {
  font-size: 12px;
  font-weight: 800;
}
.trace-item em,
.trace-empty {
  color: var(--muted);
  font-size: 11px;
  font-style: normal;
  line-height: 1.45;
}
.operator-body {
  position: relative;
  z-index: 1;
  height: calc(100% - 50px);
  display: grid;
  grid-template-columns: minmax(390px, 1.15fr) minmax(320px, 0.85fr) 160px;
}
.draft-area,
.intervene-area,
.action-area {
  padding: 14px;
}
.draft-area,
.intervene-area {
  border-right: 1px solid var(--glass-border);
}
.action-area {
  display: flex;
  flex-direction: column;
  justify-content: center;
  gap: 8px;
  button {
    width: 100%;
  }
}
.operator label {
  display: block;
  margin-bottom: 7px;
  font-size: 12px;
  font-weight: 700;
  color: var(--muted);
}
.operator textarea {
  width: 100%;
  resize: none;
  border: 1px solid rgba(255, 255, 255, 0.12);
  border-radius: 14px;
  padding: 12px 14px;
  outline: none;
  font: inherit;
  font-size: 13px;
  line-height: 1.45;
  color: var(--text);
  background: rgba(255, 255, 255, 0.04);
  transition: border-color 0.25s;
  &::placeholder {
    color: var(--muted);
  }
  &:focus {
    border-color: var(--neon-border);
    box-shadow: 0 0 12px var(--neon-glow);
  }
}
#replyDraft {
  height: 118px;
}
#intervention {
  height: 70px;
}
.quick {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-top: 9px;
}
.report-copy {
  color: var(--el-text-color-regular);
  font-size: 14px;
  line-height: 1.75;
  p {
    margin: 0 0 12px;
    &:last-child {
      margin-bottom: 0;
    }
  }
}
@keyframes row-in {
  from {
    opacity: 0;
    transform: translateY(6px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}
@keyframes breathe-veil {
  from {
    opacity: 0.5;
  }
  to {
    opacity: 0.85;
  }
}
@keyframes breathe-orb {
  from {
    transform: translate(0, 0) scale(1);
    opacity: 0.7;
  }
  to {
    transform: translate(15px, 10px) scale(1.08);
    opacity: 1;
  }
}
@keyframes breathe-glow {
  0%,
  100% {
    box-shadow:
      0 1px 0 rgba(255, 255, 255, 0.3) inset,
      0 4px 20px rgba(157, 80, 187, 0.4),
      0 0 24px rgba(157, 80, 187, 0.2);
  }
  50% {
    box-shadow:
      0 1px 0 rgba(255, 255, 255, 0.35) inset,
      0 6px 28px rgba(157, 80, 187, 0.55),
      0 0 36px rgba(157, 80, 187, 0.3);
  }
}
@keyframes breathe-scene {
  0%,
  100% {
    box-shadow:
      0 1px 0 rgba(255, 255, 255, 0.12) inset,
      0 0 14px rgba(157, 80, 187, 0.25);
  }
  50% {
    box-shadow:
      0 1px 0 rgba(255, 255, 255, 0.15) inset,
      0 0 22px rgba(192, 132, 252, 0.35);
  }
}
@keyframes breathe-ring {
  0%,
  100% {
    opacity: 0.5;
    border-color: rgba(192, 132, 252, 0.25);
    box-shadow: 0 0 18px rgba(157, 80, 187, 0.1);
  }
  50% {
    opacity: 0.9;
    border-color: rgba(192, 132, 252, 0.5);
    box-shadow: 0 0 30px rgba(157, 80, 187, 0.2);
  }
}
@keyframes breathe-empty {
  0%,
  100% {
    background: rgba(157, 80, 187, 0.05);
  }
  50% {
    background: rgba(157, 80, 187, 0.1);
  }
}
@keyframes vortex-spin {
  from {
    transform: translate(-50%, -50%) rotate(0deg);
  }
  to {
    transform: translate(-50%, -50%) rotate(360deg);
  }
}
@keyframes star-twinkle {
  from {
    opacity: 0.35;
  }
  to {
    opacity: 0.65;
  }
}
@keyframes flare-pulse {
  from {
    opacity: 0.25;
    transform: scaleX(0.95);
  }
  to {
    opacity: 0.55;
    transform: scaleX(1.02);
  }
}
@media (max-width: 1500px) {
  .runtime-config {
    height: auto;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    align-items: stretch;
  }
  .workbench-grid {
    height: calc(100% - 246px);
    grid-template-columns: 230px minmax(560px, 1fr) 310px;
  }
  .brand-sub {
    max-width: 620px;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .operator-body {
    grid-template-columns: minmax(340px, 1fr) minmax(290px, 0.8fr) 150px;
  }
}
@media (prefers-reduced-motion: reduce) {
  *,
  *::before,
  *::after {
    animation: none !important;
    transition: none !important;
  }
}
</style>
