<script setup lang="ts">
import { computed, nextTick, onMounted, ref, watch } from 'vue'
import { ElDialog, ElMessage, ElMessageBox, ElOption, ElSelect } from 'element-plus'
import {
  addInterventionApi,
  addRoundApi,
  dealWorkbenchApi,
  DealRuntimeEvent,
  generateVendorScriptLibraryApi,
  getWorkbenchSummaryApi,
  listWorkbenchArchivesApi,
  loadWorkbenchArchiveApi,
  resetWorkbenchNegotiationApi,
  saveWorkbenchArchiveApi,
  streamWorkbenchRunApi,
  VendorScriptCandidate,
  VendorScriptLibrary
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

interface VendorRunContext {
  revision: boolean
  currentPhase: 'vendor_analysis' | 'vendor_response' | 'vendor_revision'
  buyerMessage: string
  previousVendorReply: string
  roundNo: number
}

const phase = ref<WorkbenchPhase>('ready')
const runningType = ref<RuntimeType | ''>('')
const loading = ref(false)
const reportVisible = ref(false)
const archiveVisible = ref(false)
const scriptLibraryVisible = ref(false)
const scriptLibraryLoading = ref(false)
const archiveLoading = ref(false)
const talkBoard = ref<HTMLElement>()
const buyerWorkBoard = ref<HTMLElement>()
const agentStreamBoard = ref<HTMLElement>()

const projects = ref<any[]>([])
const workflowOptions = ref<Record<string, any>>({})
const summary = ref<Record<string, any>>({})
const archives = ref<any[]>([])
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
const archiveName = ref('')
const archiveDesc = ref('')
const vendorScriptLibrary = ref<VendorScriptLibrary>()
const selectedVendorScript = ref<VendorScriptCandidate>()
const pendingVendorRun = ref<VendorRunContext>()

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
const buyerMessageList = computed(() =>
  conversationMessages.value.filter((item) => item.camp === 'buyer')
)
const buyerAgentPanelList = computed(() =>
  agentPanelList.value.filter((item) => item.camp === 'buyer')
)
const vendorAgentPanelList = computed(() =>
  agentPanelList.value.filter((item) => item.camp === 'vendor')
)
const primaryVendorAgent = computed(() => vendorAgents.value.find((item) => item.is_primary === 1))
const primaryBuyerAgent = computed(() => buyerAgents.value.find((item) => item.is_primary === 1))
const canStartVendor = computed(
  () =>
    Boolean(selectedProjectId.value) &&
    !isRunning.value &&
    !scriptLibraryLoading.value &&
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

const resetLocalRuntimeState = () => {
  runtimeEvents.value = []
  agentPanels.value = {}
  vendorPlan.value = undefined
  buyerPlan.value = undefined
  reportOutput.value = undefined
  replyDraft.value = ''
  userInstruction.value = ''
  finalReason.value = ''
  vendorScriptLibrary.value = undefined
  selectedVendorScript.value = undefined
  pendingVendorRun.value = undefined
  scriptLibraryVisible.value = false
}

const defaultArchiveName = () => {
  const projectName = currentProject.value?.project_name || '当前项目'
  const now = new Date()
  const pad = (value: number) => String(value).padStart(2, '0')
  return `${projectName} ${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())} ${pad(now.getHours())}:${pad(now.getMinutes())}`
}

const formatArchiveTime = (value?: string) => {
  if (!value) return '-'
  return String(value).slice(0, 16)
}

const archiveCountText = (archive: any) => {
  const counts = archive.row_counts_json || {}
  const rounds = counts.rounds || 0
  const events = counts.events || 0
  const reports = counts.decisionReports || 0
  return `${rounds} 回合 / ${events} 事件 / ${reports} 报告`
}

const loadArchives = async () => {
  if (!ensureProject()) return
  archiveLoading.value = true
  try {
    const res = await listWorkbenchArchivesApi(selectedProjectId.value!)
    archives.value = res.data || []
  } catch (error: any) {
    ElMessage.error(error?.message || '加载谈判存档失败')
  } finally {
    archiveLoading.value = false
  }
}

const openArchiveDialog = async () => {
  if (!ensureProject()) return
  archiveVisible.value = true
  if (!archiveName.value) archiveName.value = defaultArchiveName()
  await loadArchives()
}

const saveArchive = async () => {
  if (!ensureProject()) return
  archiveLoading.value = true
  try {
    await saveWorkbenchArchiveApi(selectedProjectId.value!, {
      archive_name: archiveName.value.trim() || defaultArchiveName(),
      archive_desc: archiveDesc.value.trim()
    })
    ElMessage.success('已保存当前谈判存档')
    archiveName.value = defaultArchiveName()
    archiveDesc.value = ''
    await loadArchives()
  } catch (error: any) {
    ElMessage.error(error?.message || '保存谈判存档失败')
  } finally {
    archiveLoading.value = false
  }
}

const loadArchive = async (archive: any) => {
  if (!ensureProject()) return
  try {
    await ElMessageBox.confirm(
      `确定读取「${archive.archive_name}」吗？当前项目未存档的谈判记录会被覆盖。`,
      '读取谈判存档',
      { type: 'warning' }
    )
    archiveLoading.value = true
    const res = await loadWorkbenchArchiveApi(selectedProjectId.value!, archive.id)
    summary.value = res.data?.summary || {}
    resetLocalRuntimeState()
    rebuildConversationFromSummary()
    archiveVisible.value = false
    ElMessage.success('已读取谈判存档')
    await scrollToLatest()
  } catch (error: any) {
    if (error !== 'cancel') ElMessage.error(error?.message || '读取谈判存档失败')
  } finally {
    archiveLoading.value = false
  }
}

const resetNegotiation = async () => {
  if (!ensureProject()) return
  try {
    await ElMessageBox.confirm('确定清空当前项目的谈判会话吗？项目和底线配置会保留。', '重置谈判', {
      type: 'warning'
    })
    loading.value = true
    const res = await resetWorkbenchNegotiationApi(selectedProjectId.value!)
    summary.value = res.data || {}
    resetLocalRuntimeState()
    rebuildConversationFromSummary()
    ElMessage.success('已重置当前谈判')
  } catch (error: any) {
    if (error !== 'cancel') ElMessage.error(error?.message || '重置谈判失败')
  } finally {
    loading.value = false
  }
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

const buildVendorRunContext = (revision = false): VendorRunContext => {
  const previousPhase = phase.value
  return {
    revision,
    currentPhase: revision
      ? 'vendor_revision'
      : previousPhase === 'buyer_spoke'
        ? 'vendor_response'
        : 'vendor_analysis',
    buyerMessage: lastBuyerMessage.value?.content || '',
    previousVendorReply: lastVendorReply.value || '',
    roundNo: currentRound.value
  }
}

const scriptStylePayload = (candidate?: VendorScriptCandidate) =>
  candidate
    ? {
        id: candidate.id,
        title: candidate.title,
        tone: candidate.tone,
        style_prompt: candidate.style_prompt,
        tags: candidate.tags,
        must_not_commit: candidate.must_not_commit
      }
    : undefined

const buildVendorRunPayload = (
  context: VendorRunContext,
  candidate?: VendorScriptCandidate,
  library?: VendorScriptLibrary
) => {
  const scriptStyle = scriptStylePayload(candidate)
  return {
    phase: context.currentPhase,
    strict_config: true,
    user_instruction: userInstruction.value,
    vendor_agent_ids: selectedVendorAgentIds.value,
    query:
      context.currentPhase === 'vendor_analysis'
        ? `${currentProject.value?.project_name || ''} ${context.buyerMessage}`.trim()
        : `请针对甲方本轮反馈制定乙方回复。甲方最新反馈：${context.buyerMessage}。上一轮乙方回复：${context.previousVendorReply}`.trim(),
    latest_buyer_message: context.buyerMessage,
    previous_vendor_reply: context.previousVendorReply,
    round_no: context.roundNo,
    selected_script: candidate,
    script_style: scriptStyle,
    script_library: library,
    baseline: {
      project: currentProject.value,
      current_vendor_plan: vendorPlan.value,
      user_instruction: userInstruction.value,
      reply_draft: replyDraft.value,
      latest_buyer_message: context.buyerMessage,
      previous_vendor_reply: context.previousVendorReply,
      selected_script: candidate,
      script_style: scriptStyle,
      script_library: library
    },
    conversation: conversationPayload()
  }
}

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

const scrollAgentStreams = async (camp?: Camp) => {
  await nextTick()
  const target =
    camp === 'buyer' ? buyerWorkBoard.value : camp === 'vendor' ? agentStreamBoard.value : undefined
  target?.querySelectorAll<HTMLElement>('.agent-card > p').forEach((item) => {
    item.scrollTop = item.scrollHeight
  })
  if (target) target.scrollTop = target.scrollHeight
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
    if (panel.camp === 'buyer' || panel.camp === 'vendor') void scrollAgentStreams(panel.camp)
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
    void scrollAgentStreams('vendor')
    return
  }
  if (type === 'pressure') {
    buyerPlan.value = normalizeBuyerPlan(output)
    appendBuyerMessage(buyerPlan.value)
    void scrollAgentStreams('buyer')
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

const generateVendorScriptLibrary = async (context: VendorRunContext) => {
  scriptLibraryLoading.value = true
  selectedVendorScript.value = undefined
  try {
    const res = await generateVendorScriptLibraryApi(
      selectedProjectId.value!,
      buildVendorRunPayload(context)
    )
    vendorScriptLibrary.value = res.data
    if (!vendorScriptLibrary.value?.candidates?.length) {
      ElMessage.warning('未生成可用话术候选，请稍后重试')
    }
  } catch (error: any) {
    ElMessage.error(error?.message || '生成乙方话术库失败')
  } finally {
    scriptLibraryLoading.value = false
  }
}

const openVendorScriptLibrary = async (context: VendorRunContext) => {
  pendingVendorRun.value = context
  vendorScriptLibrary.value = undefined
  selectedVendorScript.value = undefined
  scriptLibraryVisible.value = true
  await generateVendorScriptLibrary(context)
}

const regenerateVendorScriptLibrary = async () => {
  if (!pendingVendorRun.value || scriptLibraryLoading.value) return
  await generateVendorScriptLibrary(pendingVendorRun.value)
}

const selectVendorScript = async (candidate: VendorScriptCandidate) => {
  if (!ensureProject() || !pendingVendorRun.value || !vendorScriptLibrary.value) return
  selectedVendorScript.value = candidate
  const context = pendingVendorRun.value
  const library = vendorScriptLibrary.value
  const style = scriptStylePayload(candidate)
  try {
    await addInterventionApi(selectedProjectId.value!, {
      intervention_type: 'vendor_script_selected',
      buyer_feedback: context.buyerMessage,
      selected_strategy: `${candidate.id}/${candidate.tone}`,
      edited_reply: candidate.content,
      baseline_changes_json: {
        phase: context.currentPhase,
        round_no: context.roundNo,
        script_library: library,
        selected_script: candidate,
        script_style: style,
        conversation: conversationPayload()
      }
    })
    scriptLibraryVisible.value = false
    await startVendorAnalysis(context, candidate, library)
  } catch (error: any) {
    ElMessage.error(error?.message || '保存话术选择失败')
  }
}

const startVendorAnalysis = async (
  context: VendorRunContext,
  candidate: VendorScriptCandidate,
  library: VendorScriptLibrary
) => {
  phase.value = 'vendor_analyzing'
  resetRuntimeTrace('assessment')
  try {
    await streamWorkbenchRunApi(
      selectedProjectId.value!,
      'assessment',
      buildVendorRunPayload(context, candidate, library),
      (event) => handleRuntimeEvent('assessment', event)
    )
  } catch (error: any) {
    phase.value = context.revision && vendorPlan.value ? 'vendor_review' : 'ready'
    ElMessage.error(error?.message || '乙方 Agent 分析失败')
  } finally {
    runningType.value = ''
  }
}

const runVendorAnalysis = async (revision = false) => {
  if (!ensureProject() || isRunning.value || scriptLibraryLoading.value) return
  if (!selectedVendorAgentIds.value.length) {
    ElMessage.warning('请至少选择一个乙方顾问 Agent')
    return
  }
  await openVendorScriptLibrary(buildVendorRunContext(revision))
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
  archives.value = []
  archiveName.value = ''
  archiveDesc.value = ''
  resetLocalRuntimeState()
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
        <button type="button" :disabled="isRunning || !selectedProjectId" @click="saveArchive"
          >存档</button
        >
        <button type="button" :disabled="isRunning || !selectedProjectId" @click="openArchiveDialog"
          >读档</button
        >
        <button
          type="button"
          class="danger-lite"
          :disabled="isRunning || !selectedProjectId"
          @click="resetNegotiation"
          >重置谈判</button
        >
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
        <div ref="buyerWorkBoard" class="buyer-work-body">
          <div
            v-for="message in buyerMessageList"
            :key="`buyer-work-${message.id}`"
            class="buyer-demand-card"
          >
            <span>{{ message.title }} · 第 {{ message.round }} 轮</span>
            <p>{{ message.content }}</p>
            <div class="tags">
              <span v-for="tag in message.tags" :key="tag">{{ tag }}</span>
            </div>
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
            </div>
          </div>
          <div v-if="buyerPlan" class="decision-card buyer">
            <div class="decision-title">
              <strong>甲方主 Agent 反馈</strong>
              <span>{{ buyerPlan.stance }}</span>
            </div>
            <p>{{ buyerPlan.message }}</p>
          </div>
          <div v-for="panel in buyerAgentPanelList" :key="panel.key" class="agent-card buyer">
            <div class="agent-card-head">
              <strong>{{ panel.agentName }}</strong>
              <span :class="{ primary: panel.isPrimary === 1 }">{{
                panel.isPrimary === 1 ? '主 Agent' : panel.advisorType || panel.nodeId || '子 Agent'
              }}</span>
            </div>
            <p>{{ panel.content || shortJson(panel.output) || '等待输出...' }}</p>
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
          <strong>乙方工作栏</strong>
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
          <div
            v-for="panel in vendorAgentPanelList"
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
          <div v-if="!vendorAgentPanelList.length && !vendorPlan" class="empty-state">
            点击“开始乙方分析”后，这里会展示子 Agent 分析流和主 Agent 拍板结果。
          </div>
        </div>
      </aside>

      <section class="approval-panel panel">
        <div class="panel-head">
          <strong>用户审批聊天区</strong>
          <span>你代表乙方决定是否发出</span>
        </div>
        <div class="approval-grid">
          <div class="approval-left">
            <label>调整要求</label>
            <textarea
              v-model="userInstruction"
              placeholder="例如：甲方是战略客户，语气柔和；但报价不能低于 120 万，90 天只承诺 MVP。"
            ></textarea>
            <div class="button-row">
              <button
                type="button"
                class="primary"
                :disabled="!canStartVendor"
                @click="runVendorAnalysis(false)"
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

    <ElDialog
      v-model="scriptLibraryVisible"
      title="乙方 Agent 话术库"
      width="860px"
      align-center
      :close-on-click-modal="!scriptLibraryLoading"
      :close-on-press-escape="!scriptLibraryLoading"
    >
      <div class="script-library" v-loading="scriptLibraryLoading">
        <div class="script-library-head">
          <div>
            <strong>先筛一条本轮沟通口径</strong>
            <span>选中的风格会驱动乙方子 Agent 和主 Agent 生成，不会直接作为最终回复发出。</span>
          </div>
          <button type="button" :disabled="scriptLibraryLoading" @click="regenerateVendorScriptLibrary">
            换一批
          </button>
        </div>

        <div class="script-card-list">
          <article
            v-for="candidate in vendorScriptLibrary?.candidates || []"
            :key="candidate.id"
            class="script-card"
            :class="{ selected: selectedVendorScript?.id === candidate.id }"
          >
            <div class="script-card-top">
              <div>
                <strong>{{ candidate.title }}</strong>
                <span>{{ candidate.tone }}</span>
              </div>
              <button
                type="button"
                class="primary"
                :disabled="scriptLibraryLoading || isRunning"
                @click="selectVendorScript(candidate)"
              >
                选用此风格
              </button>
            </div>
            <p>{{ candidate.content }}</p>
            <div class="script-meta">
              <span v-for="tag in candidate.tags" :key="`${candidate.id}-${tag}`">{{ tag }}</span>
            </div>
            <div class="script-detail">
              <label>风格指令</label>
              <span>{{ candidate.style_prompt }}</span>
            </div>
            <div class="script-detail">
              <label>不可承诺</label>
              <span>{{ candidate.must_not_commit?.join('；') || '暂无' }}</span>
            </div>
            <div class="script-note">
              <span>{{ candidate.fit_reason }}</span>
              <em>{{ candidate.risk_note }}</em>
            </div>
          </article>
          <div
            v-if="!scriptLibraryLoading && !(vendorScriptLibrary?.candidates || []).length"
            class="empty-state"
          >
            暂无可选话术，点击“换一批”重试。
          </div>
        </div>
      </div>
    </ElDialog>

    <ElDialog v-model="archiveVisible" title="谈判存档" width="760px" align-center>
      <div class="archive-dialog" v-loading="archiveLoading">
        <div class="archive-form">
          <input v-model="archiveName" placeholder="存档名称" />
          <input v-model="archiveDesc" placeholder="备注，可选" />
          <button type="button" class="primary" @click="saveArchive">保存当前</button>
        </div>
        <div class="archive-list">
          <article v-for="archive in archives" :key="archive.id" class="archive-item">
            <div>
              <strong>{{ archive.archive_name }}</strong>
              <p>{{ archive.archive_desc || '无备注' }}</p>
              <span>
                {{ formatArchiveTime(archive.create_datetime) }} ·
                {{ archive.project_stage || '-' }} · {{ archiveCountText(archive) }}
              </span>
            </div>
            <button type="button" @click="loadArchive(archive)">读取</button>
          </article>
          <div v-if="!archives.length" class="empty-state">暂无存档，先保存当前谈判现场。</div>
        </div>
      </div>
    </ElDialog>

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
  --bg: var(--dw-page-bg);
  --card: var(--dw-card-bg);
  --card-soft: rgba(var(--dw-star-blue-rgb), 0.68);
  --card-strong: rgba(var(--dw-star-blue-rgb), 0.82);
  --line: var(--dw-border);
  --text: var(--dw-text-main);
  --muted: var(--dw-text-muted);
  --blue: var(--dw-accent-blue);
  --blue-soft: rgba(var(--dw-cyber-cyan-rgb), 0.12);
  --green: var(--dw-success);
  --green-soft: rgba(var(--dw-neon-cyan-rgb), 0.12);
  --red: var(--dw-error);
  --red-soft: rgba(var(--dw-alert-red-rgb), 0.12);
  --orange: var(--dw-gold);
  --orange-soft: rgba(255, 196, 0, 0.12);
  --purple: var(--dw-purple);
  --purple-soft: rgba(var(--dw-electric-purple-rgb), 0.14);
  display: flex;
  flex-direction: column;
  flex: 1;
  height: 100vh;
  min-height: 0;
  overflow: hidden;
  background: var(--bg);
  color: var(--text);
  background:
    radial-gradient(ellipse 62% 48% at 50% 0%, rgba(var(--dw-electric-purple-rgb), 0.2), transparent 58%),
    radial-gradient(ellipse 42% 40% at 96% 100%, rgba(var(--dw-cyber-cyan-rgb), 0.1), transparent 60%),
    linear-gradient(160deg, var(--dw-space-purple) 0%, rgba(var(--dw-star-blue-rgb), 0.86) 52%, var(--dw-star-blue) 100%);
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
  background: radial-gradient(circle, rgba(var(--dw-electric-purple-rgb), 0.34) 0%, transparent 70%);
  filter: blur(60px);
}
.star-dust {
  position: fixed;
  inset: 0;
  pointer-events: none;
  z-index: 0;
  opacity: 0.48;
  background-image: radial-gradient(rgba(var(--dw-aurora-white-rgb), 0.15) 1px, transparent 1px);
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
  background: rgba(var(--dw-electric-purple-rgb), 0.12);
}
.ambient-b {
  width: 320px;
  height: 320px;
  bottom: -40px;
  right: 15%;
  background: rgba(0, 229, 255, 0.06);
  animation-delay: -4s;
}

* {
  box-sizing: border-box;
}

button {
  height: 30px;
  border: 1px solid var(--line);
  border-radius: 6px;
  background: var(--card-soft);
  color: var(--text);
  padding: 0 12px;
  font-size: 13px;
  cursor: pointer;
  transition: transform 0.18s ease, border-color 0.18s ease, background 0.18s ease,
    box-shadow 0.18s ease;
}

button:not(:disabled):hover {
  border-color: rgba(var(--dw-laser-pink-rgb), 0.44);
  background: rgba(var(--dw-electric-purple-rgb), 0.16);
  box-shadow: var(--dw-glow-purple-soft);
  transform: translateY(-1px);
}

button:disabled {
  cursor: not-allowed;
  opacity: 0.56;
}

button.primary {
  border-color: transparent;
  background: var(--dw-gradient-brand);
  color: #fff;
  box-shadow: var(--dw-glow-purple);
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

button.danger-lite {
  border-color: rgba(var(--dw-alert-red-rgb), 0.34);
  background: var(--red-soft);
  color: var(--red);
}

.workbench-header {
  flex: 0 0 54px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 7px 12px;
  border-bottom: 1px solid var(--line);
  background: rgba(var(--dw-star-blue-rgb), 0.78);
  box-shadow:
    inset 0 1px 0 rgba(var(--dw-aurora-white-rgb), 0.14),
    0 8px 24px rgba(23, 6, 52, 0.2);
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

.status-block {
  justify-content: flex-end;
  flex-wrap: nowrap;
}

.status-block button {
  flex: 0 0 auto;
}

.status-pill {
  display: inline-flex;
  align-items: center;
  min-height: 24px;
  border-radius: var(--dw-radius-sm);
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
  background: var(--card-soft);
  color: var(--muted);
}

.config-bar {
  flex: 0 0 58px;
  display: grid;
  grid-template-columns: minmax(0, 1.1fr) repeat(3, minmax(0, 1fr)) auto;
  gap: 8px;
  align-items: center;
  padding: 6px 10px;
  border-bottom: 1px solid var(--line);
  background: rgba(var(--dw-star-blue-rgb), 0.72);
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
  background: rgba(var(--dw-star-blue-rgb), 0.62);
}

.health-card {
  display: flex;
  align-items: center;
  gap: 8px;
  height: 24px;
  border: 1px solid rgba(var(--dw-neon-cyan-rgb), 0.34);
  border-radius: 6px;
  background: var(--green-soft);
  padding: 0 10px;
  color: var(--dw-neon-cyan);
  font-size: 12px;
}

.health-card.danger {
  border-color: rgba(var(--dw-alert-red-rgb), 0.34);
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
  grid-template-columns: minmax(0, 280px) minmax(0, 1fr) minmax(0, 340px);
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
  box-shadow: var(--dw-shadow-card);
  backdrop-filter: var(--dw-glass-blur);
  transition: border-color 0.2s ease, box-shadow 0.2s ease, transform 0.2s ease;
}

.panel:hover {
  border-color: var(--dw-border-strong);
  box-shadow:
    inset 0 1px 0 rgba(var(--dw-aurora-white-rgb), 0.14),
    0 16px 38px rgba(23, 6, 52, 0.26),
    0 0 20px rgba(var(--dw-laser-pink-rgb), 0.16);
}

.panel-head {
  height: 40px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  border-bottom: 1px solid var(--line);
  padding: 0 10px;
}

.panel-head strong {
  font-size: 14px;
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

.conversation-list,
.agent-list,
.trace-list {
  height: calc(100% - 40px);
  overflow: auto;
  padding: 10px;
}

.buyer-work-body {
  height: calc(100% - 40px);
  overflow: auto;
  padding: 10px;
}

.buyer-demand-card {
  border: 1px solid rgba(var(--dw-alert-red-rgb), 0.34);
  border-left: 5px solid var(--red);
  border-radius: 8px;
  background: rgba(var(--dw-alert-red-rgb), 0.08);
  padding: 12px;
  margin-bottom: 10px;
}

.buyer-demand-card span,
.buyer-work-item label {
  display: block;
  color: var(--muted);
  font-size: 12px;
  font-weight: 800;
}

.buyer-demand-card p {
  margin: 8px 0 0;
  color: var(--dw-text-sub);
  font-size: 13px;
  line-height: 1.6;
  white-space: pre-wrap;
}

.buyer-work-item {
  border: 1px solid var(--line);
  border-radius: 8px;
  background: var(--card-soft);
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
  background: var(--card-soft);
  padding: 10px;
  margin-bottom: 8px;
}

.buyer-angle-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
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
  border-radius: var(--dw-radius-sm);
  background: rgba(var(--dw-aurora-white-rgb), 0.08);
}

.buyer-angle-bar i {
  display: block;
  height: 100%;
  border-radius: var(--dw-radius-sm);
  background: linear-gradient(90deg, var(--red), var(--orange));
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
      rgba(var(--dw-alert-red-rgb), 0.055) 0 49.8%,
      rgba(var(--dw-cyber-cyan-rgb), 0.075) 49.8% 100%
    ),
    rgba(var(--dw-star-blue-rgb), 0.7);
}

.message-card {
  width: min(72%, 620px);
  margin-bottom: 14px;
  border: 1px solid var(--line);
  border-radius: 8px;
  background: var(--card-strong);
  padding: 13px;
}

.message-card.buyer {
  margin-right: auto;
  border-color: rgba(var(--dw-alert-red-rgb), 0.34);
  border-left: 5px solid var(--red);
}

.message-card.vendor {
  margin-left: auto;
  border-color: rgba(var(--dw-cyber-cyan-rgb), 0.42);
  border-left: 5px solid var(--blue);
}

.message-meta {
  display: flex;
  align-items: center;
  gap: 9px;
  margin-bottom: 8px;
}

.message-meta .avatar {
  width: 30px;
  height: 30px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border-radius: 6px;
  background: var(--blue-soft);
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
  color: var(--dw-text-sub);
  font-size: 13px;
  line-height: 1.65;
  white-space: pre-wrap;
  word-break: break-word;
}

.tags {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-top: 10px;
}

.tags span {
  border-radius: var(--dw-radius-sm);
  background: var(--card-soft);
  color: var(--muted);
  padding: 4px 8px;
  font-size: 11px;
  font-weight: 600;
  border: 1px solid var(--line);
  background: rgba(var(--dw-electric-purple-rgb), 0.08);
  color: var(--muted);
}

.decision-card,
.agent-card {
  margin-bottom: 8px;
  border: 1px solid var(--line);
  border-radius: 8px;
  background: var(--card-strong);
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
  background: rgba(var(--dw-space-purple-rgb), 0.62);
  padding: 8px;
  font-size: 12px;
  line-height: 1.55;
}

.decision-card.vendor {
  border-color: rgba(var(--dw-cyber-cyan-rgb), 0.42);
  background: rgba(var(--dw-cyber-cyan-rgb), 0.08);
}

.decision-card.buyer {
  border-color: rgba(var(--dw-alert-red-rgb), 0.34);
  background: rgba(var(--dw-alert-red-rgb), 0.08);
}

.decision-title,
.agent-card-head {
  flex: 0 0 auto;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 6px;
}

.decision-title span,
.agent-card-head span {
  border-radius: var(--dw-radius-sm);
  background: var(--card-soft);
  color: var(--muted);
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
  color: var(--dw-text-sub);
  font-size: 12px;
  line-height: 1.75;
  p {
    margin: 0 0 12px;
    &:last-child {
      margin-bottom: 0;
    }
  }
}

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
  border: 1px solid var(--line);
  border-radius: 8px;
  outline: none;
  padding: 10px;
  color: var(--text);
  background: rgba(var(--dw-star-blue-rgb), 0.72);
  font: inherit;
  font-size: 13px;
  line-height: 1.55;
}

textarea:focus {
  border-color: var(--blue);
  box-shadow: 0 0 0 3px rgba(var(--dw-cyber-cyan-rgb), 0.14);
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
  border-bottom: 1px solid var(--dw-divider);
  padding: 8px 0;
  font-size: 12px;
}

.trace-item strong {
  color: var(--dw-text-sub);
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
  background: rgba(var(--dw-star-blue-rgb), 0.62);
  color: var(--muted);
  font-size: 13px;
  text-align: center;
  padding: 16px;
}

:global(.script-library-dialog.el-dialog),
:global(.script-library-dialog .el-dialog) {
  border: 1px solid rgba(var(--dw-electric-purple-rgb), 0.34);
  background: rgba(11, 6, 32, 0.96);
  box-shadow:
    0 0 0 1px rgba(var(--dw-aurora-white-rgb), 0.08),
    0 24px 70px rgba(0, 0, 0, 0.44),
    0 0 34px rgba(var(--dw-electric-purple-rgb), 0.28);
}

:global(.script-library-dialog .el-dialog__title),
:global(.script-library-dialog.el-dialog .el-dialog__title) {
  color: var(--dw-aurora-white);
  font-weight: 900;
}

:global(.script-library-dialog .el-dialog__body),
:global(.script-library-dialog.el-dialog .el-dialog__body) {
  padding-top: 8px;
}

.script-library {
  display: flex;
  flex-direction: column;
  gap: 12px;
  max-height: 72vh;
  min-height: 280px;
  color: var(--text);
}

.script-library-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
  border-bottom: 1px solid rgba(var(--dw-electric-purple-rgb), 0.22);
  padding-bottom: 10px;
}

.script-library-head div {
  min-width: 0;
}

.script-library-head strong,
.script-library-head span {
  display: block;
}

.script-library-head strong {
  color: var(--dw-gold);
  font-size: 15px;
}

.script-library-head span {
  margin-top: 4px;
  color: var(--muted);
  font-size: 12px;
  line-height: 1.5;
}

.script-card-list {
  min-height: 0;
  overflow: auto;
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 10px;
  padding-right: 2px;
}

.script-card {
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 10px;
  border: 1px solid rgba(var(--dw-electric-purple-rgb), 0.28);
  border-radius: 8px;
  background:
    linear-gradient(180deg, rgba(var(--dw-electric-purple-rgb), 0.14), transparent 42%),
    rgba(var(--dw-star-blue-rgb), 0.72);
  padding: 12px;
  box-shadow: inset 0 1px 0 rgba(var(--dw-aurora-white-rgb), 0.1);
  transition: border-color 0.18s ease, box-shadow 0.18s ease, transform 0.18s ease;
}

.script-card:hover,
.script-card.selected {
  border-color: rgba(var(--dw-laser-pink-rgb), 0.5);
  box-shadow:
    inset 0 1px 0 rgba(var(--dw-aurora-white-rgb), 0.16),
    0 12px 30px rgba(0, 0, 0, 0.18),
    0 0 18px rgba(var(--dw-electric-purple-rgb), 0.2);
  transform: translateY(-1px);
}

.script-card-top {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 8px;
}

.script-card-top div {
  min-width: 0;
}

.script-card-top strong,
.script-card-top span {
  display: block;
  overflow-wrap: anywhere;
}

.script-card-top strong {
  color: var(--dw-aurora-white);
  font-size: 14px;
  line-height: 1.35;
}

.script-card-top span {
  margin-top: 3px;
  color: var(--dw-gold);
  font-size: 12px;
  font-weight: 800;
}

.script-card-top button {
  flex: 0 0 auto;
}

.script-card p {
  min-height: 96px;
  margin: 0;
  color: var(--dw-text-sub);
  font-size: 13px;
  line-height: 1.65;
  overflow-wrap: anywhere;
}

.script-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.script-meta span {
  border: 1px solid rgba(var(--dw-electric-purple-rgb), 0.34);
  border-radius: 6px;
  background: rgba(var(--dw-electric-purple-rgb), 0.12);
  padding: 3px 7px;
  color: var(--dw-text-sub);
  font-size: 12px;
  line-height: 1.2;
}

.script-detail {
  display: grid;
  gap: 4px;
}

.script-detail label {
  color: var(--muted);
  font-size: 12px;
  font-weight: 800;
}

.script-detail span {
  color: var(--dw-text-sub);
  font-size: 12px;
  line-height: 1.5;
  overflow-wrap: anywhere;
}

.script-note {
  display: grid;
  gap: 5px;
  border-top: 1px solid rgba(var(--dw-electric-purple-rgb), 0.18);
  padding-top: 8px;
  color: var(--muted);
  font-size: 12px;
  line-height: 1.5;
}

.script-note span,
.script-note em {
  overflow-wrap: anywhere;
}

.script-note em {
  color: var(--dw-gold);
  font-style: normal;
}

.archive-dialog {
  display: flex;
  flex-direction: column;
  gap: 12px;
  max-height: 68vh;
  min-height: 0;
}

.archive-form {
  display: grid;
  grid-template-columns: minmax(180px, 1fr) minmax(220px, 1.2fr) auto;
  gap: 8px;
}

.archive-form input {
  height: 32px;
  min-width: 0;
  border: 1px solid var(--dw-border);
  border-radius: 6px;
  outline: none;
  padding: 0 10px;
  color: var(--text);
  background: rgba(var(--dw-star-blue-rgb), 0.68);
  font-size: 13px;
}

.archive-form input:focus {
  border-color: var(--blue);
  box-shadow: 0 0 0 3px rgba(var(--dw-cyber-cyan-rgb), 0.1);
}

.archive-list {
  min-height: 180px;
  overflow: auto;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.archive-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  border: 1px solid var(--line);
  border-radius: 8px;
  background: rgba(var(--dw-star-blue-rgb), 0.72);
  padding: 10px;
}

.archive-item div {
  min-width: 0;
}

.archive-item strong,
.archive-item p,
.archive-item span {
  display: block;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.archive-item p {
  margin: 4px 0;
  color: var(--dw-text-sub);
  font-size: 12px;
}

.archive-item span {
  color: var(--muted);
  font-size: 12px;
}

.report-copy {
  color: var(--dw-text-sub);
  font-size: 13px;
  line-height: 1.7;
}

.report-copy p {
  margin: 0 0 12px;
  white-space: pre-wrap;
}

@media (max-width: 1180px) {
  .script-card-list {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 760px) {
  .script-library-head,
  .script-card-top {
    flex-direction: column;
  }

  .script-card-list {
    grid-template-columns: 1fr;
  }

  .script-card-top button,
  .script-library-head button {
    width: 100%;
  }
}
</style>
