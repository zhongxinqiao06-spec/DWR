<script setup lang="ts">
import { computed, nextTick, onMounted, ref, watch } from 'vue'
import { ElDialog, ElMessage, ElOption, ElSelect } from 'element-plus'
import {
  addInterventionApi,
  addRoundApi,
  dealWorkbenchApi,
  DealRuntimeEvent,
  getWorkbenchSummaryApi,
  streamWorkbenchRunApi
} from '@/api/deal/workbench'
import { getDealWorkflowOptionsApi } from '@/api/deal/agentConfig'

defineOptions({ name: 'DealWorkbench' })

type WorkbenchPhase =
  | 'ready'
  | 'vendor_analyzing'
  | 'vendor_review'
  | 'vendor_sent'
  | 'buyer_analyzing'
  | 'buyer_spoke'
  | 'finished'

type RuntimeType = 'assessment' | 'pressure' | 'report'
type Camp = 'buyer' | 'vendor' | 'system'

interface TalkMessage {
  id: string
  round: number
  camp: Camp
  title: string
  content: string
  tags: string[]
  status?: string
}

interface AgentPanel {
  key: string
  camp: Camp
  agentName: string
  agentType?: string
  advisorType?: string
  isPrimary?: number
  nodeId?: string
  status: 'running' | 'done' | 'error'
  content: string
  output?: Record<string, any>
}

interface VendorPlan {
  checklist: string[]
  recommendedReply: string
  bottomLines: string[]
  concessionPath: string[]
  riskRedlines: string[]
  approvalRequired: boolean
  raw: Record<string, any>
}

interface BuyerPlan {
  message: string
  stance: 'continue' | 'accepted' | 'rejected' | 'terminated'
  pressureTypes: string[]
  acceptanceConditions: string[]
  raw: Record<string, any>
}

const phase = ref<WorkbenchPhase>('ready')
const runningType = ref<RuntimeType | ''>('')
const loading = ref(false)
const reportVisible = ref(false)
const talkBoard = ref<HTMLElement>()
const agentStreamBoard = ref<HTMLElement>()

const projects = ref<any[]>([])
const workflowOptions = ref<Record<string, any>>({})
const summary = ref<Record<string, any>>({})
const selectedProjectId = ref<number>()
const selectedVendorAgentIds = ref<number[]>([])
const selectedBuyerAgentIds = ref<number[]>([])
const selectedReviewAgentIds = ref<number[]>([])

const formalMessages = ref<TalkMessage[]>([])
const runtimeEvents = ref<DealRuntimeEvent[]>([])
const agentPanels = ref<Record<string, AgentPanel>>({})
const vendorPlan = ref<VendorPlan>()
const buyerPlan = ref<BuyerPlan>()
const reportOutput = ref<Record<string, any>>()
const userInstruction = ref('')
const replyDraft = ref('')
const finalReason = ref('')

const currentProject = computed(() =>
  projects.value.find((item) => item.id === selectedProjectId.value)
)
const vendorAgents = computed(() => enabledAgents(workflowOptions.value.vendorAgents || []))
const buyerAgents = computed(() => enabledAgents(workflowOptions.value.buyerAgents || []))
const reviewAgents = computed(() => enabledAgents(workflowOptions.value.reviewAgents || []))
const orchestrationHealth = computed(() => workflowOptions.value.orchestrationHealth || {})
const isRunning = computed(() => Boolean(runningType.value))
const currentRound = computed(() =>
  Math.max(1, formalMessages.value.filter((item) => item.camp === 'vendor').length + 1)
)
const conversationMessages = computed(() => {
  if (!currentProject.value) return []
  return [initialBuyerMessage.value, ...formalMessages.value]
})
const traceItems = computed(() => runtimeEvents.value.slice(-80).reverse())
const agentPanelList = computed(() => Object.values(agentPanels.value))
const primaryVendorAgent = computed(() => vendorAgents.value.find((item) => item.is_primary === 1))
const primaryBuyerAgent = computed(() => buyerAgents.value.find((item) => item.is_primary === 1))
const canStartVendor = computed(
  () =>
    Boolean(selectedProjectId.value) &&
    !isRunning.value &&
    phase.value !== 'vendor_analyzing' &&
    phase.value !== 'buyer_analyzing' &&
    phase.value !== 'finished'
)
const canApproveVendor = computed(
  () => !isRunning.value && phase.value === 'vendor_review' && Boolean(replyDraft.value.trim())
)
const canBuyerAnalyze = computed(
  () => !isRunning.value && phase.value === 'vendor_sent' && Boolean(lastVendorReply.value)
)
const buyerWorkItems = computed(() => [
  {
    label: '甲方当前目标',
    value:
      buyerPlan.value?.stance === 'accepted'
        ? '已认可乙方条件，等待收口'
        : buyerPlan.value?.stance === 'rejected'
          ? '拒绝当前乙方条件'
          : buyerPlan.value?.stance === 'terminated'
            ? '甲方终止继续谈判'
            : '压实需求、控制价格、争取周期和验收主动权'
  },
  {
    label: '甲方主 Agent',
    value: primaryBuyerAgent.value?.agent_name || '未配置'
  },
  {
    label: '压力类型',
    value: (buyerPlan.value?.pressureTypes?.length
      ? buyerPlan.value.pressureTypes
      : ['需求确认', '报价质疑']
    ).join(' / ')
  },
  {
    label: '认可条件',
    value: buyerPlan.value?.acceptanceConditions?.length
      ? buyerPlan.value.acceptanceConditions.join('；')
      : '等待甲方主 Agent 给出'
  }
])
const buyerWorkAngles = computed(() => [
  {
    title: '价格',
    value: buyerPlan.value?.pressureTypes?.includes('price') ? 86 : 52,
    text: '要求解释报价依据，争取总价下探或换取更多范围。'
  },
  {
    title: '周期',
    value: buyerPlan.value?.pressureTypes?.includes('schedule') ? 82 : 46,
    text: '推动上线时间前移，测试乙方资源和交付弹性。'
  },
  {
    title: '范围',
    value: buyerPlan.value?.pressureTypes?.includes('scope') ? 78 : 44,
    text: '尝试把移动端、报表、接口等需求纳入一期。'
  },
  {
    title: '验收/付款',
    value: buyerPlan.value?.pressureTypes?.some((item) => ['acceptance', 'payment'].includes(item))
      ? 84
      : 48,
    text: '争取更强验收解释权和更长付款账期。'
  }
])
const lastBuyerMessage = computed(() => {
  const buyerMessages = conversationMessages.value.filter((item) => item.camp === 'buyer')
  return buyerMessages[buyerMessages.length - 1]
})
const lastVendorReply = computed(() => {
  const vendorMessages = formalMessages.value.filter((item) => item.camp === 'vendor')
  return vendorMessages[vendorMessages.length - 1]?.content || ''
})

const phaseMeta = computed(() => {
  const map: Record<WorkbenchPhase, { title: string; hint: string; tone: string }> = {
    ready: {
      title: '等待乙方初步分析',
      hint: '甲方需求已经放在正式对话区，点击开始后乙方顾问 Agent 协同分析。',
      tone: 'blue'
    },
    vendor_analyzing: {
      title: '乙方 Agent 协同中',
      hint: '普通顾问先输出分析，乙方主 Agent 最后整理清单。',
      tone: 'green'
    },
    vendor_review: {
      title: '等待用户审批',
      hint: '可以聊天式要求调整策略、底线或话术，也可以批准发送。',
      tone: 'orange'
    },
    vendor_sent: {
      title: '乙方已正式发出',
      hint: '甲方阵营将读取乙方回复并开始对抗分析。',
      tone: 'purple'
    },
    buyer_analyzing: {
      title: '甲方 Agent 协同中',
      hint: '甲方子 Agent 分析施压点，甲方主 Agent 生成正式反馈。',
      tone: 'red'
    },
    buyer_spoke: {
      title: '甲方已反馈',
      hint: '进入下一轮，乙方可再次分析并调整回复。',
      tone: 'blue'
    },
    finished: {
      title: '对抗已结束',
      hint: finalReason.value || '可以查看裁判复盘报告。',
      tone: 'gray'
    }
  }
  return map[phase.value]
})

const initialBuyerMessage = computed<TalkMessage>(() => {
  const project = currentProject.value || {}
  const amount = project.expected_amount ? `预算目标约 ${project.expected_amount}。` : ''
  const cycle = project.expected_cycle_days
    ? `希望 ${project.expected_cycle_days} 天内完成关键上线。`
    : ''
  const budget = project.budget_range ? `预算区间：${project.budget_range}。` : ''
  const summaryText =
    project.summary ||
    `${project.customer_name || '甲方'}希望推进${project.project_name || '当前项目'}，需要乙方尽快给出范围、报价、周期、付款和验收安排。${budget}${amount}${cycle}`
  return {
    id: `initial-${project.id || 'none'}`,
    round: 1,
    camp: 'buyer',
    title: '甲方项目需求',
    content: summaryText,
    tags: ['项目需求', project.customer_industry || '业务诉求'].filter(Boolean),
    status: 'initial'
  }
})

const reportDecisionText = computed(() => {
  const decision = reportOutput.value?.decision || reportOutput.value?.final_result || '待生成'
  const score = reportOutput.value?.decision_score
  return `${decision}${score ? ` / ${score} 分` : ''}`
})

const enabledAgents = (rows: any[]) =>
  rows.filter((item) => item.enabled === 1 && item.status === 1)

const agentRuntimeProfile = (agent: any) => agent.effective_runtime_profile || {}

const agentModelLabel = (agent: any) => {
  const profile = agentRuntimeProfile(agent)
  const deployment = profile.model_deployment || {}
  const provider = deployment.provider_name || deployment.provider_code || '未绑定供应商'
  const model =
    deployment.model_name ||
    deployment.model_code ||
    profile.model_param?.model_name ||
    '未绑定模型'
  return `${provider} / ${model}`
}

const agentOptionLabel = (agent: any) => {
  const primary = agent.is_primary === 1 ? '主' : '子'
  return `${agent.agent_name} · ${primary} Agent · ${agentModelLabel(agent)}`
}

const shortJson = (value: any) => {
  if (!value) return ''
  if (typeof value === 'string') return value
  return JSON.stringify(value, null, 2)
}

const plainList = (value: any, fallback: string[] = []) => {
  if (!value) return fallback
  if (Array.isArray(value)) {
    return value
      .map((item) => {
        if (typeof item === 'string') return item
        if (item?.step || item?.give || item?.exchange) {
          return [item.step ? `第 ${item.step} 步` : '', item.give, item.exchange]
            .filter(Boolean)
            .join('：')
        }
        return shortJson(item)
      })
      .filter(Boolean)
  }
  if (typeof value === 'string') return [value]
  return [shortJson(value)]
}

const scrollToLatest = async () => {
  await nextTick()
  if (talkBoard.value) talkBoard.value.scrollTop = talkBoard.value.scrollHeight
}

const setDefaultAgentSelections = () => {
  selectedVendorAgentIds.value = vendorAgents.value.map((item) => item.id)
  selectedBuyerAgentIds.value = buyerAgents.value.map((item) => item.id)
  selectedReviewAgentIds.value = reviewAgents.value.map((item) => item.id)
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
    if (!selectedProjectId.value && projects.value.length)
      selectedProjectId.value = projects.value[0].id
    setDefaultAgentSelections()
    await loadProjectSummary()
  } catch (error: any) {
    ElMessage.error(error?.message || '加载工作台配置失败')
  } finally {
    loading.value = false
  }
}

const loadProjectSummary = async () => {
  if (!selectedProjectId.value) return
  try {
    const res = await getWorkbenchSummaryApi(selectedProjectId.value)
    summary.value = res.data || {}
    rebuildConversationFromSummary()
  } catch (error: any) {
    ElMessage.error(error?.message || '加载项目对抗记录失败')
  }
}

const rebuildConversationFromSummary = () => {
  const rows = [...(summary.value.rounds || [])].sort(
    (a, b) => (a.round_no || 0) - (b.round_no || 0)
  )
  formalMessages.value = []
  rows.forEach((round: any) => {
    if (round.buyer_action) {
      formalMessages.value.push({
        id: `buyer-${round.id}`,
        round: round.round_no,
        camp: 'buyer',
        title: round.round_no === 1 ? '甲方反馈' : '甲方继续反馈',
        content: round.buyer_action,
        tags: [round.pressure_type || 'pressure'],
        status: round.round_result
      })
    }
    if (round.external_reply && !String(round.round_result || '').startsWith('buyer_')) {
      formalMessages.value.push({
        id: `vendor-${round.id}`,
        round: round.round_no,
        camp: 'vendor',
        title: '乙方正式回复',
        content: round.external_reply,
        tags: ['用户批准', round.user_strategy || '正式发出'].filter(Boolean),
        status: round.round_result
      })
    }
  })
  const latest = rows[rows.length - 1]
  if (!latest) {
    phase.value = 'ready'
    return
  }
  if (['buyer_terminated', 'vendor_stopped', 'judge_stopped'].includes(latest.round_result)) {
    phase.value = 'finished'
    finalReason.value = latest.round_result
    return
  }
  phase.value =
    latest.external_reply && !String(latest.round_result || '').startsWith('buyer_')
      ? 'vendor_sent'
      : 'buyer_spoke'
}

const ensureProject = () => {
  if (!selectedProjectId.value) {
    ElMessage.warning('请先选择项目')
    return false
  }
  return true
}

const conversationPayload = () =>
  conversationMessages.value.map((item) => ({
    round: item.round,
    camp: item.camp,
    title: item.title,
    content: item.content,
    tags: item.tags,
    status: item.status
  }))

const resetRuntimeTrace = (type: RuntimeType) => {
  runtimeEvents.value = []
  agentPanels.value = {}
  runningType.value = type
}

const panelCamp = (type: RuntimeType): Camp => {
  if (type === 'pressure') return 'buyer'
  if (type === 'assessment') return 'vendor'
  return 'system'
}

const panelKey = (event: DealRuntimeEvent, type: RuntimeType) =>
  `${event.agent_id || event.agent_name || panelCamp(type)}`

const ensurePanel = (event: DealRuntimeEvent, type: RuntimeType) => {
  const key = panelKey(event, type)
  if (!agentPanels.value[key]) {
    agentPanels.value[key] = {
      key,
      camp: panelCamp(type),
      agentName: event.agent_name || (type === 'report' ? '裁判复盘 Agent' : 'Agent'),
      agentType: event.agent_type,
      advisorType: event.advisor_type,
      isPrimary: event.is_primary,
      nodeId: event.node_id,
      status: 'running',
      content: ''
    }
  }
  if (event.node_id) agentPanels.value[key].nodeId = event.node_id
  return agentPanels.value[key]
}

const scrollAgentStreams = async () => {
  await nextTick()
  agentStreamBoard.value?.querySelectorAll<HTMLElement>('.agent-card > p').forEach((item) => {
    item.scrollTop = item.scrollHeight
  })
}

const traceTitle = (event: DealRuntimeEvent) => {
  const agentName = event.agent_name ? `${event.agent_name} · ` : ''
  return `${agentName}${event.type}${event.node_id ? ` / ${event.node_id}` : ''}`
}

const handleRuntimeEvent = (type: RuntimeType, event: DealRuntimeEvent) => {
  runtimeEvents.value.push(event)
  if (['agent_started', 'node_started', 'token', 'agent_done', 'error'].includes(event.type)) {
    const panel = ensurePanel(event, type)
    if (event.type === 'token') panel.content += event.content || ''
    if (event.type === 'agent_done') {
      panel.status = 'done'
      panel.output = event.output
    }
    if (event.type === 'error') {
      panel.status = 'error'
      panel.content = event.message || panel.content
    }
    void scrollAgentStreams()
  }
  if (event.type === 'done') applyRuntimeOutput(type, event.output || {})
  if (event.type === 'error') ElMessage.error(event.message || 'Agent 运行链路执行失败')
}

const normalizeVendorPlan = (output: Record<string, any>): VendorPlan => {
  const primaryDecision = output.primary_decision || {}
  const checklist = plainList(output.vendor_checklist, [
    `技术：${shortJson(output.technical) || '确认接口、数据、部署边界'}`,
    `交付：${shortJson(output.delivery) || '确认一期范围和排期'}`,
    `财务：${shortJson(output.finance) || '守住报价和现金流底线'}`,
    `法务：${shortJson(output.legal) || '确认验收、责任和付款条款'}`,
    `销售：${shortJson(output.sales) || '让步必须绑定交换条件'}`
  ])
  const recommendedReply =
    output.recommended_reply ||
    primaryDecision.recommended_reply ||
    output.llm_text ||
    '感谢贵方明确需求。乙方可以继续推进项目评估，但需要同步确认范围边界、交付周期、付款节点和验收标准；任何价格或周期让步都需要与范围、资源投入或付款条件绑定。'
  return {
    checklist,
    recommendedReply,
    bottomLines: plainList(output.bottom_lines || primaryDecision.bottom_lines, [
      '不承诺无边界扩范围',
      '不接受严重低于成本底线的报价',
      '不接受主观验收和大额尾款长期拖延'
    ]),
    concessionPath: plainList(output.concession_path || primaryDecision.concession_path, [
      '小幅让价需换取范围收敛',
      '压缩周期需甲方接口人驻场',
      '增加功能需进入二期或调整付款'
    ]),
    riskRedlines: plainList(output.risk_redlines || primaryDecision.risk_redlines, [
      '无限责任',
      '整体一次性主观验收',
      '尾款账期过长'
    ]),
    approvalRequired: output.approval_required ?? true,
    raw: output
  }
}

const normalizeBuyerPlan = (output: Record<string, any>): BuyerPlan => {
  const message =
    output.buyer_message ||
    output.buyer_action ||
    output.primary_action ||
    '甲方认为乙方回复仍需进一步解释报价、周期和范围边界，请乙方给出更明确的让步方案。'
  const rawStance = output.buyer_stance || output.stance || ''
  const inferred =
    rawStance ||
    (message.includes('接受') || message.includes('认可')
      ? 'accepted'
      : message.includes('终止')
        ? 'terminated'
        : message.includes('不接受') || message.includes('拒绝')
          ? 'rejected'
          : 'continue')
  return {
    message,
    stance: ['accepted', 'rejected', 'terminated'].includes(inferred) ? inferred : 'continue',
    pressureTypes: plainList(output.pressure_types, ['price', 'schedule', 'scope']),
    acceptanceConditions: plainList(output.acceptance_conditions, []),
    raw: output
  }
}

const applyRuntimeOutput = (type: RuntimeType, output: Record<string, any>) => {
  if (type === 'assessment') {
    vendorPlan.value = normalizeVendorPlan(output)
    replyDraft.value = vendorPlan.value.recommendedReply
    phase.value = 'vendor_review'
    return
  }
  if (type === 'pressure') {
    buyerPlan.value = normalizeBuyerPlan(output)
    appendBuyerMessage(buyerPlan.value)
    if (buyerPlan.value.stance !== 'terminated') {
      phase.value = 'buyer_spoke'
      return
    }
    finishNegotiation(`甲方状态：${buyerPlan.value.stance}`)
    return
  }
  reportOutput.value = output
  reportVisible.value = true
  phase.value = 'finished'
}

const runVendorAnalysis = async (revision = false) => {
  if (!ensureProject() || isRunning.value) return
  if (!selectedVendorAgentIds.value.length) {
    ElMessage.warning('请至少选择一个乙方顾问 Agent')
    return
  }
  const previousPhase = phase.value
  const currentPhase = revision
    ? 'vendor_revision'
    : previousPhase === 'buyer_spoke'
      ? 'vendor_response'
      : 'vendor_analysis'
  const buyerMessage = lastBuyerMessage.value?.content || ''
  const previousVendorReply = lastVendorReply.value || ''
  phase.value = 'vendor_analyzing'
  resetRuntimeTrace('assessment')
  try {
    await streamWorkbenchRunApi(
      selectedProjectId.value!,
      'assessment',
      {
        phase: currentPhase,
        strict_config: true,
        user_instruction: userInstruction.value,
        vendor_agent_ids: selectedVendorAgentIds.value,
        query:
          currentPhase === 'vendor_analysis'
            ? `${currentProject.value?.project_name || ''} ${buyerMessage}`.trim()
            : `请针对甲方本轮反馈制定乙方回复。甲方最新反馈：${buyerMessage}。上一轮乙方回复：${previousVendorReply}`.trim(),
        latest_buyer_message: buyerMessage,
        previous_vendor_reply: previousVendorReply,
        round_no: currentRound.value,
        baseline: {
          project: currentProject.value,
          current_vendor_plan: vendorPlan.value,
          user_instruction: userInstruction.value,
          reply_draft: replyDraft.value,
          latest_buyer_message: buyerMessage,
          previous_vendor_reply: previousVendorReply
        },
        conversation: conversationPayload()
      },
      (event) => handleRuntimeEvent('assessment', event)
    )
  } catch (error: any) {
    phase.value = revision && vendorPlan.value ? 'vendor_review' : 'ready'
    ElMessage.error(error?.message || '乙方 Agent 分析失败')
  } finally {
    runningType.value = ''
  }
}

const requestVendorRevision = async () => {
  const instruction = userInstruction.value.trim()
  if (!instruction) {
    ElMessage.warning('请先输入要调整的策略、底线或话术要求')
    return
  }
  if (!ensureProject()) return
  try {
    await addInterventionApi(selectedProjectId.value!, {
      intervention_type: 'strategy_revision',
      buyer_feedback: lastBuyerMessage.value?.content,
      selected_strategy: 'user_revision',
      edited_reply: replyDraft.value,
      baseline_changes_json: {
        user_instruction: instruction,
        current_vendor_plan: vendorPlan.value,
        conversation: conversationPayload()
      }
    })
    await runVendorAnalysis(true)
  } catch (error: any) {
    ElMessage.error(error?.message || '保存用户调整失败')
  }
}

const approveVendorReply = async () => {
  const text = replyDraft.value.trim()
  if (!ensureProject() || !text) {
    ElMessage.warning('请先确认乙方正式回复')
    return
  }
  try {
    await addInterventionApi(selectedProjectId.value!, {
      intervention_type: 'vendor_reply_approved',
      buyer_feedback: lastBuyerMessage.value?.content,
      selected_strategy: 'approved_by_user',
      edited_reply: text,
      baseline_changes_json: {
        user_instruction: userInstruction.value,
        vendor_plan: vendorPlan.value
      }
    })
    await addRoundApi(selectedProjectId.value!, {
      pressure_type: buyerPlan.value?.pressureTypes?.[0] || 'initial_demand',
      buyer_action: lastBuyerMessage.value?.content,
      advisor_suggestion_json: vendorPlan.value?.raw || vendorPlan.value,
      user_strategy: 'approved_by_user',
      external_reply: text,
      round_result: 'vendor_sent',
      risk_delta_json: {
        bottom_lines: vendorPlan.value?.bottomLines,
        risk_redlines: vendorPlan.value?.riskRedlines
      }
    })
    formalMessages.value.push({
      id: `vendor-${Date.now()}`,
      round: currentRound.value,
      camp: 'vendor',
      title: '乙方正式回复',
      content: text,
      tags: ['用户批准', '正式发出'],
      status: 'vendor_sent'
    })
    phase.value = 'vendor_sent'
    userInstruction.value = ''
    await scrollToLatest()
    await runBuyerResponse()
  } catch (error: any) {
    ElMessage.error(error?.message || '乙方正式回复保存失败')
  }
}

const runBuyerResponse = async () => {
  if (!ensureProject() || isRunning.value) return
  if (!selectedBuyerAgentIds.value.length) {
    ElMessage.warning('请至少选择一个甲方对抗 Agent')
    return
  }
  phase.value = 'buyer_analyzing'
  resetRuntimeTrace('pressure')
  try {
    await streamWorkbenchRunApi(
      selectedProjectId.value!,
      'pressure',
      {
        phase: 'buyer_response',
        strict_config: true,
        buyer_agent_ids: selectedBuyerAgentIds.value,
        buyer_feedback: lastBuyerMessage.value?.content,
        last_vendor_reply: lastVendorReply.value,
        conversation: conversationPayload(),
        baseline: {
          project: currentProject.value,
          vendor_plan: vendorPlan.value,
          user_instruction: userInstruction.value
        }
      },
      (event) => handleRuntimeEvent('pressure', event)
    )
    if (buyerPlan.value) await persistBuyerRound(buyerPlan.value)
  } catch (error: any) {
    phase.value = 'vendor_sent'
    ElMessage.error(error?.message || '甲方 Agent 分析失败')
  } finally {
    runningType.value = ''
  }
}

const persistBuyerRound = async (plan: BuyerPlan) => {
  const resultMap: Record<BuyerPlan['stance'], string> = {
    continue: 'buyer_continue',
    accepted: 'buyer_accepted',
    rejected: 'buyer_rejected',
    terminated: 'buyer_terminated'
  }
  await addRoundApi(selectedProjectId.value!, {
    pressure_type: plan.pressureTypes[0] || 'buyer_final',
    buyer_action: plan.message,
    advisor_suggestion_json: plan.raw,
    user_strategy: 'buyer_final_stance',
    round_result: resultMap[plan.stance],
    risk_delta_json: {
      buyer_stance: plan.stance,
      acceptance_conditions: plan.acceptanceConditions
    }
  })
}

const appendBuyerMessage = async (plan: BuyerPlan) => {
  const statusMap: Record<string, string> = {
    continue: 'buyer_continue',
    accepted: 'buyer_accepted',
    rejected: 'buyer_rejected',
    terminated: 'buyer_terminated'
  }
  formalMessages.value.push({
    id: `buyer-${Date.now()}`,
    round: currentRound.value,
    camp: 'buyer',
    title: plan.stance === 'continue' ? '甲方正式反馈' : '甲方终局反馈',
    content: plan.message,
    tags: plan.pressureTypes,
    status: statusMap[plan.stance]
  })
  await scrollToLatest()
}

const stopByVendor = async () => {
  if (!ensureProject()) return
  const reason =
    userInstruction.value.trim() || '乙方判断当前价格、范围、付款或验收风险不可接受，主动终止谈判。'
  try {
    await addRoundApi(selectedProjectId.value!, {
      pressure_type: 'vendor_stop',
      buyer_action: lastBuyerMessage.value?.content,
      advisor_suggestion_json: vendorPlan.value?.raw || vendorPlan.value,
      user_strategy: 'vendor_stop',
      external_reply: reason,
      round_result: 'vendor_stopped',
      risk_delta_json: { reason }
    })
    formalMessages.value.push({
      id: `vendor-stop-${Date.now()}`,
      round: currentRound.value,
      camp: 'vendor',
      title: '乙方终止谈判',
      content: reason,
      tags: ['乙方终止', '风险止损'],
      status: 'vendor_stopped'
    })
    finishNegotiation('乙方主动终止谈判')
  } catch (error: any) {
    ElMessage.error(error?.message || '终止谈判保存失败')
  }
}

const finishNegotiation = (reason: string) => {
  finalReason.value = reason
  phase.value = 'finished'
}

const runDecisionReport = async (reason = finalReason.value || '用户请求裁判复盘') => {
  if (!ensureProject() || isRunning.value) return
  if (!selectedReviewAgentIds.value.length) {
    ElMessage.warning('请至少选择一个裁判复盘 Agent')
    return
  }
  finalReason.value = reason
  resetRuntimeTrace('report')
  try {
    await streamWorkbenchRunApi(
      selectedProjectId.value!,
      'report',
      {
        phase: 'final_report',
        strict_config: true,
        review_agent_ids: selectedReviewAgentIds.value,
        termination_reason: reason,
        conversation: conversationPayload(),
        vendor_plan: vendorPlan.value,
        buyer_plan: buyerPlan.value
      },
      (event) => handleRuntimeEvent('report', event)
    )
    if (reportOutput.value) {
      await persistDecisionReport(reason)
    }
  } catch (error: any) {
    ElMessage.error(error?.message || '裁判复盘失败')
  } finally {
    runningType.value = ''
  }
}

const persistDecisionReport = async (reason: string) => {
  const output = reportOutput.value || {}
  await dealWorkbenchApi.create('decision-reports', {
    project_id: selectedProjectId.value,
    decision: output.decision || output.final_result || 'conditional_accept',
    decision_score: output.decision_score,
    pricing_strategy_json: output.pricing_strategy,
    concession_path_json: output.concession_path,
    risk_redlines_json: output.risk_redlines,
    communication_summary: output.communication_summary || reason,
    report_ref: `runtime://deal-workbench/project-${selectedProjectId.value}/decision-report`
  })
  if (currentProject.value) {
    await dealWorkbenchApi.update('projects', {
      ...currentProject.value,
      project_stage: 'reported'
    })
    currentProject.value.project_stage = 'reported'
  }
}

const judgeStop = async () => {
  if (!ensureProject()) return
  const reason = '裁判强制终止：风险或回合数已达到阈值'
  try {
    await addRoundApi(selectedProjectId.value!, {
      pressure_type: 'judge_stop',
      buyer_action: lastBuyerMessage.value?.content,
      advisor_suggestion_json: {
        vendor_plan: vendorPlan.value,
        buyer_plan: buyerPlan.value
      },
      user_strategy: 'judge_stop',
      external_reply: lastVendorReply.value,
      round_result: 'judge_stopped',
      risk_delta_json: { reason }
    })
    finishNegotiation(reason)
    await runDecisionReport('judge_stopped')
  } catch (error: any) {
    ElMessage.error(error?.message || '裁判终止保存失败')
  }
}

watch(selectedProjectId, async () => {
  vendorPlan.value = undefined
  buyerPlan.value = undefined
  reportOutput.value = undefined
  replyDraft.value = ''
  userInstruction.value = ''
  await loadProjectSummary()
})

onMounted(loadWorkbenchData)
</script>

<template>
  <div class="workbench-page" v-loading="loading">
    <header class="workbench-header">
      <div class="title-block">
        <div class="eyebrow">DealWarRoom 对抗工作台</div>
        <h1>乙方项目接单与甲方对抗推演</h1>
        <p>甲方提出需求，乙方 Agent 协同分析，用户批准后正式发出，再由甲方 Agent 继续对抗。</p>
      </div>
      <div class="status-block">
        <span class="status-pill" :class="phaseMeta.tone">{{ phaseMeta.title }}</span>
        <span class="status-pill">第 {{ currentRound }} 轮</span>
        <button type="button" :disabled="isRunning || !selectedProjectId" @click="judgeStop"
          >裁判终止并复盘</button
        >
        <button
          type="button"
          class="primary"
          :disabled="isRunning || !selectedProjectId"
          @click="runDecisionReport()"
        >
          生成结果报告
        </button>
      </div>
    </header>

    <section class="config-bar">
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
        <label>乙方 Agent</label>
        <ElSelect
          v-model="selectedVendorAgentIds"
          multiple
          collapse-tags
          collapse-tags-tooltip
          filterable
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
        <label>甲方 Agent</label>
        <ElSelect
          v-model="selectedBuyerAgentIds"
          multiple
          collapse-tags
          collapse-tags-tooltip
          filterable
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
        <label>裁判 Agent</label>
        <ElSelect
          v-model="selectedReviewAgentIds"
          multiple
          collapse-tags
          collapse-tags-tooltip
          filterable
        >
          <ElOption
            v-for="agent in reviewAgents"
            :key="agent.id"
            :label="agentOptionLabel(agent)"
            :value="agent.id"
          />
        </ElSelect>
      </div>
      <button type="button" :disabled="isRunning" @click="loadWorkbenchData">刷新配置</button>
    </section>

<<<<<<< HEAD
    <section class="health-row">
      <div class="health-card" :class="{ danger: !orchestrationHealth.vendor?.valid }">
        <strong>乙方主 Agent</strong>
        <span>{{ primaryVendorAgent?.agent_name || '未配置' }}</span>
      </div>
      <div class="health-card" :class="{ danger: !orchestrationHealth.buyer?.valid }">
        <strong>甲方主 Agent</strong>
        <span>{{ primaryBuyerAgent?.agent_name || '未配置' }}</span>
      </div>
      <div class="phase-hint">{{ phaseMeta.hint }}</div>
    </section>

    <main class="workbench-main">
      <aside class="buyer-work-panel panel">
        <div class="panel-head">
          <strong>甲方工作栏</strong>
          <span>内部施压视角</span>
        </div>
        <div class="buyer-work-body">
          <div class="buyer-demand-card">
            <span>当前甲方发言</span>
            <p>{{ lastBuyerMessage?.content || initialBuyerMessage.content }}</p>
          </div>
          <div class="buyer-work-item" v-for="item in buyerWorkItems" :key="item.label">
            <label>{{ item.label }}</label>
            <strong>{{ item.value }}</strong>
          </div>
          <div class="buyer-angle-list">
            <div v-for="angle in buyerWorkAngles" :key="angle.title" class="buyer-angle">
              <div class="buyer-angle-head">
                <strong>{{ angle.title }}</strong>
                <span>{{ angle.value }}</span>
              </div>
              <div class="buyer-angle-bar"><i :style="{ width: `${angle.value}%` }"></i></div>
              <p>{{ angle.text }}</p>
=======
    <main class="workbench-grid">
      <section class="panel left-think glass-panel glass-panel--left">
        <div class="panel-hd glass-hd"><span>甲方思考角度</span><span class="pill red">内部推演</span></div>
        <div class="panel-bd">
          <div v-if="assessmentOutput" class="assessment-box">
            <h3>乙方初评摘要</h3>
            <div
              v-for="key in ['technical', 'delivery', 'finance', 'legal', 'sales', 'executive']"
              :key="key"
              class="assessment-row"
            >
              <strong>{{ key }}</strong>
              <span>{{ shortJson(assessmentOutput[key]) }}</span>
>>>>>>> c86c46c7d72c8f0993f72f5e6bdfe031ab169630
            </div>
          </div>
        </div>
      </aside>

      <section class="conversation-panel panel">
        <div class="panel-head">
          <strong>正式对话区</strong>
          <span>只展示甲方正式发言和用户批准后的乙方正式回复</span>
        </div>
        <div ref="talkBoard" class="conversation-list">
          <div v-if="!currentProject" class="empty-state">请选择项目后开始推演。</div>
          <article
            v-for="message in conversationMessages"
            :key="message.id"
            class="message-card"
            :class="message.camp"
          >
            <div class="message-meta">
              <span class="avatar">{{
                message.camp === 'buyer' ? '甲' : message.camp === 'vendor' ? '乙' : '审'
              }}</span>
              <div>
                <strong>{{ message.title }}</strong>
                <em>第 {{ message.round }} 轮</em>
              </div>
            </div>
            <p>{{ message.content }}</p>
            <div class="tags">
              <span v-for="tag in message.tags" :key="tag">{{ tag }}</span>
            </div>
          </article>
        </div>
      </section>

      <aside class="agent-panel panel">
        <div class="panel-head">
          <strong>Agent 协同区</strong>
          <span>{{ isRunning ? '实时运行中' : '等待下一步' }}</span>
        </div>
        <div ref="agentStreamBoard" class="agent-list">
          <div v-if="vendorPlan" class="decision-card vendor">
            <div class="decision-title">
              <strong>乙方主 Agent 清单</strong>
              <span>待用户批准</span>
            </div>
            <ul>
              <li v-for="item in vendorPlan.checklist" :key="item">{{ item }}</li>
            </ul>
          </div>
          <div v-if="buyerPlan" class="decision-card buyer">
            <div class="decision-title">
              <strong>甲方主 Agent 反馈</strong>
              <span>{{ buyerPlan.stance }}</span>
            </div>
            <p>{{ buyerPlan.message }}</p>
          </div>
<<<<<<< HEAD
          <div
            v-for="panel in agentPanelList"
            :key="panel.key"
            class="agent-card"
            :class="panel.camp"
          >
            <div class="agent-card-head">
              <strong>{{ panel.agentName }}</strong>
              <span :class="{ primary: panel.isPrimary === 1 }">{{
                panel.isPrimary === 1 ? '主 Agent' : panel.advisorType || panel.nodeId || '子 Agent'
              }}</span>
            </div>
            <p>{{ panel.content || shortJson(panel.output) || '等待输出...' }}</p>
          </div>
          <div v-if="!agentPanelList.length && !vendorPlan && !buyerPlan" class="empty-state">
            点击“开始乙方分析”后，这里会展示子 Agent 分析流和主 Agent 拍板结果。
          </div>
=======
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
>>>>>>> c86c46c7d72c8f0993f72f5e6bdfe031ab169630
        </div>
      </aside>

<<<<<<< HEAD
      <section class="approval-panel panel">
        <div class="panel-head">
          <strong>用户审批聊天区</strong>
          <span>你代表乙方决定是否发出</span>
        </div>
        <div class="approval-grid">
          <div class="approval-left">
            <label>调整要求</label>
=======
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
>>>>>>> c86c46c7d72c8f0993f72f5e6bdfe031ab169630
            <textarea
              v-model="userInstruction"
              placeholder="例如：甲方是战略客户，语气柔和；但报价不能低于 120 万，90 天只承诺 MVP。"
            ></textarea>
            <div class="button-row">
              <button
                type="button"
<<<<<<< HEAD
                class="primary"
                :disabled="!canStartVendor"
                @click="runVendorAnalysis(false)"
=======
                class="btn btn-chip"
                @click="applyQuickIntervention(item.value)"
                >{{ item.label }}</button
>>>>>>> c86c46c7d72c8f0993f72f5e6bdfe031ab169630
              >
                {{ phase === 'vendor_analyzing' ? '乙方分析中...' : '开始乙方分析' }}
              </button>
              <button
                type="button"
                :disabled="isRunning || phase !== 'vendor_review'"
                @click="requestVendorRevision"
              >
                按要求重新分析
              </button>
              <button
                type="button"
                class="danger"
                :disabled="isRunning || !selectedProjectId"
                @click="stopByVendor"
              >
                乙方终止谈判
              </button>
            </div>
          </div>
          <div class="approval-right">
            <label>乙方对外回复草稿</label>
            <textarea
              v-model="replyDraft"
              placeholder="乙方主 Agent 会在这里整理建议回复，用户可编辑后批准发出。"
            ></textarea>
            <div class="button-row right">
              <button type="button" :disabled="!canBuyerAnalyze" @click="runBuyerResponse"
                >甲方开始分析</button
              >
              <button
                type="button"
                class="green"
                :disabled="!canApproveVendor"
                @click="approveVendorReply"
              >
                批准并作为乙方发出
              </button>
            </div>
          </div>
        </div>
      </section>

      <section class="trace-panel panel">
        <div class="panel-head">
          <strong>运行事件</strong>
          <span>RAG / MCP / Skill / Schema / Token</span>
        </div>
        <div class="trace-list">
          <div
            v-for="event in traceItems"
            :key="`${event.sequence}-${event.type}-${event.node_id}`"
            class="trace-item"
          >
            <strong>{{ traceTitle(event) }}</strong>
            <span>{{
              event.content || event.message || event.pressure_level || event.buyer_stance || ''
            }}</span>
          </div>
          <div v-if="!traceItems.length" class="empty-state">暂无运行事件。</div>
        </div>
      </section>
    </main>

    <ElDialog v-model="reportVisible" title="对抗结果报告" width="780px" align-center>
      <div class="report-copy">
        <p><strong>最终结论：</strong>{{ reportOutput?.final_result || reportDecisionText }}</p>
        <p><strong>报价策略：</strong>{{ shortJson(reportOutput?.pricing_strategy) || '暂无' }}</p>
        <p><strong>让步路径：</strong>{{ shortJson(reportOutput?.concession_path) || '暂无' }}</p>
        <p><strong>风险红线：</strong>{{ shortJson(reportOutput?.risk_redlines) || '暂无' }}</p>
        <p><strong>沟通摘要：</strong>{{ reportOutput?.communication_summary || '暂无' }}</p>
      </div>
    </ElDialog>
  </div>
</template>

<style scoped lang="less">
.workbench-page {
<<<<<<< HEAD
  --bg: #f4f7fb;
  --card: #fff;
  --line: #dfe7f2;
  --text: #172033;
  --muted: #667085;
  --blue: #2f6bff;
  --blue-soft: #eef4ff;
  --green: #16a34a;
  --green-soft: #edfdf4;
  --red: #e5484d;
  --red-soft: #fff1f2;
  --orange: #b45309;
  --orange-soft: #fff7e6;
  --purple: #7c3aed;
  --purple-soft: #f4efff;
  display: flex;
  flex-direction: column;
  flex: 1;
  height: 100vh;
  min-height: 0;
  overflow: hidden;
  background: var(--bg);
=======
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
>>>>>>> c86c46c7d72c8f0993f72f5e6bdfe031ab169630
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
<<<<<<< HEAD

button {
  height: 30px;
  border: 1px solid #d6deeb;
  border-radius: 6px;
  background: #fff;
  color: var(--text);
  padding: 0 12px;
  font-size: 13px;
  cursor: pointer;
}

button:disabled {
  cursor: not-allowed;
  opacity: 0.56;
}

button.primary {
  border-color: var(--blue);
  background: var(--blue);
  color: #fff;
}

button.green {
  border-color: var(--green);
  background: var(--green);
  color: #fff;
}

button.danger {
  border-color: var(--red);
  background: var(--red);
  color: #fff;
}

.workbench-header {
  flex: 0 0 54px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 7px 12px;
=======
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
button:disabled {
  cursor: not-allowed;
  opacity: 0.58;
  transform: none;
  box-shadow: none;
}
.primary {
  background: var(--blue);
  border-color: var(--blue);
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
>>>>>>> c86c46c7d72c8f0993f72f5e6bdfe031ab169630
  border-bottom: 1px solid var(--line);
  background: #fff;
}

.title-block {
  min-width: 0;
}

.eyebrow {
  color: var(--blue);
  font-size: 11px;
  font-weight: 800;
}

h1 {
  margin: 1px 0 2px;
  font-size: 18px;
  line-height: 1.2;
}

.title-block p {
  margin: 0;
  color: var(--muted);
  font-size: 11px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.status-block,
.button-row {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.status-pill {
  display: inline-flex;
  align-items: center;
  min-height: 24px;
  border-radius: 999px;
  padding: 0 8px;
  background: var(--blue-soft);
  color: var(--blue);
  font-size: 12px;
  font-weight: 800;
  white-space: nowrap;
}

.status-pill.green {
  background: var(--green-soft);
  color: var(--green);
}

.status-pill.red {
  background: var(--red-soft);
  color: var(--red);
}

.status-pill.orange {
  background: var(--orange-soft);
  color: var(--orange);
}

.status-pill.purple {
  background: var(--purple-soft);
  color: var(--purple);
}

.status-pill.gray {
  background: #f1f5f9;
  color: #475467;
}

.config-bar {
  flex: 0 0 58px;
  display: grid;
  grid-template-columns: minmax(220px, 1.1fr) repeat(3, minmax(190px, 1fr)) auto;
  gap: 8px;
  align-items: center;
  padding: 6px 10px;
  border-bottom: 1px solid var(--line);
  background: #fff;
}

.config-field {
  min-width: 0;
}

.config-field label,
.approval-panel label {
  display: block;
  margin-bottom: 3px;
  color: var(--muted);
  font-size: 12px;
  font-weight: 800;
}

.config-field :deep(.el-select) {
  width: 100%;
}

.config-field :deep(.el-select__wrapper) {
  height: 30px;
  min-height: 30px;
  overflow: hidden;
  align-items: center;
}

.config-field :deep(.el-select__selection) {
  min-width: 0;
  flex-wrap: nowrap;
  overflow: hidden;
}

.config-field :deep(.el-select__selected-item) {
  flex: 0 1 auto;
  min-width: 0;
  max-width: calc(100% - 38px);
}

.config-field :deep(.el-tag) {
  height: 22px;
  max-width: 100%;
  margin: 0 4px 0 0;
}

.config-field :deep(.el-tag__content),
.config-field :deep(.el-select__tags-text) {
  display: inline-block;
  max-width: 100%;
  overflow: hidden;
  text-overflow: ellipsis;
  vertical-align: bottom;
  white-space: nowrap;
}

.config-field :deep(.el-select__input-wrapper) {
  min-width: 0;
}

.health-row {
  flex: 0 0 30px;
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 3px 10px;
  border-bottom: 1px solid var(--line);
  background: #fbfcff;
}

.health-card {
  display: flex;
  align-items: center;
  gap: 8px;
  height: 24px;
  border: 1px solid #bbf7d0;
  border-radius: 6px;
  background: var(--green-soft);
  padding: 0 10px;
  color: #166534;
  font-size: 12px;
}

.health-card.danger {
  border-color: #fecdd3;
  background: var(--red-soft);
  color: var(--red);
}

.phase-hint {
  min-width: 0;
  color: var(--muted);
  font-size: 12px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.workbench-main {
  flex: 1;
  min-height: 0;
  display: grid;
<<<<<<< HEAD
  grid-template-columns: 280px minmax(480px, 1fr) 380px;
  grid-template-rows: minmax(0, 1fr) 210px;
  gap: 8px;
  padding: 8px;
}

.panel {
  min-height: 0;
  overflow: hidden;
  border: 1px solid var(--line);
  border-radius: 8px;
  background: var(--card);
  box-shadow: 0 10px 28px rgba(16, 24, 40, 0.05);
}

.panel-head {
  height: 40px;
=======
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
>>>>>>> c86c46c7d72c8f0993f72f5e6bdfe031ab169630
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
<<<<<<< HEAD
  border-bottom: 1px solid var(--line);
  padding: 0 10px;
}

.panel-head strong {
  font-size: 14px;
=======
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
>>>>>>> c86c46c7d72c8f0993f72f5e6bdfe031ab169630
}

.panel-head span {
  color: var(--muted);
  font-size: 12px;
}

.buyer-work-panel {
  grid-column: 1;
  grid-row: 1;
}

.conversation-panel {
  grid-column: 2;
  grid-row: 1;
}

.agent-panel {
  grid-column: 3;
  grid-row: 1;
}

.approval-panel {
  grid-column: 1 / span 2;
  grid-row: 2;
}

.trace-panel {
  grid-column: 3;
  grid-row: 2;
}
<<<<<<< HEAD

.conversation-list,
.agent-list,
.trace-list {
  height: calc(100% - 40px);
  overflow: auto;
  padding: 10px;
=======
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
>>>>>>> c86c46c7d72c8f0993f72f5e6bdfe031ab169630
}

.buyer-work-body {
  height: calc(100% - 40px);
  overflow: auto;
  padding: 10px;
}

.buyer-demand-card {
  border: 1px solid #fecdd3;
  border-left: 5px solid var(--red);
  border-radius: 8px;
  background: #fff7f7;
  padding: 12px;
  margin-bottom: 10px;
}

.buyer-demand-card span,
.buyer-work-item label {
  display: block;
  color: var(--muted);
<<<<<<< HEAD
=======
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
>>>>>>> c86c46c7d72c8f0993f72f5e6bdfe031ab169630
  font-size: 12px;
  font-weight: 800;
}
<<<<<<< HEAD

.buyer-demand-card p {
  margin: 8px 0 0;
  color: #344054;
  font-size: 13px;
  line-height: 1.6;
  white-space: pre-wrap;
}

.buyer-work-item {
  border: 1px solid var(--line);
  border-radius: 8px;
  background: #fff;
  padding: 10px;
  margin-bottom: 8px;
}

.buyer-work-item strong {
  display: block;
  margin-top: 5px;
  color: var(--text);
  font-size: 13px;
  line-height: 1.45;
}

.buyer-angle-list {
  margin-top: 10px;
}

.buyer-angle {
  border: 1px solid var(--line);
  border-radius: 8px;
  background: #fbfcff;
  padding: 10px;
  margin-bottom: 8px;
}

.buyer-angle-head {
=======
.card-top {
>>>>>>> c86c46c7d72c8f0993f72f5e6bdfe031ab169630
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
<<<<<<< HEAD
=======
  margin-bottom: 8px;
>>>>>>> c86c46c7d72c8f0993f72f5e6bdfe031ab169630
}

.buyer-angle-head strong {
  font-size: 13px;
}

.buyer-angle-head span {
  color: var(--red);
  font-size: 12px;
  font-weight: 900;
}

.buyer-angle-bar {
  height: 7px;
  margin: 8px 0;
  overflow: hidden;
  border-radius: 999px;
  background: #eef2f7;
}

.buyer-angle-bar i {
  display: block;
  height: 100%;
  border-radius: 999px;
  background: linear-gradient(90deg, var(--red), #f59e0b);
}

.buyer-angle p {
  margin: 0;
  color: var(--muted);
  font-size: 12px;
  line-height: 1.5;
}

.conversation-list {
  background: linear-gradient(
      90deg,
      rgba(229, 72, 77, 0.045) 0 49.8%,
      rgba(47, 107, 255, 0.05) 49.8% 100%
    ),
    #fbfcff;
}

.message-card {
  width: min(72%, 620px);
  margin-bottom: 14px;
  border: 1px solid var(--line);
  border-radius: 8px;
  background: #fff;
  padding: 13px;
}

.message-card.buyer {
  margin-right: auto;
  border-color: #fecdd3;
  border-left: 5px solid var(--red);
}

.message-card.vendor {
  margin-left: auto;
  border-color: #bfdbfe;
  border-left: 5px solid var(--blue);
}

.message-meta {
  display: flex;
  align-items: center;
  gap: 9px;
  margin-bottom: 8px;
}
<<<<<<< HEAD

.message-meta .avatar {
  width: 30px;
  height: 30px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border-radius: 6px;
  background: #eff6ff;
  color: var(--blue);
  font-weight: 900;
}

.message-card.buyer .avatar {
  background: var(--red-soft);
  color: var(--red);
}

.message-meta div {
  display: flex;
  flex-direction: column;
  gap: 2px;
=======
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
>>>>>>> c86c46c7d72c8f0993f72f5e6bdfe031ab169630
}

.message-meta em {
  color: var(--muted);
  font-size: 11px;
  font-style: normal;
}

.message-card p,
.agent-card p,
.decision-card p {
  margin: 0;
  color: #344054;
  font-size: 13px;
<<<<<<< HEAD
  line-height: 1.65;
  white-space: pre-wrap;
  word-break: break-word;
=======
  line-height: 1.62;
  color: rgba(255, 255, 255, 0.92);
>>>>>>> c86c46c7d72c8f0993f72f5e6bdfe031ab169630
}

.tags {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-top: 10px;
}
<<<<<<< HEAD

.tags span {
  border-radius: 999px;
  background: #f1f5f9;
  color: #475467;
  padding: 4px 8px;
=======
.tag-mini,
.meta-pill {
  padding: 3px 10px;
  border-radius: 999px;
>>>>>>> c86c46c7d72c8f0993f72f5e6bdfe031ab169630
  font-size: 11px;
  font-weight: 600;
  border: 1px solid var(--glass-border);
  background: rgba(255, 255, 255, 0.05);
  color: var(--muted);
}
<<<<<<< HEAD

.decision-card,
.agent-card {
  margin-bottom: 8px;
  border: 1px solid var(--line);
  border-radius: 8px;
  background: #fff;
  padding: 10px;
}

.agent-card {
  height: 142px;
  display: flex;
  flex-direction: column;
  min-height: 0;
}

.agent-card > p {
  flex: 1;
  min-height: 0;
  overflow: auto;
  border-radius: 6px;
  background: #f8fafc;
  padding: 8px;
  font-size: 12px;
  line-height: 1.55;
}

.decision-card.vendor {
  border-color: #bfdbfe;
  background: #f8fbff;
}

.decision-card.buyer {
  border-color: #fecdd3;
  background: #fff7f7;
}

.decision-title,
.agent-card-head {
  flex: 0 0 auto;
=======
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
>>>>>>> c86c46c7d72c8f0993f72f5e6bdfe031ab169630
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 6px;
<<<<<<< HEAD
}

.decision-title span,
.agent-card-head span {
  border-radius: 999px;
  background: #f1f5f9;
  color: #475467;
  padding: 3px 7px;
  font-size: 11px;
  font-weight: 800;
}

.agent-card-head span.primary {
  background: var(--orange-soft);
  color: var(--orange);
}

.decision-card ul {
  margin: 0;
  padding-left: 18px;
  color: #344054;
  font-size: 12px;
=======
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
>>>>>>> c86c46c7d72c8f0993f72f5e6bdfe031ab169630
  line-height: 1.75;
  p {
    margin: 0 0 12px;
    &:last-child {
      margin-bottom: 0;
    }
  }
}
<<<<<<< HEAD

.agent-card.vendor {
  border-left: 4px solid var(--blue);
}

.agent-card.buyer {
  border-left: 4px solid var(--red);
}

.agent-card.system {
  border-left: 4px solid var(--purple);
}

.approval-grid {
  height: calc(100% - 48px);
  display: grid;
  grid-template-columns: 0.9fr 1.1fr;
  gap: 12px;
  padding: 12px;
}

.approval-left,
.approval-right {
  min-height: 0;
  display: flex;
  flex-direction: column;
}

textarea {
  flex: 1;
  min-height: 94px;
  resize: none;
  border: 1px solid #d8e0ec;
  border-radius: 8px;
  outline: none;
  padding: 10px;
  color: var(--text);
  font: inherit;
  font-size: 13px;
  line-height: 1.55;
}

textarea:focus {
  border-color: var(--blue);
  box-shadow: 0 0 0 3px rgba(47, 107, 255, 0.1);
}

.button-row {
  margin-top: 10px;
}

.button-row.right {
  justify-content: flex-end;
}

.trace-item {
  display: grid;
  grid-template-columns: 170px 1fr;
  gap: 8px;
  border-bottom: 1px solid #eef2f7;
  padding: 8px 0;
  font-size: 12px;
}

.trace-item strong {
  color: #344054;
}

.trace-item span {
  min-width: 0;
  color: var(--muted);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.empty-state {
  min-height: 120px;
  display: flex;
  align-items: center;
  justify-content: center;
  border: 1px dashed var(--line);
  border-radius: 8px;
  background: #fbfcff;
  color: var(--muted);
  font-size: 13px;
  text-align: center;
  padding: 16px;
}

.report-copy {
  color: #344054;
  font-size: 13px;
  line-height: 1.7;
}

.report-copy p {
  margin: 0 0 12px;
  white-space: pre-wrap;
=======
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
>>>>>>> c86c46c7d72c8f0993f72f5e6bdfe031ab169630
}
</style>
