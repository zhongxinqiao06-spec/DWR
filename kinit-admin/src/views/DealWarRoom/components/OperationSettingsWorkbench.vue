<script setup lang="ts">
import { computed, onMounted, reactive, ref, watch } from 'vue'
import type { EChartsOption } from 'echarts'
import {
  ElDialog,
  ElEmpty,
  ElForm,
  ElFormItem,
  ElInput,
  ElInputNumber,
  ElMessage,
  ElOption,
  ElSelect,
  ElSwitch,
  ElTabPane,
  ElTable,
  ElTableColumn,
  ElTabs,
  ElTag
} from 'element-plus'
import { BaseButton } from '@/components/Button'
import { ContentWrap } from '@/components/ContentWrap'
import { Echart } from '@/components/Echart'
import { Icon } from '@/components/Icon'
import { dealBuyerConfigApi } from '@/api/deal/buyerConfig'
import { dealDataApi } from '@/api/deal/data'
import { dealVendorConfigApi } from '@/api/deal/vendorConfig'
import DealJsonFieldEditor from './DealJsonFieldEditor.vue'

defineOptions({ name: 'DealCampProfileCenter' })

const props = defineProps<{ camp: 'vendor' | 'buyer' }>()

const cyberColors = ['#00e5ff', '#20f0c6', '#b253ff', '#ff4aff', '#ffc400', '#ff3b6b']

const sourceTypes = [
  { type: 'requirement', resource: 'requirements', label: '需求卡片', icon: 'ri:file-list-3-line' },
  { type: 'project_material', resource: 'materials', label: '项目材料', icon: 'ri:folder-cloud-line' },
  { type: 'buyer_intel', resource: 'buyer-intel-records', label: '甲方情报', icon: 'ri:radar-line' },
  { type: 'crawler_result', resource: 'crawler-results', label: '挖掘结果', icon: 'ri:search-eye-line' },
  { type: 'history_project', resource: 'history-projects', label: '历史项目', icon: 'ri:history-line' },
  { type: 'vector_collection', resource: 'vector-collections', label: '向量集合', icon: 'ri:database-2-line' },
  { type: 'cleaning_rule', resource: 'cleaning-rules', label: '清洗规则', icon: 'ri:filter-3-line' }
]

const campMeta = computed(() =>
  props.camp === 'vendor'
    ? {
        name: '乙方',
        title: '乙方画像配置',
        eyebrow: 'Vendor Profile Core',
        icon: 'ri:team-line',
        accent: '#20f0c6',
        desc: '选择可被模型、MCP、RAG 使用的数据，生成乙方整体画像和技术、交付、财务、法务、销售、总经理等角色画像。'
      }
    : {
        name: '甲方',
        title: '甲方画像配置',
        eyebrow: 'Buyer Profile Core',
        icon: 'ri:shield-user-line',
        accent: '#ff4aff',
        desc: '选择可被模型、MCP、RAG 使用的数据，生成甲方整体画像和采购、业务、IT、财务、总经理等角色画像。'
      }
)

const api = computed(() => (props.camp === 'vendor' ? dealVendorConfigApi : dealBuyerConfigApi))

const loading = ref(false)
const insightLoading = ref(false)
const tabLoading = ref(false)
const saveLoading = ref(false)
const generateLoading = ref(false)
const activeTab = ref('overview')
const selectedProfileId = ref<number>()
const profiles = ref<any[]>([])
const dataScopes = ref<any[]>([])
const roles = ref<any[]>([])
const generationRuns = ref<any[]>([])
const dataAssets = reactive<Record<string, any[]>>({})
const loadedAssets = reactive<Record<string, boolean>>({})
const loadedTabs = reactive<Record<string, boolean>>({})

const profileDialogVisible = ref(false)
const roleDialogVisible = ref(false)
const profileDialogTitle = ref('')
const roleDialogTitle = ref('')
const profileForm = reactive<Record<string, any>>({})
const roleForm = reactive<Record<string, any>>({})
const generationInstruction = ref('')

const activeProfile = computed(() =>
  profiles.value.find((item) => item.id === selectedProfileId.value)
)

const normalizeList = (res: any) => {
  const data = res?.data ?? res
  if (Array.isArray(data)) return data
  if (Array.isArray(data?.list)) return data.list
  if (Array.isArray(data?.items)) return data.items
  if (Array.isArray(data?.data)) return data.data
  return []
}

const parseJson = (value: any) => {
  if (value === '' || value === undefined || value === null) return null
  if (typeof value !== 'string') return value
  try {
    return JSON.parse(value)
  } catch {
    return { raw: value }
  }
}

const formatJson = (value: any) => {
  if (!value) return ''
  if (typeof value === 'string') return value
  return JSON.stringify(value, null, 2)
}

const optionName = (row: any) =>
  row?.requirement_title ||
  row?.title ||
  row?.project_name ||
  row?.name ||
  row?.rule_name ||
  row?.code ||
  row?.profile_name ||
  `#${row?.id}`

const optionSummary = (row: any) =>
  row?.summary ||
  row?.review_summary ||
  row?.description ||
  row?.business_scenario ||
  row?.source_url ||
  row?.storage_backend ||
  ''

const sourceLabel = (sourceType: string) =>
  sourceTypes.find((item) => item.type === sourceType)?.label || sourceType

const sourceIcon = (sourceType: string) =>
  sourceTypes.find((item) => item.type === sourceType)?.icon || 'ri:database-line'

const profileStatus = computed(() => {
  if (!activeProfile.value) return '未选择'
  if (activeProfile.value.enabled === 1 && activeProfile.value.status === 1) return '已发布'
  return '草稿'
})

const sourceStats = computed(() =>
  sourceTypes.map((source, index) => ({
    ...source,
    count: dataScopes.value.filter((item) => item.source_type === source.type).length,
    color: cyberColors[index % cyberColors.length]
  }))
)

const enabledRoleCount = computed(
  () => roles.value.filter((item) => item.enabled === 1 && item.status === 1).length
)

const textScore = computed(() =>
  Math.min(100, Math.round(((activeProfile.value?.profile_text || '').length / 900) * 100))
)

const roleScore = computed(() => {
  if (!roles.value.length) return 0
  return Math.round((enabledRoleCount.value / roles.value.length) * 100)
})

const dataScore = computed(() =>
  Math.min(100, Math.round((dataScopes.value.length / Math.max(sourceTypes.length, 1)) * 100))
)

const ragScore = computed(() => {
  const hasVector = dataScopes.value.some((item) => item.source_type === 'vector_collection')
  const hasMaterial = dataScopes.value.some((item) =>
    ['requirement', 'project_material', 'crawler_result', 'history_project'].includes(item.source_type)
  )
  return hasVector && hasMaterial ? 100 : hasVector || hasMaterial ? 64 : 20
})

const publishScore = computed(() => (profileStatus.value === '已发布' ? 100 : 46))

const overallScore = computed(() =>
  Math.round(
    dataScore.value * 0.25 +
      roleScore.value * 0.24 +
      textScore.value * 0.22 +
      ragScore.value * 0.17 +
      publishScore.value * 0.12
  )
)

const latestRun = computed(() => generationRuns.value[0])

const kpiCards = computed(() => [
  {
    label: '画像完成度',
    value: `${overallScore.value}`,
    suffix: '%',
    icon: 'ri:dashboard-3-line',
    tone: 'cyan'
  },
  {
    label: '授权数据源',
    value: dataScopes.value.length,
    suffix: '项',
    icon: 'ri:database-2-line',
    tone: 'purple'
  },
  {
    label: '角色画像',
    value: enabledRoleCount.value,
    suffix: `/${roles.value.length || 0}`,
    icon: 'ri:group-line',
    tone: 'green'
  },
  {
    label: '最近生成',
    value: latestRun.value?.run_status || '待生成',
    suffix: '',
    icon: 'ri:pulse-line',
    tone: 'pink'
  }
])

const radarOptions = computed<EChartsOption>(() => ({
  color: ['#00e5ff', '#ff4aff'],
  tooltip: { trigger: 'item' },
  radar: {
    center: ['50%', '53%'],
    radius: '68%',
    splitNumber: 4,
    axisName: { color: '#d7c9ff', fontSize: 11 },
    axisLine: { lineStyle: { color: 'rgba(178,83,255,.28)' } },
    splitLine: { lineStyle: { color: 'rgba(0,229,255,.2)' } },
    splitArea: {
      areaStyle: {
        color: ['rgba(0,229,255,.04)', 'rgba(178,83,255,.07)']
      }
    },
    indicator: [
      { name: '数据范围', max: 100 },
      { name: '角色覆盖', max: 100 },
      { name: '文本完整', max: 100 },
      { name: 'RAG 就绪', max: 100 },
      { name: '发布状态', max: 100 }
    ]
  },
  series: [
    {
      type: 'radar',
      symbol: 'circle',
      symbolSize: 5,
      lineStyle: { width: 2 },
      areaStyle: { color: 'rgba(0,229,255,.22)' },
      data: [
        {
          value: [dataScore.value, roleScore.value, textScore.value, ragScore.value, publishScore.value],
          name: `${campMeta.value.name}画像`
        }
      ]
    }
  ]
}))

const sourcePieOptions = computed<EChartsOption>(() => ({
  color: cyberColors,
  tooltip: { trigger: 'item' },
  legend: {
    bottom: 0,
    textStyle: { color: '#d7c9ff', fontSize: 11 }
  },
  series: [
    {
      name: '数据源',
      type: 'pie',
      radius: ['46%', '72%'],
      center: ['50%', '43%'],
      avoidLabelOverlap: true,
      label: { color: '#f5f7ff', formatter: '{b} {c}' },
      labelLine: { lineStyle: { color: 'rgba(245,247,255,.35)' } },
      itemStyle: {
        borderColor: 'rgba(11,6,33,.92)',
        borderWidth: 2
      },
      data: sourceStats.value
        .filter((item) => item.count > 0)
        .map((item) => ({ name: item.label, value: item.count }))
    }
  ]
}))

const roleBarOptions = computed<EChartsOption>(() => ({
  color: ['#b253ff'],
  tooltip: { trigger: 'axis' },
  grid: { left: 24, right: 16, top: 18, bottom: 28, containLabel: true },
  xAxis: {
    type: 'category',
    axisLabel: { color: '#d7c9ff', interval: 0 },
    axisLine: { lineStyle: { color: 'rgba(178,83,255,.32)' } },
    data: roles.value.map((item) => item.role_name || item.role_code)
  },
  yAxis: {
    type: 'value',
    min: 0,
    max: 100,
    axisLabel: { color: '#9d91c4' },
    splitLine: { lineStyle: { color: 'rgba(178,83,255,.14)' } }
  },
  series: [
    {
      type: 'bar',
      barWidth: 16,
      itemStyle: {
        borderRadius: [6, 6, 0, 0],
        color: {
          type: 'linear',
          x: 0,
          y: 0,
          x2: 0,
          y2: 1,
          colorStops: [
            { offset: 0, color: '#ff4aff' },
            { offset: 0.48, color: '#b253ff' },
            { offset: 1, color: '#00e5ff' }
          ]
        }
      },
      data: roles.value.map((item) => {
        const text = item.profile_text || ''
        return Math.min(100, Math.max(item.enabled === 1 ? 42 : 18, Math.round(text.length / 8)))
      })
    }
  ]
}))

const resetLazyState = () => {
  dataScopes.value = []
  roles.value = []
  generationRuns.value = []
  Object.keys(loadedTabs).forEach((key) => {
    loadedTabs[key] = false
  })
}

const loadProfiles = async (keepSelection = true) => {
  loading.value = true
  try {
    const res = await api.value.list('profiles', { page: 1, limit: 100 })
    profiles.value = normalizeList(res).map((item: any) => ({
      ...item,
      profile_json: formatJson(item.profile_json)
    }))
    if (!keepSelection || !profiles.value.some((item) => item.id === selectedProfileId.value)) {
      selectedProfileId.value = profiles.value[0]?.id
    }
  } finally {
    loading.value = false
  }
}

const loadDataScopes = async (showLoading = true) => {
  if (!activeProfile.value) return
  if (showLoading) tabLoading.value = true
  try {
    const res = await api.value.listDataScopes(activeProfile.value.id)
    dataScopes.value = normalizeList(res)
    loadedTabs.data = true
  } finally {
    if (showLoading) tabLoading.value = false
  }
}

const loadRoles = async (showLoading = true) => {
  if (!activeProfile.value) return
  if (showLoading) tabLoading.value = true
  try {
    const res = await api.value.listRoles(activeProfile.value.id)
    roles.value = normalizeList(res)
    loadedTabs.roles = true
  } finally {
    if (showLoading) tabLoading.value = false
  }
}

const loadGenerationRuns = async (showLoading = true) => {
  if (!activeProfile.value) return
  if (showLoading) tabLoading.value = true
  try {
    const res = await api.value.listGenerationRuns(activeProfile.value.id)
    generationRuns.value = normalizeList(res)
    loadedTabs.runs = true
  } finally {
    if (showLoading) tabLoading.value = false
  }
}

const loadProfileInsights = async () => {
  if (!activeProfile.value) return
  insightLoading.value = true
  try {
    await Promise.all([loadDataScopes(false), loadRoles(false), loadGenerationRuns(false)])
  } finally {
    insightLoading.value = false
  }
}

const loadDataAssets = async (source: any) => {
  if (loadedAssets[source.type]) return
  tabLoading.value = true
  try {
    const res = await dealDataApi.list(source.resource, { page: 1, limit: 100, status: 1 })
    dataAssets[source.type] = normalizeList(res)
    loadedAssets[source.type] = true
  } finally {
    tabLoading.value = false
  }
}

const ensureTabLoaded = async () => {
  if (!activeProfile.value) return
  if (activeTab.value === 'data') {
    if (!loadedTabs.data) await loadDataScopes()
    await loadDataAssets(sourceTypes[0])
  }
  if (activeTab.value === 'roles' && !loadedTabs.roles) await loadRoles()
  if (activeTab.value === 'runs' && !loadedTabs.runs) await loadGenerationRuns()
}

const selectProfile = async (profile: any) => {
  selectedProfileId.value = profile.id
  activeTab.value = 'overview'
  resetLazyState()
  await loadProfileInsights()
}

const openProfileDialog = (profile?: any) => {
  Object.keys(profileForm).forEach((key) => delete profileForm[key])
  Object.assign(profileForm, {
    id: profile?.id,
    profile_code: profile?.profile_code || '',
    profile_name: profile?.profile_name || '',
    version: profile?.version || 'v1',
    profile_text: profile?.profile_text || '',
    profile_json: formatJson(profile?.profile_json),
    enabled: profile?.enabled ?? 1,
    status: profile?.status ?? 1,
    sort: profile?.sort ?? 0
  })
  profileDialogTitle.value = `${profile ? '编辑' : '新增'}${campMeta.value.name}画像版本`
  profileDialogVisible.value = true
}

const saveProfile = async () => {
  if (!profileForm.profile_code || !profileForm.profile_name) {
    ElMessage.warning('请填写画像编码和名称')
    return
  }
  saveLoading.value = true
  try {
    const payload: Record<string, any> = {
      ...profileForm,
      profile_json: parseJson(profileForm.profile_json)
    }
    let res: any
    if (payload.id) {
      res = await api.value.update('profiles', payload)
    } else {
      res = await api.value.create('profiles', payload)
    }
    profileDialogVisible.value = false
    await loadProfiles(true)
    selectedProfileId.value = res?.data?.id || payload.id || selectedProfileId.value
    await loadProfileInsights()
    ElMessage.success('画像版本已保存')
  } finally {
    saveLoading.value = false
  }
}

const saveCurrentProfileText = async () => {
  if (!activeProfile.value) return
  saveLoading.value = true
  try {
    await api.value.update('profiles', {
      ...activeProfile.value,
      profile_json: parseJson(activeProfile.value.profile_json)
    })
    await loadProfiles(true)
    await loadProfileInsights()
    ElMessage.success('整体画像已保存')
  } finally {
    saveLoading.value = false
  }
}

const addDataScope = async (sourceType: string, sourceId?: number) => {
  if (!activeProfile.value || !sourceId) return
  await api.value.addDataScope(activeProfile.value.id, {
    source_type: sourceType,
    source_id: sourceId,
    purpose: 'profile_context',
    enabled: 1,
    status: 1
  })
  await loadDataScopes(false)
  ElMessage.success('数据源已加入画像范围')
}

const removeDataScope = async (scope: any) => {
  if (!activeProfile.value) return
  await api.value.removeDataScopes(activeProfile.value.id, [scope.id])
  await loadDataScopes(false)
  ElMessage.success('数据源已移除')
}

const openRoleDialog = (role: any) => {
  Object.keys(roleForm).forEach((key) => delete roleForm[key])
  Object.assign(roleForm, {
    id: role.id,
    role_name: role.role_name,
    profile_text: role.profile_text || '',
    profile_json: formatJson(role.profile_json),
    enabled: role.enabled ?? 1,
    status: role.status ?? 1,
    sort: role.sort ?? 0
  })
  roleDialogTitle.value = `编辑角色画像：${role.role_name}`
  roleDialogVisible.value = true
}

const saveRole = async () => {
  if (!activeProfile.value || !roleForm.id) return
  saveLoading.value = true
  try {
    await api.value.updateRole(activeProfile.value.id, roleForm.id, {
      ...roleForm,
      profile_json: parseJson(roleForm.profile_json)
    })
    roleDialogVisible.value = false
    await loadRoles(false)
    ElMessage.success('角色画像已保存')
  } finally {
    saveLoading.value = false
  }
}

const generateProfile = async () => {
  if (!activeProfile.value) return
  generateLoading.value = true
  try {
    await api.value.generateProfile(activeProfile.value.id, {
      instruction: generationInstruction.value,
      use_model: false
    })
    await loadProfiles(true)
    await loadProfileInsights()
    ElMessage.success('画像已生成，可继续人工编辑后发布')
  } finally {
    generateLoading.value = false
  }
}

watch(activeTab, ensureTabLoaded)

watch(selectedProfileId, async () => {
  resetLazyState()
  await loadProfileInsights()
})

onMounted(async () => {
  await loadProfiles(false)
  await loadProfileInsights()
})
</script>

<template>
  <ContentWrap>
    <div class="profile-center">
      <header class="profile-head">
        <div class="head-title">
          <div class="icon-tile">
            <Icon :icon="campMeta.icon" :size="24" />
          </div>
          <div>
            <div class="eyebrow">{{ campMeta.eyebrow }}</div>
            <h2>{{ campMeta.title }}</h2>
            <p>{{ campMeta.desc }}</p>
          </div>
        </div>
        <div class="head-actions">
          <ElTag :type="profileStatus === '已发布' ? 'success' : 'warning'">{{ profileStatus }}</ElTag>
          <BaseButton @click="loadProfiles(true)">刷新</BaseButton>
          <BaseButton type="primary" @click="openProfileDialog()">新增画像</BaseButton>
        </div>
      </header>

      <div class="profile-layout">
        <aside class="profile-list" v-loading="loading">
          <div class="list-title">
            <span>画像版本池</span>
            <strong>{{ profiles.length }}</strong>
          </div>
          <div
            v-for="profile in profiles"
            :key="profile.id"
            class="profile-card"
            :class="{ active: profile.id === selectedProfileId }"
            @click="selectProfile(profile)"
          >
            <div class="profile-card-top">
              <div>
                <div class="profile-card-title">{{ profile.profile_name }}</div>
                <div class="profile-card-code">{{ profile.profile_code }} / {{ profile.version }}</div>
              </div>
              <Icon icon="ri:fingerprint-line" :size="22" />
            </div>
            <div class="profile-card-footer">
              <ElTag size="small" :type="profile.enabled === 1 ? 'success' : 'info'">
                {{ profile.enabled === 1 ? '发布' : '草稿' }}
              </ElTag>
              <BaseButton link type="primary" @click.stop="openProfileDialog(profile)">编辑</BaseButton>
            </div>
          </div>
          <ElEmpty v-if="!profiles.length && !loading" description="暂无画像版本" />
        </aside>

        <section class="profile-main">
          <ElEmpty v-if="!activeProfile" description="请选择或新增画像版本" />
          <template v-else>
            <div class="cockpit" v-loading="insightLoading">
              <div class="cockpit-card score-card">
                <div class="score-ring">
                  <span>{{ overallScore }}</span>
                  <small>%</small>
                </div>
                <div>
                  <div class="card-label">画像完成度</div>
                  <strong>{{ activeProfile.profile_name }}</strong>
                  <p>{{ activeProfile.source_digest || '等待生成数据摘要' }}</p>
                </div>
              </div>

              <div v-for="item in kpiCards" :key="item.label" class="cockpit-card kpi-card" :class="item.tone">
                <Icon :icon="item.icon" :size="22" />
                <span>{{ item.label }}</span>
                <strong>{{ item.value }}<small>{{ item.suffix }}</small></strong>
              </div>
            </div>

            <ElTabs v-model="activeTab" class="profile-tabs">
              <ElTabPane label="画像驾驶舱" name="overview">
                <div class="dashboard-grid">
                  <div class="chart-panel wide">
                    <div class="panel-title">
                      <span>画像能力雷达</span>
                      <ElTag size="small" effect="plain">Profile Radar</ElTag>
                    </div>
                    <Echart :options="radarOptions" height="260px" />
                  </div>
                  <div class="chart-panel">
                    <div class="panel-title">
                      <span>数据源占比</span>
                      <ElTag size="small" effect="plain">Data Scope</ElTag>
                    </div>
                    <Echart :options="sourcePieOptions" height="260px" />
                  </div>
                  <div class="chart-panel wide">
                    <div class="panel-title">
                      <span>角色画像构筑度</span>
                      <ElTag size="small" effect="plain">Role Build</ElTag>
                    </div>
                    <Echart :options="roleBarOptions" height="230px" />
                  </div>
                  <div class="source-matrix">
                    <div class="panel-title">
                      <span>授权数据矩阵</span>
                      <ElTag size="small" effect="plain">MCP / RAG</ElTag>
                    </div>
                    <div class="source-chip-grid">
                      <div v-for="source in sourceStats" :key="source.type" class="source-chip">
                        <Icon :icon="source.icon" :size="20" :color="source.color" />
                        <span>{{ source.label }}</span>
                        <strong>{{ source.count }}</strong>
                      </div>
                    </div>
                  </div>
                </div>
              </ElTabPane>

              <ElTabPane label="可用数据" name="data">
                <div class="data-scope" v-loading="tabLoading">
                  <div class="source-picker">
                    <div v-for="source in sourceTypes" :key="source.type" class="source-row">
                      <div class="source-label">
                        <Icon :icon="source.icon" :size="16" />
                        <span>{{ source.label }}</span>
                      </div>
                      <ElSelect
                        filterable
                        clearable
                        placeholder="选择授权数据"
                        @visible-change="(visible) => visible && loadDataAssets(source)"
                        @change="(value) => addDataScope(source.type, value)"
                      >
                        <ElOption
                          v-for="item in dataAssets[source.type] || []"
                          :key="item.id"
                          :label="optionName(item)"
                          :value="item.id"
                        >
                          <span>{{ optionName(item) }}</span>
                          <small>{{ optionSummary(item) }}</small>
                        </ElOption>
                      </ElSelect>
                    </div>
                  </div>

                  <ElTable :data="dataScopes" height="100%">
                    <ElTableColumn label="类型" width="130">
                      <template #default="{ row }">
                        <span class="table-source">
                          <Icon :icon="sourceIcon(row.source_type)" :size="16" />
                          {{ sourceLabel(row.source_type) }}
                        </span>
                      </template>
                    </ElTableColumn>
                    <ElTableColumn prop="source_name" label="数据名称" min-width="180" />
                    <ElTableColumn prop="source_summary" label="摘要" min-width="260" show-overflow-tooltip />
                    <ElTableColumn label="操作" width="90" fixed="right">
                      <template #default="{ row }">
                        <BaseButton link type="danger" @click="removeDataScope(row)">移除</BaseButton>
                      </template>
                    </ElTableColumn>
                  </ElTable>
                </div>
              </ElTabPane>

              <ElTabPane label="整体画像" name="profile">
                <div class="editor-pane">
                  <ElForm label-position="top">
                    <ElFormItem label="整体画像文本">
                      <ElInput v-model="activeProfile.profile_text" type="textarea" :rows="12" />
                    </ElFormItem>
                    <ElFormItem label="整体画像 JSON">
                      <DealJsonFieldEditor
                        v-model="activeProfile.profile_json"
                        kind="raw-json"
                        :raw-rows="8"
                      />
                    </ElFormItem>
                    <BaseButton type="primary" :loading="saveLoading" @click="saveCurrentProfileText">
                      保存整体画像
                    </BaseButton>
                  </ElForm>
                </div>
              </ElTabPane>

              <ElTabPane label="角色画像" name="roles">
                <div class="role-list" v-loading="tabLoading">
                  <div v-for="role in roles" :key="role.id" class="role-card">
                    <div class="role-badge">
                      <Icon icon="ri:user-star-line" :size="22" />
                    </div>
                    <div>
                      <strong>{{ role.role_name }}</strong>
                      <span>{{ role.role_code }} / {{ role.role_type }}</span>
                    </div>
                    <p>{{ role.profile_text || '待生成角色画像' }}</p>
                    <BaseButton link type="primary" @click="openRoleDialog(role)">编辑</BaseButton>
                  </div>
                  <ElEmpty v-if="!roles.length && !tabLoading" description="暂无角色画像，请先生成" />
                </div>
              </ElTabPane>

              <ElTabPane label="生成记录" name="runs">
                <ElTable :data="generationRuns" height="100%" v-loading="tabLoading">
                  <ElTableColumn prop="run_code" label="Run Code" min-width="180" />
                  <ElTableColumn prop="run_status" label="状态" width="100" />
                  <ElTableColumn prop="started_at" label="开始时间" width="170" />
                  <ElTableColumn prop="finished_at" label="结束时间" width="170" />
                  <ElTableColumn prop="error_message" label="错误" min-width="220" show-overflow-tooltip />
                </ElTable>
              </ElTabPane>
            </ElTabs>

            <div class="generate-panel">
              <ElInput
                v-model="generationInstruction"
                type="textarea"
                :rows="3"
                placeholder="可选：告诉模型这一版画像更偏重哪些数据、行业或对抗风格。第一版默认用本地生成，不强制调模型。"
              />
              <BaseButton type="primary" :loading="generateLoading" @click="generateProfile">
                根据数据生成画像
              </BaseButton>
            </div>
          </template>
        </section>
      </div>
    </div>

    <ElDialog v-model="profileDialogVisible" :title="profileDialogTitle" width="760px" destroy-on-close>
      <ElForm label-position="top" class="form-grid">
        <ElFormItem label="画像编码">
          <ElInput v-model="profileForm.profile_code" clearable />
        </ElFormItem>
        <ElFormItem label="画像名称">
          <ElInput v-model="profileForm.profile_name" clearable />
        </ElFormItem>
        <ElFormItem label="版本">
          <ElInput v-model="profileForm.version" clearable />
        </ElFormItem>
        <ElFormItem label="排序">
          <ElInputNumber v-model="profileForm.sort" :min="0" />
        </ElFormItem>
        <ElFormItem label="启用">
          <ElSwitch v-model="profileForm.enabled" :active-value="1" :inactive-value="0" />
        </ElFormItem>
        <ElFormItem label="状态">
          <ElSwitch v-model="profileForm.status" :active-value="1" :inactive-value="0" />
        </ElFormItem>
      </ElForm>
      <template #footer>
        <BaseButton @click="profileDialogVisible = false">取消</BaseButton>
        <BaseButton type="primary" :loading="saveLoading" @click="saveProfile">保存</BaseButton>
      </template>
    </ElDialog>

    <ElDialog v-model="roleDialogVisible" :title="roleDialogTitle" width="920px" destroy-on-close>
      <ElForm label-position="top" class="form-grid">
        <ElFormItem label="角色名称">
          <ElInput v-model="roleForm.role_name" clearable />
        </ElFormItem>
        <ElFormItem label="角色画像文本">
          <ElInput v-model="roleForm.profile_text" type="textarea" :rows="9" />
        </ElFormItem>
        <ElFormItem label="角色画像 JSON">
          <DealJsonFieldEditor v-model="roleForm.profile_json" kind="raw-json" :raw-rows="7" />
        </ElFormItem>
      </ElForm>
      <template #footer>
        <BaseButton @click="roleDialogVisible = false">取消</BaseButton>
        <BaseButton type="primary" :loading="saveLoading" @click="saveRole">保存</BaseButton>
      </template>
    </ElDialog>
  </ContentWrap>
</template>

<style scoped lang="less">
.profile-center {
  display: flex;
  flex-direction: column;
  height: calc(100vh - 136px);
  min-height: 0;
  color: var(--dw-text-main);
}

.profile-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  padding: 0 0 12px;
}

.head-title {
  display: flex;
  gap: 12px;
  min-width: 0;

  h2 {
    margin: 2px 0 4px;
    color: var(--dw-text-main);
    font-size: 22px;
    line-height: 1.25;
  }

  p {
    max-width: 920px;
    margin: 0;
    color: var(--dw-text-sub);
  }
}

.icon-tile,
.role-badge {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 42px;
  height: 42px;
  flex-shrink: 0;
  border: 1px solid var(--dw-border-blue);
  border-radius: 8px;
  background: rgba(var(--dw-cyber-cyan-rgb), 0.1);
  color: var(--dw-cyber-cyan);
  box-shadow: var(--dw-glow-blue);
}

.eyebrow {
  color: var(--dw-cyber-cyan);
  font-size: 13px;
  font-weight: 700;
}

.head-actions {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-shrink: 0;
}

.profile-layout {
  display: grid;
  grid-template-columns: 306px minmax(0, 1fr);
  gap: 12px;
  min-height: 0;
  flex: 1;
}

.profile-list,
.profile-main {
  min-height: 0;
  border: 1px solid var(--dw-card-border);
  border-radius: 8px;
  background: var(--dw-card-bg);
  box-shadow: var(--dw-card-shadow);
}

.profile-list {
  overflow: auto;
  padding: 10px;
}

.list-title {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 10px;
  color: var(--dw-text-sub);
  font-weight: 700;

  strong {
    color: var(--dw-cyber-cyan);
  }
}

.profile-card {
  padding: 12px;
  border: 1px solid var(--dw-border);
  border-radius: 8px;
  background: rgba(var(--dw-aurora-white-rgb), 0.045);
  cursor: pointer;
  transition: border-color var(--dw-motion-fast), background var(--dw-motion-fast),
    box-shadow var(--dw-motion-fast);

  & + & {
    margin-top: 10px;
  }

  &.active {
    border-color: var(--dw-laser-pink);
    background: rgba(var(--dw-electric-purple-rgb), 0.16);
    box-shadow: var(--dw-glow-pink);
  }
}

.profile-card-top {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 10px;
}

.profile-card-title {
  font-weight: 800;
  color: var(--dw-text-main);
}

.profile-card-code {
  margin-top: 4px;
  color: var(--dw-text-muted);
  font-size: 13px;
}

.profile-card-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-top: 12px;
}

.profile-main {
  display: flex;
  flex-direction: column;
  overflow: hidden;
  padding: 12px;
}

.cockpit {
  display: grid;
  grid-template-columns: minmax(260px, 1.4fr) repeat(4, minmax(128px, 0.75fr));
  gap: 10px;
  margin-bottom: 10px;
}

.cockpit-card,
.chart-panel,
.source-matrix {
  position: relative;
  overflow: hidden;
  border: 1px solid var(--dw-border);
  border-radius: 8px;
  background:
    linear-gradient(150deg, rgba(var(--dw-aurora-white-rgb), 0.07), transparent 42%),
    rgba(var(--dw-star-blue-rgb), 0.42);
}

.cockpit-card::before,
.chart-panel::before,
.source-matrix::before {
  position: absolute;
  inset: 0;
  pointer-events: none;
  content: '';
  background: linear-gradient(90deg, rgba(var(--dw-cyber-cyan-rgb), 0.11), transparent 30%, rgba(var(--dw-laser-pink-rgb), 0.09));
  opacity: 0.74;
}

.score-card {
  display: flex;
  gap: 14px;
  align-items: center;
  min-width: 0;
  padding: 14px;

  strong {
    display: block;
    color: var(--dw-text-main);
    font-size: 17px;
  }

  p {
    display: -webkit-box;
    margin: 4px 0 0;
    overflow: hidden;
    color: var(--dw-text-muted);
    -webkit-box-orient: vertical;
    -webkit-line-clamp: 2;
  }
}

.score-ring {
  display: flex;
  align-items: baseline;
  justify-content: center;
  width: 76px;
  height: 76px;
  flex-shrink: 0;
  border: 1px solid var(--dw-border-blue);
  border-radius: 50%;
  background:
    radial-gradient(circle at 50% 50%, rgba(var(--dw-cyber-cyan-rgb), 0.24), transparent 58%),
    conic-gradient(from 180deg, var(--dw-cyber-cyan), var(--dw-laser-pink), var(--dw-neon-cyan), var(--dw-cyber-cyan));
  box-shadow: var(--dw-glow-blue);

  span {
    color: var(--dw-text-main);
    font-size: 28px;
    font-weight: 900;
  }

  small {
    color: var(--dw-text-sub);
  }
}

.kpi-card {
  display: grid;
  grid-template-rows: auto auto 1fr;
  gap: 6px;
  min-width: 0;
  padding: 12px;

  span {
    color: var(--dw-text-muted);
    font-size: 12px;
  }

  strong {
    overflow: hidden;
    color: var(--dw-text-main);
    font-size: 22px;
    font-weight: 900;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  small {
    margin-left: 2px;
    color: var(--dw-text-sub);
    font-size: 13px;
  }
}

.profile-tabs {
  display: flex;
  flex: 1;
  flex-direction: column;
  min-height: 0;

  :deep(.el-tabs__content) {
    flex: 1;
    min-height: 0;
  }

  :deep(.el-tab-pane) {
    height: 100%;
    min-height: 0;
  }
}

.dashboard-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.15fr) minmax(300px, 0.85fr);
  grid-auto-rows: minmax(220px, auto);
  gap: 10px;
  height: 100%;
  min-height: 0;
  overflow: auto;
  padding-right: 2px;
}

.chart-panel,
.source-matrix {
  min-width: 0;
  padding: 12px;
}

.chart-panel.wide {
  min-height: 260px;
}

.panel-title {
  position: relative;
  z-index: 1;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  margin-bottom: 8px;
  color: var(--dw-text-main);
  font-weight: 800;
}

.source-chip-grid {
  position: relative;
  z-index: 1;
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 8px;
}

.source-chip {
  display: grid;
  grid-template-columns: auto minmax(0, 1fr) auto;
  gap: 8px;
  align-items: center;
  padding: 10px;
  border: 1px solid rgba(var(--dw-electric-purple-rgb), 0.18);
  border-radius: 8px;
  background: rgba(var(--dw-space-purple-rgb), 0.34);

  span {
    overflow: hidden;
    color: var(--dw-text-sub);
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  strong {
    color: var(--dw-cyber-cyan);
  }
}

.generate-panel {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: 10px;
  align-items: start;
  margin-top: 10px;
}

.data-scope {
  display: grid;
  grid-template-rows: auto minmax(0, 1fr);
  gap: 12px;
  height: 100%;
  min-height: 0;
}

.source-picker {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 8px;
}

.source-row {
  min-width: 0;

  .source-label {
    display: flex;
    align-items: center;
    gap: 4px;
    margin-bottom: 4px;
    color: var(--dw-text-sub);
    font-size: 12px;
    font-weight: 700;
  }
}

.table-source {
  display: inline-flex;
  align-items: center;
  gap: 4px;
}

.editor-pane,
.role-list {
  height: 100%;
  min-height: 0;
  overflow: auto;
}

.role-card {
  display: grid;
  grid-template-columns: auto 190px minmax(0, 1fr) auto;
  gap: 12px;
  align-items: start;
  padding: 12px;
  border: 1px solid var(--dw-border);
  border-radius: 8px;
  background: rgba(var(--dw-aurora-white-rgb), 0.045);

  & + & {
    margin-top: 10px;
  }

  strong {
    display: block;
    color: var(--dw-text-main);
  }

  span {
    display: block;
    margin-top: 4px;
    color: var(--dw-text-muted);
    font-size: 12px;
  }

  p {
    display: -webkit-box;
    margin: 0;
    overflow: hidden;
    color: var(--dw-text-sub);
    white-space: pre-wrap;
    -webkit-box-orient: vertical;
    -webkit-line-clamp: 3;
  }
}

.form-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0 12px;
}

:deep(.el-select) {
  width: 100%;
}

small {
  margin-left: 8px;
  color: var(--dw-text-muted);
}

@media (max-width: 1280px) {
  .profile-layout {
    grid-template-columns: 260px minmax(0, 1fr);
  }

  .cockpit {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .source-picker {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
</style>
