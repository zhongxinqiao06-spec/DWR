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
const selectedWorkbenchModelParamId = ref<number | 'follow'>('follow')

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
const appliedVendorStrategy = ref<VendorScriptCandidate>()
const pendingVendorRun = ref<VendorRunContext>()
const scriptLibraryError = ref('')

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
const vendorStrategyRecommendations = computed<VendorScriptCandidate[]>(() => {
  const candidates = vendorScriptLibrary.value?.candidates || []
  if (candidates.length) return candidates
  const raw = vendorPlan.value?.raw || {}
  const selected = raw.selected_script || raw.script_style
  return selected?.id ? [selected as VendorScriptCandidate] : []
})
const primaryVendorAgent = computed(() => vendorAgents.value.find((item) => item.is_primary === 1))
const primaryBuyerAgent = computed(() => buyerAgents.value.find((item) => item.is_primary === 1))
const strategyPanelStatus = computed(() => {
  if (scriptLibraryLoading.value) return '策略生成中'
  if (isRunning.value) return 'Agent 协同中'
  if (vendorPlan.value) return '选择策略改写发言'
  if (vendorStrategyRecommendations.value.length) return '待选择策略'
  return '等待推荐'
})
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
      hint: '可以聊天式要求调整策略、底线或发言，也可以批准发送。',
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

const modelParams = computed(() => workflowOptions.value.modelParams || [])
const modelDeployments = computed(() => workflowOptions.value.modelDeployments || [])
const modelDeploymentMap = computed(() => {
  const map: Record<number, any> = {}
  modelDeployments.value.forEach((item: any) => {
    map[item.id] = item
  })
  return map
})
const workbenchModelOptions = computed(() =>
  modelParams.value
    .filter((item: any) => {
      const deployment = modelDeploymentMap.value[item.model_deployment_id]
      return (
        item.status === 1 &&
        deployment?.status === 1 &&
        deployment?.model_type === 'chat' &&
        deployment?.provider?.enabled !== 0
      )
    })
    .map((item: any) => {
      const deployment = modelDeploymentMap.value[item.model_deployment_id] || {}
      const provider = deployment.provider_name || deployment.provider_code || '未绑定供应商'
      const model = deployment.model_name || deployment.model_code || item.model_name || '未绑定模型'
      return {
        id: item.id,
        label: `${provider} / ${model}`,
        hint: `${item.config_name || item.model_name} · ${item.max_tokens || 2000} tokens · ${item.timeout_seconds || 60}s`,
        param: item,
        deployment
      }
    })
)
const selectedWorkbenchModelOption = computed(() =>
  selectedWorkbenchModelParamId.value !== 'follow'
    ? workbenchModelOptions.value.find((item) => item.id === selectedWorkbenchModelParamId.value)
    : undefined
)
const defaultWorkbenchModelLabel = computed(() =>
  primaryVendorAgent.value ? agentModelLabel(primaryVendorAgent.value) : '网关默认 deepseek-v4-pro'
)
const workbenchAssistantModelPayload = () => {
  const selected = selectedWorkbenchModelOption.value
  if (selected) {
    return {
      mode: 'explicit',
      model_param_id: selected.id,
      label: selected.label,
      hint: selected.hint,
      model_param: selected.param,
      model_deployment: selected.deployment
    }
  }
  return {
    mode: 'follow_vendor_primary',
    label: defaultWorkbenchModelLabel.value,
    hint: '未显式选择时，策略推荐跟随乙方主 Agent；再没有配置则走模型网关默认。'
  }
}

watch(workbenchModelOptions, (options) => {
  if (
    selectedWorkbenchModelParamId.value !== 'follow' &&
    !options.some((item) => item.id === selectedWorkbenchModelParamId.value)
  ) {
    selectedWorkbenchModelParamId.value = 'follow'
  }
})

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
  appliedVendorStrategy.value = undefined
  pendingVendorRun.value = undefined
  scriptLibraryError.value = ''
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

const strategyKey = (candidate?: VendorScriptCandidate) =>
  candidate ? `${candidate.id}/${candidate.tone || candidate.title}` : 'approved_by_user'

const buildVendorRunPayload = (
  context: VendorRunContext,
  candidate?: VendorScriptCandidate,
  library?: VendorScriptLibrary
) => {
  const scriptStyle = scriptStylePayload(candidate)
  const assistantModel = workbenchAssistantModelPayload()
  const assistantModelParamId =
    selectedWorkbenchModelParamId.value === 'follow' ? undefined : selectedWorkbenchModelParamId.value
  return {
    phase: context.currentPhase,
    strict_config: true,
    user_instruction: userInstruction.value,
    vendor_agent_ids: selectedVendorAgentIds.value,
    workbench_assistant_model_param_id: assistantModelParamId,
    assistant_model_param_id: assistantModelParamId,
    workbench_assistant_model: assistantModel,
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
      script_library: library,
      workbench_assistant_model_param_id: assistantModelParamId,
      workbench_assistant_model: assistantModel
    },
    conversation: conversationPayload()
  }
}

const fallbackVendorScriptLibrary = (
  context: VendorRunContext,
  reason = 'local_fallback'
): VendorScriptLibrary => {
  const projectName = currentProject.value?.project_name || '当前项目'
  const buyerMessage = context.buyerMessage || '甲方当前诉求'
  const instruction = userInstruction.value.trim()
  const candidates: VendorScriptCandidate[] = [
    {
      id: 'firm-cooperative',
      title: '守住底线，合作推进',
      tone: '稳健协商',
      style_prompt: `保持合作姿态，但每一个让步都要绑定范围、付款、验收或周期交换条件。${instruction ? `同时遵守乙方内部要求：${instruction}` : ''}`,
      content: `感谢贵方对${projectName}的反馈。我们愿意继续配合细化方案，但需要把报价、范围、交付节奏和验收口径同步确认，避免单方面扩展乙方交付风险。`,
      tags: ['守底线', '换条件', '稳健'],
      must_not_commit: ['不承诺无边界扩范围', '不承诺无条件降价', '不接受主观验收'],
      fit_reason: `适合回应“${buyerMessage.slice(0, 80)}”，在不激化关系的前提下稳住核心边界。`,
      risk_note: '语气偏稳，成交推进速度可能慢于强让步口径。'
    },
    {
      id: 'soft-space',
      title: '柔和让步，保留空间',
      tone: '柔和克制',
      style_prompt: `先承接甲方压力，再用选项式表达给出空间，避免一次性暴露最终底线。${instruction ? `同时遵守乙方内部要求：${instruction}` : ''}`,
      content:
        '我们理解贵方对预算和上线节奏的压力，也愿意把方案拆成更容易推进的组合。若需要调整价格或周期，建议同步确认一期范围、资源配合和付款节点。',
      tags: ['柔和', '留空间', '选项式'],
      must_not_commit: ['不暴露最终底价', '不直接承诺全范围压缩', '不承诺免费增加模块'],
      fit_reason: '适合战略客户或关系敏感场景，给销售保留二次谈判空间。',
      risk_note: '若甲方强势压价，可能需要后续补充更明确的红线。'
    },
    {
      id: 'clear-close',
      title: '条件清晰，快速收口',
      tone: '直接明确',
      style_prompt: `用清单化方式明确可接受条件、不可承诺点和下一步动作，减少反复拉扯。${instruction ? `同时遵守乙方内部要求：${instruction}` : ''}`,
      content:
        '为保证双方快速对齐，我们建议本轮直接确认三件事：一期范围冻结、付款与验收节点写入合同、新增或压缩项以变更方式评估。满足这些前提后，乙方可以继续推进报价优化。',
      tags: ['收口', '清单', '明确'],
      must_not_commit: ['不接受口头变更', '不接受尾款长期后置', '不承担无限责任'],
      fit_reason: '适合多轮拉扯后需要推动决策、锁定交换条件的阶段。',
      risk_note: '语气更硬，需避免在战略客户场景中过早压缩谈判弹性。'
    }
  ]
  return {
    library_id: `local-script-library-${Date.now()}`,
    generated_by: reason,
    candidates,
    context_summary: {
      project_name: projectName,
      phase: context.currentPhase,
      round_no: context.roundNo,
      latest_buyer_message: context.buyerMessage,
      previous_vendor_reply: context.previousVendorReply,
      workbench_assistant_model: workbenchAssistantModelPayload(),
      candidate_count: candidates.length
    }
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

const compactText = (value: any) => {
  if (!value) return ''
  if (typeof value === 'string') return value
  if (Array.isArray(value)) return value.map((item) => compactText(item)).filter(Boolean).join('；')
  if (typeof value === 'object') {
    return (
      value.level ||
      value.decision ||
      value.reason ||
      value.risk ||
      value.suggestion ||
      value.profile_role ||
      shortJson(value)
    )
  }
  return String(value)
}

const agentStructuredRows = (panel: AgentPanel) => {
  const wrapped = panel.output || {}
  const output = wrapped.output || wrapped
  const assessment = output.assessment || output[output.advisor_type] || output.primary_decision
  const rows = [
    {
      label: '角色',
      value: output.advisor_type || wrapped.advisor_type || panel.advisorType || panel.nodeId || 'Agent'
    },
    {
      label: '结论',
      value: compactText(assessment || output.primary_action || output.buyer_action || output.decision)
    },
    {
      label: '证据',
      value: `${output.evidence_count ?? output.rag_hits?.length ?? 0} 条`
    },
    {
      label: 'Schema',
      value: output.schema_validation?.skipped
        ? '未绑定'
        : output.schema_validation?.valid === false
          ? '需修正'
          : '已通过'
    },
    {
      label: '画像',
      value:
        output.config_context_summary?.role_name ||
        output.role_profile?.role_name ||
        output.config_context_summary?.camp_profile_name ||
        '默认'
    }
  ]
  return rows.filter((item) => item.value)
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
  scriptLibraryError.value = ''
  try {
    const res = await generateVendorScriptLibraryApi(
      selectedProjectId.value!,
      buildVendorRunPayload(context)
    )
    vendorScriptLibrary.value = res.data
    if (!vendorScriptLibrary.value?.candidates?.length) {
      scriptLibraryError.value = '接口未返回可用候选，已切换为本地兜底策略。'
      vendorScriptLibrary.value = fallbackVendorScriptLibrary(context, 'empty_api_fallback')
    }
  } catch (error: any) {
    scriptLibraryError.value = error?.message
      ? `接口生成失败：${error.message}。已切换为本地兜底策略。`
      : '接口生成失败，已切换为本地兜底策略。'
    vendorScriptLibrary.value = fallbackVendorScriptLibrary(context, 'api_error_fallback')
  } finally {
    scriptLibraryLoading.value = false
  }
}

const openVendorScriptLibrary = async (context: VendorRunContext) => {
  pendingVendorRun.value = context
  vendorScriptLibrary.value = undefined
  selectedVendorScript.value = undefined
  appliedVendorStrategy.value = undefined
  scriptLibraryError.value = ''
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
  const assistantModel = workbenchAssistantModelPayload()
  try {
    await addInterventionApi(selectedProjectId.value!, {
      intervention_type: 'vendor_script_selected',
      buyer_feedback: context.buyerMessage,
      selected_strategy: strategyKey(candidate),
      edited_reply: candidate.content,
      baseline_changes_json: {
        phase: context.currentPhase,
        round_no: context.roundNo,
        script_library: library,
        selected_script: candidate,
        script_style: style,
        workbench_assistant_model_param_id:
          selectedWorkbenchModelParamId.value === 'follow' ? undefined : selectedWorkbenchModelParamId.value,
        workbench_assistant_model: assistantModel,
        conversation: conversationPayload()
      }
    })
    await startVendorAnalysis(context, candidate, library)
  } catch (error: any) {
    ElMessage.error(error?.message || '保存策略选择失败')
  }
}

const buildStrategyReplyDraft = (candidate: VendorScriptCandidate) => {
  const plan = vendorPlan.value
  const base = candidate.content?.trim() || replyDraft.value.trim() || plan?.recommendedReply || ''
  const bottomLines = plainList(plan?.bottomLines, []).slice(0, 3)
  const concessionPath = plainList(plan?.concessionPath, []).slice(0, 2)
  const mustNotCommit = plainList(candidate.must_not_commit, []).slice(0, 4)
  const sections = [
    base,
    bottomLines.length ? `本轮乙方底线保持不变：${bottomLines.join('；')}。` : '',
    concessionPath.length ? `可谈空间建议绑定交换条件：${concessionPath.join('；')}。` : '',
    mustNotCommit.length ? `本轮不承诺：${mustNotCommit.join('；')}。` : ''
  ]
  return sections.filter(Boolean).join('\n\n')
}

const applyVendorStrategyToDraft = async (candidate: VendorScriptCandidate) => {
  if (!ensureProject()) return
  if (!vendorPlan.value) {
    await selectVendorScript(candidate)
    return
  }
  const editedReply = buildStrategyReplyDraft(candidate)
  const style = scriptStylePayload(candidate)
  appliedVendorStrategy.value = candidate
  replyDraft.value = editedReply
  vendorPlan.value = {
    ...vendorPlan.value,
    recommendedReply: editedReply,
    raw: {
      ...(vendorPlan.value.raw || {}),
      recommended_reply: editedReply,
      applied_strategy: candidate,
      applied_strategy_style: style
    }
  }
  try {
    await addInterventionApi(selectedProjectId.value!, {
      intervention_type: 'vendor_strategy_applied',
      buyer_feedback: lastBuyerMessage.value?.content,
      selected_strategy: strategyKey(candidate),
      edited_reply: editedReply,
      baseline_changes_json: {
        selected_strategy: strategyKey(candidate),
        applied_strategy: candidate,
        applied_strategy_style: style,
        selected_script: selectedVendorScript.value,
        script_library: vendorScriptLibrary.value,
        current_vendor_plan: vendorPlan.value,
        conversation: conversationPayload()
      }
    })
    ElMessage.success('已按所选策略改写乙方发言草稿')
  } catch (error: any) {
    ElMessage.error(error?.message || '保存策略应用失败')
  }
}

const handleStrategyRecommendation = async (candidate: VendorScriptCandidate) => {
  if (vendorPlan.value && !isRunning.value) {
    await applyVendorStrategyToDraft(candidate)
    return
  }
  if (!selectedVendorScript.value && !isRunning.value) {
    await selectVendorScript(candidate)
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
    ElMessage.warning('请先输入要调整的策略、底线或发言要求')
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
  const finalStrategy = appliedVendorStrategy.value || selectedVendorScript.value
  const finalStrategyKey = strategyKey(finalStrategy)
  try {
    await addInterventionApi(selectedProjectId.value!, {
      intervention_type: 'vendor_reply_approved',
      buyer_feedback: lastBuyerMessage.value?.content,
      selected_strategy: finalStrategyKey,
      edited_reply: text,
      baseline_changes_json: {
        user_instruction: userInstruction.value,
        vendor_plan: vendorPlan.value,
        selected_script: selectedVendorScript.value,
        applied_strategy: appliedVendorStrategy.value,
        final_strategy: finalStrategy
      }
    })
    await addRoundApi(selectedProjectId.value!, {
      pressure_type: buyerPlan.value?.pressureTypes?.[0] || 'initial_demand',
      buyer_action: lastBuyerMessage.value?.content,
      advisor_suggestion_json: vendorPlan.value?.raw || vendorPlan.value,
      user_strategy: finalStrategyKey,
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
      tags: ['用户批准', finalStrategy?.title || '正式发出'],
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
            <div v-if="panel.status === 'done' && panel.output" class="agent-structured">
              <div
                v-for="row in agentStructuredRows(panel)"
                :key="`${panel.key}-${row.label}`"
                class="structured-row"
              >
                <label>{{ row.label }}</label>
                <span>{{ row.value }}</span>
              </div>
            </div>
            <p v-else-if="panel.content">{{ panel.content }}</p>
            <p v-else>等待输出...</p>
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
          <span>{{
            scriptLibraryLoading
              ? '策略生成中'
              : vendorScriptLibrary && !selectedVendorScript && !isRunning
                ? '待选择策略'
                : isRunning
                  ? '实时运行中'
                  : vendorPlan
                    ? '结构化结果'
                    : '等待下一步'
          }}</span>
        </div>
        <div ref="agentStreamBoard" class="agent-list">
          <div
            v-if="scriptLibraryLoading || (vendorScriptLibrary && !selectedVendorScript && !isRunning)"
            class="script-library inline"
            v-loading="scriptLibraryLoading"
          >
            <div class="script-library-head">
              <div>
                <strong>乙方 Agent 策略推荐</strong>
                <span>先选一条本轮沟通策略，再驱动乙方多 Agent 生成。</span>
              </div>
              <button
                type="button"
                :disabled="scriptLibraryLoading"
                @click="regenerateVendorScriptLibrary"
              >
                换一批策略
              </button>
            </div>
            <div v-if="scriptLibraryError" class="script-warning">{{ scriptLibraryError }}</div>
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
                    选策略并分析
                  </button>
                </div>
                <p>{{ candidate.content }}</p>
                <div class="script-meta">
                  <span v-for="tag in candidate.tags" :key="`${candidate.id}-${tag}`">{{ tag }}</span>
                </div>
                <div class="script-detail">
                  <label>策略指令</label>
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
                暂无可选策略，点击“换一批策略”重试。
              </div>
            </div>
          </div>

          <div v-if="selectedVendorScript && (isRunning || vendorAgentPanelList.length)" class="selected-script-card">
            <span>已选策略</span>
            <strong>{{ selectedVendorScript.title }} / {{ selectedVendorScript.tone }}</strong>
            <p>{{ selectedVendorScript.style_prompt }}</p>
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
            <div v-if="panel.status === 'done' && panel.output" class="agent-structured">
              <div
                v-for="row in agentStructuredRows(panel)"
                :key="`${panel.key}-${row.label}`"
                class="structured-row"
              >
                <label>{{ row.label }}</label>
                <span>{{ row.value }}</span>
              </div>
            </div>
            <p v-else-if="panel.content">{{ panel.content }}</p>
            <p v-else>等待输出...</p>
          </div>

          <div v-if="vendorPlan" class="vendor-structured-result">
            <div class="decision-card vendor">
              <div class="decision-title">
                <strong>乙方主 Agent 清单</strong>
                <span>待用户批准</span>
              </div>
              <ul>
                <li v-for="item in vendorPlan.checklist" :key="item">{{ item }}</li>
              </ul>
            </div>
            <div class="structured-section">
              <strong>底线</strong>
              <span v-for="item in vendorPlan.bottomLines" :key="item">{{ item }}</span>
            </div>
            <div class="structured-section">
              <strong>让步路径</strong>
              <span v-for="item in vendorPlan.concessionPath" :key="item">{{ item }}</span>
            </div>
            <div class="structured-section danger">
              <strong>风险红线</strong>
              <span v-for="item in vendorPlan.riskRedlines" :key="item">{{ item }}</span>
            </div>
            <div class="structured-section reply">
              <strong>对外回复草稿</strong>
              <p>{{ vendorPlan.recommendedReply }}</p>
            </div>
          </div>
          <div
            v-if="
              !scriptLibraryLoading &&
              !vendorScriptLibrary &&
              !vendorAgentPanelList.length &&
              !vendorPlan
            "
            class="empty-state"
          >
            点击“开始乙方分析”后，这里会先展示策略推荐，再展示多 Agent 输出和结构化结果。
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
              <div class="aux-model-picker">
                <span>辅助模型</span>
                <ElSelect
                  v-model="selectedWorkbenchModelParamId"
                  size="small"
                  filterable
                  :disabled="isRunning || scriptLibraryLoading"
                  placeholder="跟随乙方主 Agent"
                >
                  <ElOption
                    :label="`跟随乙方主 Agent · ${defaultWorkbenchModelLabel}`"
                    value="follow"
                  >
                    <div class="aux-model-option">
                      <strong>跟随乙方主 Agent</strong>
                      <em>{{ defaultWorkbenchModelLabel }}</em>
                    </div>
                  </ElOption>
                  <ElOption
                    v-for="option in workbenchModelOptions"
                    :key="option.id"
                    :label="option.label"
                    :value="option.id"
                  >
                    <div class="aux-model-option">
                      <strong>{{ option.label }}</strong>
                      <em>{{ option.hint }}</em>
                    </div>
                  </ElOption>
                </ElSelect>
              </div>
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

      <section class="trace-panel strategy-panel panel">
        <div class="panel-head">
          <strong>策略推荐</strong>
          <span>{{ strategyPanelStatus }}</span>
        </div>
        <div class="trace-list strategy-list">
          <article
            v-for="candidate in vendorStrategyRecommendations"
            :key="`strategy-${candidate.id}`"
            class="script-card strategy-card"
            :class="{
              selected: selectedVendorScript?.id === candidate.id,
              applied: appliedVendorStrategy?.id === candidate.id
            }"
          >
            <div class="script-card-top">
              <div>
                <strong>{{ candidate.title }}</strong>
                <span>{{ candidate.tone }}</span>
              </div>
              <button
                type="button"
                class="primary"
                :disabled="isRunning || scriptLibraryLoading || Boolean(selectedVendorScript && !vendorPlan)"
                @click="handleStrategyRecommendation(candidate)"
              >
                {{ vendorPlan ? '应用到发言' : selectedVendorScript?.id === candidate.id ? '已选' : '选用并分析' }}
              </button>
            </div>
            <p>{{ candidate.fit_reason || candidate.content }}</p>
            <div class="script-meta">
              <span v-for="tag in candidate.tags" :key="`strategy-${candidate.id}-${tag}`">{{ tag }}</span>
            </div>
            <div class="script-detail">
              <label>不可承诺</label>
              <span>{{ candidate.must_not_commit?.join('；') || '暂无' }}</span>
            </div>
          </article>
          <div v-if="appliedVendorStrategy && vendorPlan" class="strategy-applied-note">
            已按「{{ appliedVendorStrategy.title }}」改写右侧乙方发言草稿，仍可继续手动编辑后批准发出。
          </div>
          <div v-if="!vendorStrategyRecommendations.length" class="empty-state">
            点击“开始乙方分析”后生成本轮策略推荐。
          </div>
        </div>
      </section>
    </main>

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
  --card: rgba(13, 8, 38, 0.78);
  --card-soft: rgba(44, 22, 88, 0.5);
  --card-strong: rgba(18, 10, 50, 0.88);
  --line: rgba(var(--dw-electric-purple-rgb), 0.32);
  --line-hot: rgba(var(--dw-laser-pink-rgb), 0.72);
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
  --neon-border: 0 0 0 1px rgba(var(--dw-laser-pink-rgb), 0.36), 0 0 18px rgba(var(--dw-electric-purple-rgb), 0.38), inset 0 1px 0 rgba(var(--dw-aurora-white-rgb), 0.12);
  --neon-border-strong: 0 0 0 1px rgba(var(--dw-laser-pink-rgb), 0.78), 0 0 28px rgba(var(--dw-electric-purple-rgb), 0.5), inset 0 1px 0 rgba(var(--dw-aurora-white-rgb), 0.16);
  display: flex;
  flex-direction: column;
  flex: 1;
  height: 100vh;
  min-width: 0;
  min-height: 0;
  overflow: hidden;
  background: var(--bg);
  color: var(--text);
  background:
    linear-gradient(180deg, rgba(var(--dw-electric-purple-rgb), 0.2) 0%, transparent 28%),
    linear-gradient(160deg, #0d0627 0%, rgba(var(--dw-star-blue-rgb), 0.94) 48%, #070514 100%);
}
.bg-circuit {
  display: none;
}
.bg-vortex {
  display: none;
}
.star-dust {
  display: none;
}
.lens-flare {
  display: none;
}
.lens-flare--h {
  display: none;
}
.lens-flare--v {
  display: none;
}
.ambient {
  display: none;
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

.workbench-page :is(.workbench-header, .status-block, .config-bar, .health-row, .workbench-main, .panel, .panel-head, .conversation-list, .agent-list, .trace-list, .buyer-work-body, .approval-grid, .approval-left, .approval-right, .button-row, .agent-card, .message-card, .script-card, .decision-card, .structured-section, .archive-dialog, .archive-list) {
  min-width: 0;
}

.workbench-page :is(.workbench-main, .panel, .conversation-list, .agent-list, .trace-list, .buyer-work-body, .approval-grid, .approval-left, .approval-right, .agent-card, .agent-structured, .archive-dialog, .archive-list) {
  min-height: 0;
}

.conversation-list,
.agent-list,
.trace-list,
.buyer-work-body,
.agent-card > p,
.agent-structured,
.archive-list,
.script-card,
.script-card p,
textarea {
  scrollbar-width: thin;
  scrollbar-color: rgba(var(--dw-laser-pink-rgb), 0.62) rgba(var(--dw-space-purple-rgb), 0.36);
  scrollbar-gutter: stable;
  overscroll-behavior: contain;
}

.conversation-list::-webkit-scrollbar,
.agent-list::-webkit-scrollbar,
.trace-list::-webkit-scrollbar,
.buyer-work-body::-webkit-scrollbar,
.agent-card > p::-webkit-scrollbar,
.agent-structured::-webkit-scrollbar,
.archive-list::-webkit-scrollbar,
.script-card::-webkit-scrollbar,
.script-card p::-webkit-scrollbar,
textarea::-webkit-scrollbar {
  width: 8px;
  height: 8px;
}

.conversation-list::-webkit-scrollbar-track,
.agent-list::-webkit-scrollbar-track,
.trace-list::-webkit-scrollbar-track,
.buyer-work-body::-webkit-scrollbar-track,
.agent-card > p::-webkit-scrollbar-track,
.agent-structured::-webkit-scrollbar-track,
.archive-list::-webkit-scrollbar-track,
.script-card::-webkit-scrollbar-track,
.script-card p::-webkit-scrollbar-track,
textarea::-webkit-scrollbar-track {
  background: rgba(var(--dw-space-purple-rgb), 0.34);
  border-radius: 999px;
}

.conversation-list::-webkit-scrollbar-thumb,
.agent-list::-webkit-scrollbar-thumb,
.trace-list::-webkit-scrollbar-thumb,
.buyer-work-body::-webkit-scrollbar-thumb,
.agent-card > p::-webkit-scrollbar-thumb,
.agent-structured::-webkit-scrollbar-thumb,
.archive-list::-webkit-scrollbar-thumb,
.script-card::-webkit-scrollbar-thumb,
.script-card p::-webkit-scrollbar-thumb,
textarea::-webkit-scrollbar-thumb {
  border: 2px solid rgba(var(--dw-space-purple-rgb), 0.34);
  border-radius: 999px;
  background: linear-gradient(180deg, rgba(var(--dw-laser-pink-rgb), 0.82), rgba(var(--dw-electric-purple-rgb), 0.72));
}

button {
  height: 32px;
  border: 1px solid rgba(var(--dw-electric-purple-rgb), 0.4);
  border-radius: 999px;
  background: rgba(var(--dw-space-purple-rgb), 0.58);
  color: var(--text);
  padding: 0 14px;
  font-size: 13px;
  font-weight: 800;
  white-space: nowrap;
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
  border-color: rgba(var(--dw-laser-pink-rgb), 0.68);
  background:
    linear-gradient(180deg, rgba(var(--dw-aurora-white-rgb), 0.18), transparent 44%),
    var(--dw-gradient-brand);
  color: #fff;
  box-shadow: 0 0 16px rgba(var(--dw-laser-pink-rgb), 0.48), inset 0 1px 0 rgba(var(--dw-aurora-white-rgb), 0.2);
}

button.green {
  border-color: rgba(255, 196, 0, 0.78);
  background: linear-gradient(180deg, #ffd95a, #c98518);
  color: #241200;
  box-shadow: 0 0 16px rgba(255, 196, 0, 0.34);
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
  position: relative;
  z-index: 1;
  flex: 0 0 68px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding: 10px 18px 8px;
  border-bottom: 1px solid rgba(var(--dw-electric-purple-rgb), 0.2);
  background: linear-gradient(180deg, rgba(17, 7, 46, 0.98), rgba(13, 6, 31, 0.84));
  box-shadow: 0 12px 34px rgba(0, 0, 0, 0.24);
}

.title-block {
  position: relative;
  display: grid;
  grid-template-columns: 46px minmax(0, 1fr);
  grid-template-rows: auto auto auto;
  column-gap: 12px;
  align-items: center;
  min-width: 0;
}

.title-block::before {
  content: 'DW';
  grid-row: 1 / span 3;
  width: 42px;
  height: 42px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border: 1px solid rgba(var(--dw-laser-pink-rgb), 0.6);
  border-radius: 14px;
  background:
    linear-gradient(180deg, rgba(var(--dw-aurora-white-rgb), 0.18), transparent 45%),
    linear-gradient(135deg, rgba(var(--dw-laser-pink-rgb), 0.88), rgba(var(--dw-electric-purple-rgb), 0.58));
  box-shadow: 0 0 22px rgba(var(--dw-laser-pink-rgb), 0.5);
  color: #fff;
  font-size: 14px;
  font-weight: 950;
}

.eyebrow {
  grid-column: 2;
  color: rgba(var(--dw-aurora-white-rgb), 0.56);
  font-size: 11px;
  font-weight: 800;
}

h1 {
  grid-column: 2;
  margin: 1px 0 2px;
  font-size: 19px;
  line-height: 1.2;
  letter-spacing: 0;
}

.title-block p {
  grid-column: 2;
  margin: 0;
  color: var(--muted);
  font-size: 12px;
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
  overflow: hidden;
}

.status-block button {
  flex: 0 0 auto;
}

.status-pill {
  display: inline-flex;
  align-items: center;
  min-height: 28px;
  border: 1px solid rgba(var(--dw-electric-purple-rgb), 0.42);
  border-radius: 999px;
  padding: 0 12px;
  background: rgba(var(--dw-space-purple-rgb), 0.56);
  color: var(--dw-text-sub);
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
  position: relative;
  z-index: 1;
  flex: 0 0 54px;
  display: grid;
  grid-template-columns: minmax(180px, 1.05fr) repeat(3, minmax(150px, 0.95fr)) auto;
  gap: 8px;
  align-items: center;
  padding: 6px 16px;
  border-bottom: 1px solid rgba(var(--dw-electric-purple-rgb), 0.18);
  background: rgba(11, 5, 28, 0.68);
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
  height: 28px;
  min-height: 28px;
  border: 1px solid rgba(var(--dw-electric-purple-rgb), 0.34);
  border-radius: 999px;
  overflow: hidden;
  align-items: center;
  background: rgba(var(--dw-space-purple-rgb), 0.5);
  box-shadow: none;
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
  position: relative;
  z-index: 1;
  flex: 0 0 34px;
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 3px 16px 6px;
  border-bottom: 1px solid rgba(var(--dw-electric-purple-rgb), 0.18);
  background: rgba(8, 4, 22, 0.76);
}

.health-card {
  display: flex;
  align-items: center;
  gap: 8px;
  height: 26px;
  max-width: 210px;
  border: 1px solid rgba(var(--dw-electric-purple-rgb), 0.36);
  border-radius: 999px;
  background: rgba(var(--dw-space-purple-rgb), 0.54);
  padding: 0 11px;
  color: var(--dw-neon-cyan);
  font-size: 12px;
  white-space: nowrap;
  overflow: hidden;
}

.health-card.danger {
  border-color: rgba(var(--dw-alert-red-rgb), 0.34);
  background: var(--red-soft);
  color: var(--red);
}

.phase-hint {
  flex: 1;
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
  grid-template-columns: minmax(250px, 0.76fr) minmax(460px, 1.9fr) minmax(300px, 0.96fr);
  grid-template-rows: minmax(320px, 1fr) 224px;
  gap: 12px;
  padding: 12px 16px 16px;
  overflow: hidden;
}

.panel {
  position: relative;
  min-height: 0;
  overflow: hidden;
  border: 1px solid rgba(var(--dw-laser-pink-rgb), 0.42);
  border-radius: 18px;
  background:
    linear-gradient(180deg, rgba(var(--dw-electric-purple-rgb), 0.12), transparent 30%),
    rgba(10, 5, 30, 0.84);
  box-shadow: var(--neon-border);
  backdrop-filter: var(--dw-glass-blur);
  transition: border-color 0.2s ease, box-shadow 0.2s ease, transform 0.2s ease;
}

.panel::before {
  content: '';
  position: absolute;
  inset: 0;
  pointer-events: none;
  border-radius: inherit;
  background: linear-gradient(180deg, rgba(var(--dw-aurora-white-rgb), 0.08), transparent 26%);
}

.panel:hover {
  border-color: var(--line-hot);
  box-shadow: var(--neon-border-strong);
}

.panel-head {
  position: relative;
  z-index: 1;
  height: 48px;
  min-height: 48px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  border-bottom: 1px solid rgba(var(--dw-electric-purple-rgb), 0.24);
  padding: 0 16px;
}

.panel-head strong {
  color: var(--dw-aurora-white);
  font-size: 15px;
  font-weight: 900;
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
  position: relative;
  z-index: 1;
  height: calc(100% - 48px);
  overflow: auto;
  padding: 14px 16px;
}

.buyer-work-body {
  position: relative;
  z-index: 1;
  height: calc(100% - 48px);
  overflow: auto;
  padding: 14px;
}

.buyer-demand-card {
  border: 1px solid rgba(var(--dw-laser-pink-rgb), 0.38);
  border-radius: 14px;
  background:
    linear-gradient(180deg, rgba(var(--dw-electric-purple-rgb), 0.16), transparent 56%),
    rgba(var(--dw-space-purple-rgb), 0.54);
  padding: 14px;
  margin-bottom: 12px;
  box-shadow: inset 0 1px 0 rgba(var(--dw-aurora-white-rgb), 0.1);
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
  border: 1px solid rgba(var(--dw-electric-purple-rgb), 0.24);
  border-radius: 12px;
  background: rgba(var(--dw-space-purple-rgb), 0.32);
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
  border: 1px solid rgba(var(--dw-electric-purple-rgb), 0.2);
  border-radius: 12px;
  background: rgba(var(--dw-space-purple-rgb), 0.24);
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
  color: var(--dw-gold);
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
  background: linear-gradient(90deg, rgba(var(--dw-laser-pink-rgb), 0.88), var(--orange));
  box-shadow: 0 0 12px rgba(var(--dw-laser-pink-rgb), 0.5);
}

.buyer-angle p {
  margin: 0;
  color: var(--muted);
  font-size: 12px;
  line-height: 1.5;
}

.conversation-list {
  background:
    linear-gradient(90deg, rgba(var(--dw-alert-red-rgb), 0.045) 0 49.8%, rgba(var(--dw-laser-pink-rgb), 0.08) 49.8% 50.2%, rgba(var(--dw-cyber-cyan-rgb), 0.06) 50.2% 100%),
    rgba(var(--dw-star-blue-rgb), 0.46);
}

.message-card {
  width: min(76%, 680px);
  margin-bottom: 16px;
  border: 1px solid rgba(var(--dw-electric-purple-rgb), 0.34);
  border-radius: 16px;
  background:
    linear-gradient(180deg, rgba(var(--dw-aurora-white-rgb), 0.05), transparent 34%),
    rgba(var(--dw-star-blue-rgb), 0.7);
  padding: 14px;
  box-shadow: inset 0 1px 0 rgba(var(--dw-aurora-white-rgb), 0.08);
}

.message-card.buyer {
  margin-right: auto;
  border-color: rgba(var(--dw-alert-red-rgb), 0.36);
  box-shadow: inset 4px 0 0 rgba(var(--dw-alert-red-rgb), 0.76), 0 0 18px rgba(var(--dw-alert-red-rgb), 0.1);
}

.message-card.vendor {
  margin-left: auto;
  border-color: rgba(var(--dw-laser-pink-rgb), 0.58);
  box-shadow: inset 4px 0 0 rgba(var(--dw-laser-pink-rgb), 0.8), 0 0 22px rgba(var(--dw-electric-purple-rgb), 0.28);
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
  border: 1px solid rgba(var(--dw-electric-purple-rgb), 0.42);
  border-radius: 50%;
  background: rgba(var(--dw-electric-purple-rgb), 0.18);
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
  border-radius: 999px;
  background: var(--card-soft);
  color: var(--muted);
  padding: 4px 9px;
  font-size: 11px;
  font-weight: 600;
  border: 1px solid rgba(var(--dw-electric-purple-rgb), 0.28);
  background: rgba(var(--dw-electric-purple-rgb), 0.12);
  color: var(--muted);
}

.decision-card,
.agent-card {
  margin-bottom: 10px;
  border: 1px solid rgba(var(--dw-electric-purple-rgb), 0.28);
  border-radius: 14px;
  background:
    linear-gradient(180deg, rgba(var(--dw-aurora-white-rgb), 0.04), transparent 36%),
    rgba(var(--dw-space-purple-rgb), 0.44);
  padding: 11px;
}

.agent-card {
  height: 148px;
  display: flex;
  flex-direction: column;
  min-height: 0;
}

.agent-card > p {
  flex: 1;
  min-height: 0;
  overflow: auto;
  border: 1px solid rgba(var(--dw-electric-purple-rgb), 0.18);
  border-radius: 10px;
  background: rgba(6, 3, 18, 0.42);
  padding: 8px;
  font-size: 12px;
  line-height: 1.55;
}

.decision-card.vendor {
  border-color: rgba(var(--dw-laser-pink-rgb), 0.44);
  background: rgba(var(--dw-electric-purple-rgb), 0.12);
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
  border-radius: 999px;
  background: var(--card-soft);
  color: var(--muted);
  padding: 3px 7px;
  font-size: 11px;
  font-weight: 800;
}

.agent-card-head span.primary {
  border: 1px solid rgba(255, 196, 0, 0.36);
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
  border-color: rgba(var(--dw-laser-pink-rgb), 0.34);
  box-shadow: inset 3px 0 0 rgba(var(--dw-laser-pink-rgb), 0.7);
}

.agent-card.buyer {
  border-color: rgba(var(--dw-alert-red-rgb), 0.34);
  box-shadow: inset 3px 0 0 rgba(var(--dw-alert-red-rgb), 0.68);
}

.agent-card.system {
  box-shadow: inset 3px 0 0 var(--purple);
}

.approval-grid {
  position: relative;
  z-index: 1;
  height: calc(100% - 48px);
  min-height: 0;
  display: grid;
  grid-template-columns: minmax(0, 1.15fr) minmax(0, 0.95fr);
  gap: 0;
  padding: 0;
}

.approval-left,
.approval-right {
  min-height: 0;
  display: flex;
  flex-direction: column;
  padding: 14px 16px;
}

.approval-left {
  border-right: 1px solid rgba(var(--dw-electric-purple-rgb), 0.22);
}

textarea {
  flex: 1;
  min-height: 0;
  resize: none;
  border: 1px solid rgba(var(--dw-electric-purple-rgb), 0.34);
  border-radius: 12px;
  outline: none;
  padding: 12px;
  color: var(--text);
  background: rgba(8, 4, 24, 0.66);
  font: inherit;
  font-size: 13px;
  line-height: 1.55;
  overflow: auto;
}

textarea:focus {
  border-color: rgba(var(--dw-laser-pink-rgb), 0.62);
  box-shadow: 0 0 0 3px rgba(var(--dw-electric-purple-rgb), 0.2), 0 0 18px rgba(var(--dw-laser-pink-rgb), 0.2);
}

.button-row {
  margin-top: 10px;
  min-height: 32px;
}

.button-row.right {
  justify-content: flex-end;
}

.aux-model-picker {
  flex: 1 1 230px;
  min-width: 230px;
  max-width: 390px;
  display: grid;
  grid-template-columns: auto minmax(0, 1fr);
  align-items: center;
  gap: 7px;
  margin-left: 4px;
}

.aux-model-picker span {
  color: var(--muted);
  font-size: 12px;
  font-weight: 800;
  white-space: nowrap;
}

.aux-model-picker :deep(.el-select) {
  width: 100%;
}

.aux-model-picker :deep(.el-select__wrapper) {
  min-height: 30px;
  border: 1px solid rgba(var(--dw-electric-purple-rgb), 0.34);
  border-radius: 999px;
  background: rgba(var(--dw-space-purple-rgb), 0.48);
  box-shadow: none;
}

.aux-model-picker :deep(.el-select__placeholder),
.aux-model-picker :deep(.el-select__selected-item) {
  color: var(--dw-text-sub);
  font-size: 12px;
}

.aux-model-option {
  display: grid;
  gap: 2px;
  min-width: 0;
}

.aux-model-option strong,
.aux-model-option em {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.aux-model-option strong {
  color: var(--dw-text-main);
  font-size: 12px;
  line-height: 1.25;
}

.aux-model-option em {
  color: var(--dw-text-muted);
  font-size: 11px;
  font-style: normal;
  line-height: 1.2;
}

.trace-item {
  display: grid;
  grid-template-columns: minmax(96px, 0.8fr) minmax(0, 1.2fr);
  gap: 8px;
  border-bottom: 1px solid rgba(var(--dw-electric-purple-rgb), 0.18);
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

.strategy-list {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  align-content: start;
  gap: 10px;
  padding: 12px;
}

.strategy-card {
  max-height: 172px;
  gap: 8px;
  border-radius: 12px;
  padding: 10px;
}

.strategy-card.applied {
  border-color: rgba(255, 196, 0, 0.78);
  box-shadow:
    inset 0 1px 0 rgba(var(--dw-aurora-white-rgb), 0.16),
    0 0 18px rgba(255, 196, 0, 0.16);
}

.strategy-card .script-card-top {
  align-items: center;
}

.strategy-card .script-card-top button {
  height: 28px;
  padding: 0 10px;
  font-size: 12px;
}

.strategy-card p,
.strategy-card .script-detail span {
  font-size: 12px;
  line-height: 1.48;
}

.strategy-card .script-meta span {
  padding: 2px 7px;
  font-size: 11px;
}

.strategy-applied-note {
  border: 1px solid rgba(255, 196, 0, 0.38);
  border-radius: 10px;
  background: rgba(255, 196, 0, 0.1);
  color: var(--dw-gold);
  padding: 9px 10px;
  font-size: 12px;
  line-height: 1.5;
  overflow-wrap: anywhere;
}

.empty-state {
  min-height: 116px;
  display: flex;
  align-items: center;
  justify-content: center;
  border: 1px dashed rgba(var(--dw-electric-purple-rgb), 0.36);
  border-radius: 14px;
  background: rgba(var(--dw-space-purple-rgb), 0.28);
  color: var(--muted);
  font-size: 13px;
  text-align: center;
  padding: 16px;
}

.script-library {
  display: flex;
  flex-direction: column;
  gap: 12px;
  min-height: 0;
  color: var(--text);
}

.script-library.inline {
  min-height: 0;
  margin-bottom: 10px;
}

.script-library-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
  border-bottom: 1px solid rgba(var(--dw-electric-purple-rgb), 0.24);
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
  overflow: visible;
  display: grid;
  grid-template-columns: 1fr;
  gap: 12px;
  padding-right: 2px;
}

.script-warning {
  border: 1px solid var(--dw-gold);
  border-radius: 8px;
  background: rgba(255, 196, 0, 0.1);
  color: var(--dw-gold);
  padding: 8px 10px;
  font-size: 12px;
  line-height: 1.5;
}

.script-card {
  min-width: 0;
  max-height: 380px;
  overflow: auto;
  display: flex;
  flex-direction: column;
  gap: 10px;
  border: 1px solid rgba(var(--dw-electric-purple-rgb), 0.34);
  border-radius: 14px;
  background:
    linear-gradient(180deg, rgba(var(--dw-electric-purple-rgb), 0.14), transparent 42%),
    rgba(var(--dw-star-blue-rgb), 0.72);
  padding: 13px;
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
  border-radius: 999px;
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

.selected-script-card,
.structured-section,
.agent-structured {
  border: 1px solid rgba(var(--dw-electric-purple-rgb), 0.24);
  border-radius: 12px;
  background: rgba(var(--dw-space-purple-rgb), 0.46);
}

.selected-script-card {
  display: grid;
  gap: 5px;
  margin-bottom: 8px;
  padding: 10px;
}

.selected-script-card span {
  color: var(--muted);
  font-size: 12px;
  font-weight: 800;
}

.selected-script-card strong {
  color: var(--dw-gold);
  font-size: 13px;
}

.selected-script-card p {
  margin: 0;
  color: var(--dw-text-sub);
  font-size: 12px;
  line-height: 1.5;
}

.agent-structured {
  flex: 1;
  min-height: 0;
  overflow: auto;
  display: grid;
  align-content: start;
  gap: 6px;
  padding: 8px;
}

.structured-row {
  display: grid;
  grid-template-columns: 54px minmax(0, 1fr);
  gap: 7px;
  color: var(--dw-text-sub);
  font-size: 12px;
  line-height: 1.45;
}

.structured-row label {
  color: var(--muted);
  font-weight: 800;
}

.structured-row span {
  min-width: 0;
  overflow-wrap: anywhere;
}

.vendor-structured-result {
  display: grid;
  gap: 8px;
  min-height: 0;
}

.structured-section {
  display: grid;
  gap: 6px;
  padding: 10px;
}

.structured-section strong {
  color: var(--dw-aurora-white);
  font-size: 13px;
}

.structured-section span,
.structured-section p {
  margin: 0;
  color: var(--dw-text-sub);
  font-size: 12px;
  line-height: 1.55;
  overflow-wrap: anywhere;
}

.structured-section.danger {
  border-color: rgba(var(--dw-alert-red-rgb), 0.32);
  background: rgba(var(--dw-alert-red-rgb), 0.08);
}

.structured-section.reply {
  border-color: rgba(var(--dw-cyber-cyan-rgb), 0.34);
  background: rgba(var(--dw-cyber-cyan-rgb), 0.08);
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

@media (max-width: 760px) {
  .workbench-page {
    height: auto;
    min-height: 100vh;
    overflow: auto;
  }

  .workbench-header,
  .health-row {
    flex-wrap: wrap;
    height: auto;
    flex-basis: auto;
  }

  .status-block,
  .config-bar {
    flex-wrap: wrap;
  }

  .config-bar,
  .workbench-main,
  .approval-grid {
    display: grid;
    grid-template-columns: 1fr;
  }

  .workbench-main {
    grid-template-rows: auto;
    overflow: visible;
  }

  .buyer-work-panel,
  .conversation-panel,
  .agent-panel,
  .approval-panel,
  .trace-panel {
    grid-column: 1;
    grid-row: auto;
    min-height: 360px;
  }

  .script-library-head,
  .script-card-top {
    flex-direction: column;
  }

  .script-card-list {
    grid-template-columns: 1fr;
  }

  .aux-model-picker {
    flex-basis: 100%;
    max-width: none;
    margin-left: 0;
  }

  .script-card-top button,
  .script-library-head button {
    width: 100%;
  }
}
</style>
