<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import type { EChartsOption } from 'echarts'
import {
  ElAlert,
  ElCheckbox,
  ElCheckboxGroup,
  ElEmpty,
  ElForm,
  ElFormItem,
  ElInput,
  ElInputNumber,
  ElMessage,
  ElOption,
  ElProgress,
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
import { dealAgentConfigApi } from '@/api/deal/agentConfig'
import { dealDataApi } from '@/api/deal/data'
import DealCrudPage from '../components/DealCrudPage.vue'

defineOptions({ name: 'DealDataMining' })

type LogLevel = 'info' | 'success' | 'warning' | 'error'

interface SearchLog {
  id: number
  time: string
  level: LogLevel
  title: string
  detail?: string
}

const searchScopes = [
  { label: '综合', value: 'all' },
  { label: '公司基础信息', value: 'company' },
  { label: '招投标/成交', value: 'tender' },
  { label: '新闻公告', value: 'news' },
  { label: '官网信息', value: 'official' }
]

const ruleTargets = [
  { label: '甲方情报', value: 'buyer_intel' },
  { label: '采集结果', value: 'crawler_result' },
  { label: '历史项目', value: 'history_project' },
  { label: '向量入库', value: 'vector_document' }
]

const cleaningRuleOptions = [
  { label: '去重合并', value: 'dedupe' },
  { label: '正文净化', value: 'text_clean' },
  { label: '字段映射', value: 'field_mapping' },
  { label: '证据截取', value: 'evidence_slice' },
  { label: '标签归一', value: 'tag_normalize' }
]

const infoTypeLabels: Record<string, string> = {
  tender_award: '招投标/成交',
  company_profile: '公司基础信息',
  news_notice: '新闻公告',
  search_result: '搜索结果'
}

const searchForm = reactive({
  buyer_keyword: '',
  search_scope: 'all',
  result_limit: 5,
  crawl_depth: 1,
  use_model_extract: true,
  model_deployment_id: undefined as number | undefined,
  manual_urls: ''
})

const cleaningForm = reactive({
  target_type: 'buyer_intel',
  rule_version: 'v1',
  enabled_rules: ['dedupe', 'text_clean', 'field_mapping'],
  chunk_size: 800,
  chunk_overlap: 120,
  confidence_threshold: 0.6,
  persist_to_vector: true,
  notes: ''
})

const rightPanelTab = ref('visual')
const activeDataTab = ref('buyer-search')
const vectorTab = ref('collections')
const searchLoading = ref(false)
const modelLoading = ref(false)
const refreshKey = ref(0)
const searchResult = ref<any>()
const modelDeployments = ref<any[]>([])
const searchLogs = ref<SearchLog[]>([
  {
    id: 1,
    time: '--:--:--',
    level: 'info',
    title: '等待搜索',
    detail: '输入甲方关键词后，左侧会实时记录搜索、采集、清洗和入库状态。'
  }
])
let logSeed = 1

const latestIntelRows = computed(() => searchResult.value?.buyer_intel_records || [])
const latestResults = computed(() => searchResult.value?.results || [])
const latestTask = computed(() => searchResult.value?.task)

const modelOptions = computed(() => {
  const rows = modelDeployments.value.filter((item) => item.status !== 0 && item.enabled !== 0)
  return rows.length
    ? rows
    : [{ id: 0, model_code: 'default', model_name: '默认模型', model_type: 'chat' }]
})

const selectedModel = computed(() =>
  modelOptions.value.find((item) => item.id === searchForm.model_deployment_id)
)

const currentScopeLabel = computed(
  () => searchScopes.find((item) => item.value === searchForm.search_scope)?.label || '综合'
)

const currentTargetLabel = computed(
  () => ruleTargets.find((item) => item.value === cleaningForm.target_type)?.label || '甲方情报'
)

const confidencePercent = computed(() => {
  const rows = latestIntelRows.value
  if (!rows.length) return 0
  const total = rows.reduce((sum, row) => sum + toPercent(row.confidence_score), 0)
  return Math.round(total / rows.length)
})

const typeStats = computed(() => {
  const bucket = new Map<string, number>()
  latestIntelRows.value.forEach((row) => {
    const key = row.info_type || 'search_result'
    bucket.set(key, (bucket.get(key) || 0) + 1)
  })
  if (!bucket.size && latestResults.value.length) {
    latestResults.value.forEach((row) => {
      const key = row.source_category || 'search_result'
      bucket.set(key, (bucket.get(key) || 0) + 1)
    })
  }
  return [...bucket.entries()].map(([name, value]) => ({
    name: infoTypeLabels[name] || name,
    value
  }))
})

const sourceStats = computed(() => {
  const bucket = new Map<string, number>()
  latestResults.value.forEach((row) => {
    const host = hostFromUrl(row.url)
    bucket.set(host, (bucket.get(host) || 0) + 1)
  })
  return [...bucket.entries()]
    .map(([name, value]) => ({ name, value }))
    .sort((a, b) => b.value - a.value)
    .slice(0, 6)
})

const resultProgress = computed(() => {
  const count = latestResults.value.length || Number(latestTask.value?.result_count || 0)
  return Math.min(100, Math.round((count / Math.max(searchForm.result_limit, 1)) * 100))
})

const summaryCards = computed(() => [
  {
    label: '采集结果',
    value: latestResults.value.length || latestTask.value?.result_count || 0,
    suffix: '条',
    icon: 'ri:database-2-line',
    tone: 'blue'
  },
  {
    label: '情报记录',
    value: latestIntelRows.value.length,
    suffix: '条',
    icon: 'ri:radar-line',
    tone: 'green'
  },
  {
    label: '平均置信度',
    value: confidencePercent.value,
    suffix: '%',
    icon: 'ri:shield-check-line',
    tone: 'orange'
  },
  {
    label: '来源站点',
    value: sourceStats.value.length,
    suffix: '个',
    icon: 'ri:global-line',
    tone: 'purple'
  }
])

const typeDistributionOptions = computed<EChartsOption>(() => ({
  color: ['#2563eb', '#16a34a', '#f59e0b', '#7c3aed', '#ef4444'],
  tooltip: { trigger: 'item' },
  legend: {
    bottom: 0,
    itemWidth: 10,
    itemHeight: 10,
    textStyle: { color: '#606266', fontSize: 12 }
  },
  series: [
    {
      name: '情报类型',
      type: 'pie',
      radius: ['50%', '72%'],
      center: ['50%', '42%'],
      label: {
        formatter: '{b}\n{c}条',
        color: '#303133',
        fontSize: 12
      },
      labelLine: { length: 12, length2: 8 },
      itemStyle: {
        borderColor: '#fff',
        borderWidth: 2
      },
      data: typeStats.value.length ? typeStats.value : [{ name: '暂无数据', value: 1 }]
    }
  ]
}))

const confidenceOptions = computed<EChartsOption>(() => {
  const rows = latestIntelRows.value.slice(0, 8)
  return {
    color: ['#2563eb'],
    tooltip: { trigger: 'axis' },
    grid: { left: 36, right: 18, top: 24, bottom: 54, containLabel: true },
    xAxis: {
      type: 'category',
      data: rows.map((row, index) => row.title || `结果${index + 1}`),
      axisLabel: {
        color: '#606266',
        interval: 0,
        overflow: 'truncate',
        width: 86
      },
      axisLine: { lineStyle: { color: '#dcdfe6' } }
    },
    yAxis: {
      type: 'value',
      min: 0,
      max: 100,
      axisLabel: { color: '#606266', formatter: '{value}%' },
      splitLine: { lineStyle: { color: '#ebeef5' } }
    },
    series: [
      {
        name: '置信度',
        type: 'bar',
        barWidth: 18,
        itemStyle: {
          borderRadius: [5, 5, 0, 0],
          color: {
            type: 'linear',
            x: 0,
            y: 0,
            x2: 0,
            y2: 1,
            colorStops: [
              { offset: 0, color: '#60a5fa' },
              { offset: 1, color: '#2563eb' }
            ]
          }
        },
        data: rows.map((row) => toPercent(row.confidence_score))
      }
    ]
  }
})

const sourceOptions = computed<EChartsOption>(() => ({
  color: ['#16a34a'],
  tooltip: { trigger: 'axis' },
  grid: { left: 28, right: 18, top: 20, bottom: 28, containLabel: true },
  xAxis: {
    type: 'value',
    minInterval: 1,
    axisLabel: { color: '#606266' },
    splitLine: { lineStyle: { color: '#ebeef5' } }
  },
  yAxis: {
    type: 'category',
    data: sourceStats.value.map((item) => item.name),
    axisLabel: { color: '#606266', overflow: 'truncate', width: 120 },
    axisLine: { lineStyle: { color: '#dcdfe6' } }
  },
  series: [
    {
      name: '结果数',
      type: 'bar',
      barWidth: 14,
      itemStyle: { borderRadius: [0, 5, 5, 0] },
      data: sourceStats.value.map((item) => item.value)
    }
  ]
}))

const pipelineOptions = computed<EChartsOption>(() => ({
  color: ['#7c3aed'],
  tooltip: { trigger: 'axis' },
  grid: { left: 26, right: 18, top: 18, bottom: 30, containLabel: true },
  xAxis: {
    type: 'category',
    data: ['搜索', '采集', '抽取', '清洗'],
    axisLabel: { color: '#606266' },
    axisLine: { lineStyle: { color: '#dcdfe6' } }
  },
  yAxis: {
    type: 'value',
    minInterval: 1,
    axisLabel: { color: '#606266' },
    splitLine: { lineStyle: { color: '#ebeef5' } }
  },
  series: [
    {
      type: 'line',
      smooth: true,
      symbolSize: 7,
      areaStyle: { color: 'rgba(124, 58, 237, .12)' },
      data: [
        searchLoading.value ? searchForm.result_limit : latestResults.value.length,
        latestResults.value.length,
        latestIntelRows.value.length,
        latestIntelRows.value.length ? latestIntelRows.value.length : 0
      ]
    }
  ]
}))

const visibleLogs = computed(() => searchLogs.value.slice(-8))
const activeLogId = computed(() => visibleLogs.value[visibleLogs.value.length - 1]?.id)

const appendLog = (level: LogLevel, title: string, detail?: string) => {
  searchLogs.value.push({
    id: ++logSeed,
    time: new Date().toLocaleTimeString('zh-CN', { hour12: false }),
    level,
    title,
    detail
  })
}

const resetLogs = () => {
  logSeed = 0
  searchLogs.value = []
}

const toPercent = (value: any) => {
  const number = Number(value)
  if (!Number.isFinite(number)) return 0
  return Math.round(number <= 1 ? number * 100 : number)
}

const hostFromUrl = (value: string) => {
  try {
    return new URL(value).host || '未知来源'
  } catch {
    return value ? '手工/内部来源' : '未知来源'
  }
}

const modelDeploymentLabel = (deployment: any) => {
  if (!deployment) return '默认模型'
  const name = deployment.model_name || deployment.model_code || `模型 #${deployment.id}`
  const code =
    deployment.model_code && deployment.model_code !== name ? ` / ${deployment.model_code}` : ''
  return `${name}${code}`
}

const loadModelDeployments = async () => {
  if (modelLoading.value) return
  modelLoading.value = true
  try {
    const res = await dealAgentConfigApi.list('model-deployments', {
      page: 1,
      limit: 300,
      status: 1,
      v_order_field: 'sort'
    })
    modelDeployments.value = res.data || []
    if (searchForm.model_deployment_id === undefined && modelOptions.value[0]) {
      searchForm.model_deployment_id = modelOptions.value[0].id
    }
  } catch {
    if (searchForm.model_deployment_id === undefined) {
      searchForm.model_deployment_id = 0
    }
  } finally {
    modelLoading.value = false
  }
}

const formatScopeDetail = () =>
  `${currentScopeLabel.value} / ${searchForm.result_limit}条 / 深度${searchForm.crawl_depth}`

const formatRuleDetail = () =>
  `${currentTargetLabel.value}，启用${cleaningForm.enabled_rules.length}项规则，阈值${Math.round(
    cleaningForm.confidence_threshold * 100
  )}%`

const runBuyerSearch = async () => {
  const keyword = searchForm.buyer_keyword.trim()
  if (!keyword) {
    ElMessage.warning('请输入甲方关键词')
    return
  }

  resetLogs()
  appendLog('info', '搜索任务已创建', `关键词：${keyword}；范围：${formatScopeDetail()}`)
  appendLog(
    'info',
    '模型选择已确认',
    searchForm.use_model_extract
      ? `抽取模型：${modelDeploymentLabel(selectedModel.value)}`
      : '模型抽取关闭，本次仅执行采集与规则清洗。'
  )
  appendLog('info', '清洗规则已载入', formatRuleDetail())
  if (searchForm.manual_urls.trim()) {
    appendLog('info', '检测到手工 URL', '优先按左侧录入链接进行采集。')
  }

  searchLoading.value = true
  try {
    appendLog('info', '提交搜索请求', '正在调用数据挖掘接口，请稍候。')
    const res = await dealDataApi.miningSearch({
      ...searchForm,
      model_code: selectedModel.value?.model_code,
      model_name: selectedModel.value?.model_name,
      model_deployment_id: searchForm.model_deployment_id || undefined,
      manual_urls: searchForm.manual_urls,
      cleaning_options: { ...cleaningForm }
    })
    searchResult.value = res.data
    refreshKey.value += 1
    rightPanelTab.value = 'results'
    activeDataTab.value = 'buyer-search'
    appendLog(
      res.data?.degraded ? 'warning' : 'success',
      res.data?.degraded ? '搜索适配器降级' : '搜索采集完成',
      res.data?.message || `采集 ${res.data?.results?.length || 0} 条结果`
    )
    appendLog(
      'success',
      '结构化抽取完成',
      `生成 ${res.data?.buyer_intel_records?.length || 0} 条甲方情报。`
    )
    appendLog('info', '右侧数据已刷新', '可查看概览图表、命中结果和明细表。')
    if (res.data?.degraded) {
      ElMessage.warning(res.data?.message || '已使用降级采集')
    } else {
      ElMessage.success('采集任务已完成')
    }
  } catch (error: any) {
    appendLog('error', '搜索任务失败', error?.message || '接口调用异常，请检查服务日志。')
    ElMessage.error(error?.message || '搜索任务失败')
  } finally {
    searchLoading.value = false
  }
}

onMounted(() => {
  loadModelDeployments()
})
</script>

<template>
  <div class="mining-workbench">
    <aside class="mining-left">
      <section class="side-panel">
        <div class="panel-title">
          <div>
            <span>数据挖掘</span>
            <strong>搜索控制台</strong>
          </div>
          <ElTag :type="searchLoading ? 'warning' : latestTask ? 'success' : 'info'" size="small">
            {{ searchLoading ? '搜索中' : latestTask ? '已完成' : '待搜索' }}
          </ElTag>
        </div>

        <ElForm label-position="top" class="left-form">
          <ElFormItem label="甲方关键词">
            <ElInput
              v-model="searchForm.buyer_keyword"
              clearable
              placeholder="输入公司名、集团名或采购主体"
              @keyup.enter="runBuyerSearch"
            />
          </ElFormItem>

          <div class="form-row search-options">
            <ElFormItem label="搜索范围">
              <ElSelect v-model="searchForm.search_scope" class="full-input">
                <ElOption
                  v-for="scope in searchScopes"
                  :key="scope.value"
                  :label="scope.label"
                  :value="scope.value"
                />
              </ElSelect>
            </ElFormItem>
            <ElFormItem label="结果数">
              <ElInputNumber
                v-model="searchForm.result_limit"
                :min="1"
                :max="20"
                controls-position="right"
                class="full-input"
              />
            </ElFormItem>
            <ElFormItem label="采集深度">
              <ElInputNumber
                v-model="searchForm.crawl_depth"
                :min="0"
                :max="3"
                controls-position="right"
                class="full-input"
              />
            </ElFormItem>
          </div>

          <div class="form-row model-row">
            <ElFormItem label="模型抽取" class="inline-form-item">
              <div class="switch-line">
                <ElSwitch v-model="searchForm.use_model_extract" />
                <span>{{ searchForm.use_model_extract ? '开启' : '关闭' }}</span>
              </div>
            </ElFormItem>
            <ElFormItem label="模型选择" class="model-picker-item">
              <ElSelect
                v-model="searchForm.model_deployment_id"
                class="full-input"
                filterable
                :loading="modelLoading"
                :disabled="!searchForm.use_model_extract"
                @visible-change="(visible) => visible && loadModelDeployments()"
              >
                <ElOption
                  v-for="model in modelOptions"
                  :key="model.id || model.model_code"
                  :label="modelDeploymentLabel(model)"
                  :value="model.id"
                />
              </ElSelect>
            </ElFormItem>
          </div>

          <ElFormItem label="手工 URL" class="compact-form-item">
            <ElInput
              v-model="searchForm.manual_urls"
              type="textarea"
              :rows="2"
              resize="vertical"
              class="compact-textarea"
              placeholder="每行一个 URL；填写后优先采集这些链接"
            />
          </ElFormItem>
        </ElForm>

        <BaseButton
          type="primary"
          class="run-button"
          :loading="searchLoading"
          @click="runBuyerSearch"
        >
          开始搜索
        </BaseButton>
      </section>

      <section class="side-panel">
        <div class="panel-title compact">
          <div>
            <span>清洗规则</span>
            <strong>左侧配置</strong>
          </div>
          <Icon icon="ri:filter-3-line" :size="20" />
        </div>

        <ElForm label-position="top" class="left-form">
          <div class="form-row">
            <ElFormItem label="目标数据">
              <ElSelect v-model="cleaningForm.target_type" class="full-input">
                <ElOption
                  v-for="target in ruleTargets"
                  :key="target.value"
                  :label="target.label"
                  :value="target.value"
                />
              </ElSelect>
            </ElFormItem>
            <ElFormItem label="版本">
              <ElInput v-model="cleaningForm.rule_version" clearable />
            </ElFormItem>
          </div>

          <ElFormItem label="启用规则">
            <ElCheckboxGroup v-model="cleaningForm.enabled_rules" class="rule-checks">
              <ElCheckbox v-for="rule in cleaningRuleOptions" :key="rule.value" :label="rule.value">
                {{ rule.label }}
              </ElCheckbox>
            </ElCheckboxGroup>
          </ElFormItem>

          <div class="form-row dense-three">
            <ElFormItem label="切块">
              <ElInputNumber
                v-model="cleaningForm.chunk_size"
                :min="200"
                :max="3000"
                :step="100"
                controls-position="right"
                class="full-input"
              />
            </ElFormItem>
            <ElFormItem label="重叠">
              <ElInputNumber
                v-model="cleaningForm.chunk_overlap"
                :min="0"
                :max="600"
                :step="20"
                controls-position="right"
                class="full-input"
              />
            </ElFormItem>
            <ElFormItem label="阈值">
              <ElInputNumber
                v-model="cleaningForm.confidence_threshold"
                :min="0"
                :max="1"
                :step="0.05"
                :precision="2"
                controls-position="right"
                class="full-input"
              />
            </ElFormItem>
          </div>

          <ElFormItem label="同步向量入库">
            <div class="switch-line">
              <ElSwitch v-model="cleaningForm.persist_to_vector" />
              <span>{{ cleaningForm.persist_to_vector ? '清洗后入库' : '仅保留结果' }}</span>
            </div>
          </ElFormItem>
        </ElForm>
      </section>

      <section class="side-panel log-panel">
        <div class="panel-title compact">
          <div>
            <span>运行日志</span>
            <strong>{{ searchLoading ? '搜索进行中' : '最近一次搜索' }}</strong>
          </div>
          <Icon icon="ri:terminal-box-line" :size="22" />
        </div>

        <div class="log-list">
          <div
            v-for="log in visibleLogs"
            :key="log.id"
            class="log-item"
            :class="[`is-${log.level}`, { active: searchLoading && log.id === activeLogId }]"
          >
            <span class="log-dot"></span>
            <div>
              <div class="log-head">
                <strong>{{ log.title }}</strong>
                <span>{{ log.time }}</span>
              </div>
              <p v-if="log.detail">{{ log.detail }}</p>
            </div>
          </div>
        </div>
      </section>
    </aside>

    <main class="mining-right">
      <ContentWrap>
        <div class="right-header compact">
          <div>
            <div class="mining-kicker">数据看板</div>
            <h2>数据挖掘结果</h2>
            <p>可视化、搜索命中和明细数据集中在同一个工作区内切换。</p>
          </div>
          <div class="header-progress">
            <span>目标完成度</span>
            <ElProgress :percentage="resultProgress" :stroke-width="10" />
          </div>
        </div>

        <ElAlert
          v-if="searchResult?.message"
          :type="searchResult?.degraded ? 'warning' : 'success'"
          :title="searchResult.message"
          show-icon
          :closable="false"
          class="search-alert"
        />

        <div class="summary-grid">
          <div
            v-for="card in summaryCards"
            :key="card.label"
            class="summary-item"
            :class="card.tone"
          >
            <div class="summary-icon">
              <Icon :icon="card.icon" :size="20" />
            </div>
            <div>
              <span>{{ card.label }}</span>
              <strong
                >{{ card.value }}<em>{{ card.suffix }}</em></strong
              >
            </div>
          </div>
        </div>

        <ElTabs v-model="rightPanelTab" class="result-switch-tabs">
          <ElTabPane label="可视化概览" name="visual">
            <div class="chart-grid compact">
              <section class="chart-panel">
                <div class="chart-title">情报类型分布</div>
                <Echart :options="typeDistributionOptions" height="190px" />
              </section>
              <section class="chart-panel">
                <div class="chart-title">置信度排行</div>
                <Echart :options="confidenceOptions" height="190px" />
              </section>
              <section class="chart-panel">
                <div class="chart-title">来源站点 Top</div>
                <Echart :options="sourceOptions" height="180px" />
              </section>
              <section class="chart-panel">
                <div class="chart-title">搜索处理链路</div>
                <Echart :options="pipelineOptions" height="180px" />
              </section>
            </div>
          </ElTabPane>

          <ElTabPane label="本次结果" name="results">
            <div class="latest-section compact">
              <div class="section-head">
                <div>
                  <h3>本次命中</h3>
                  <p>刚搜索回来的结构化情报，用于快速判断搜索和清洗规则是否需要调整。</p>
                </div>
                <ElTag v-if="latestTask" size="small">{{ latestTask.task_name }}</ElTag>
              </div>

              <ElTable
                v-if="latestIntelRows.length"
                :data="latestIntelRows"
                border
                stripe
                height="360"
              >
                <ElTableColumn prop="title" label="标题" min-width="260" show-overflow-tooltip />
                <ElTableColumn prop="company_name" label="公司" width="160" show-overflow-tooltip />
                <ElTableColumn prop="info_type" label="类型" width="130">
                  <template #default="{ row }">
                    <ElTag size="small">{{ infoTypeLabels[row.info_type] || row.info_type }}</ElTag>
                  </template>
                </ElTableColumn>
                <ElTableColumn prop="confidence_score" label="置信度" width="100">
                  <template #default="{ row }">{{ toPercent(row.confidence_score) }}%</template>
                </ElTableColumn>
                <ElTableColumn
                  prop="source_url"
                  label="来源"
                  min-width="220"
                  show-overflow-tooltip
                />
              </ElTable>
              <ElEmpty v-else description="暂无本次搜索数据，请先在左侧开始搜索" />
            </div>
          </ElTabPane>

          <ElTabPane label="数据明细" name="detail">
            <div class="data-tabs compact">
              <ElTabs v-model="activeDataTab">
                <ElTabPane label="甲方情报" name="buyer-search">
                  <DealCrudPage :key="`intel-${refreshKey}`" resource="buyer-intel-records" />
                </ElTabPane>

                <ElTabPane label="采集结果" name="crawler-results">
                  <DealCrudPage :key="`results-${refreshKey}`" resource="crawler-results" />
                </ElTabPane>

                <ElTabPane label="历史项目" name="history-projects">
                  <DealCrudPage resource="history-projects" />
                </ElTabPane>

                <ElTabPane label="向量库" name="vector-store">
                  <ElTabs v-model="vectorTab" class="inner-tabs">
                    <ElTabPane label="向量集合" name="collections">
                      <DealCrudPage resource="vector-collections" />
                    </ElTabPane>
                    <ElTabPane label="文档入库" name="documents">
                      <DealCrudPage resource="vector-documents" />
                    </ElTabPane>
                  </ElTabs>
                </ElTabPane>
              </ElTabs>
            </div>
          </ElTabPane>
        </ElTabs>
      </ContentWrap>
    </main>
  </div>
</template>

<style scoped lang="less">
:global(.dw-main-body:has(.mining-workbench)) {
  overflow-y: hidden;
}

:global(.dw-page-frame:has(.mining-workbench)) {
  display: flex;
  height: 100%;
  min-height: 0;
  overflow: hidden;
}

.mining-workbench {
  display: flex;
  width: 100%;
  height: 100%;
  min-height: 0;
  flex: 1;
  gap: 14px;
  align-items: stretch;
  overflow: hidden;
}

.mining-left {
  position: relative;
  display: flex;
  width: clamp(320px, 25vw, 360px);
  height: 100%;
  min-height: 0;
  flex: 0 0 clamp(320px, 25vw, 360px);
  flex-direction: column;
  gap: 10px;
  overflow-x: hidden;
  overflow-y: auto;
  padding-right: 4px;
  scrollbar-gutter: stable;
}

.side-panel {
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 8px;
  background: var(--el-bg-color);
  padding: 10px;
  box-shadow: 0 6px 18px rgba(20, 42, 90, 0.05);
}

.panel-title,
.right-header,
.section-head {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  align-items: flex-start;
}

.panel-title {
  margin-bottom: 8px;

  span {
    display: block;
    color: var(--el-color-primary);
    font-size: 12px;
    font-weight: 650;
    line-height: 1.5;
  }

  strong {
    display: block;
    color: var(--el-text-color-primary);
    font-size: 16px;
    line-height: 1.4;
  }
}

.panel-title.compact {
  margin-bottom: 8px;

  strong {
    font-size: 15px;
  }
}

.left-form {
  :deep(.el-form-item) {
    margin-bottom: 6px;
  }

  :deep(.el-form-item__label) {
    padding-bottom: 2px;
    font-size: 12px;
    line-height: 18px;
  }
}

.form-row {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
  gap: 8px;
}

.form-row.search-options {
  grid-template-columns: minmax(0, 1.15fr) minmax(72px, 0.72fr) minmax(72px, 0.72fr);
}

.form-row.dense-three {
  grid-template-columns: repeat(3, minmax(0, 1fr));
}

.form-row.model-row {
  grid-template-columns: minmax(88px, 0.62fr) minmax(0, 1.38fr);
}

.full-input,
.run-button {
  width: 100%;
}

.run-button {
  height: 34px;
}

.switch-line {
  display: flex;
  min-height: 28px;
  align-items: center;
  gap: 8px;
  color: var(--el-text-color-secondary);
  font-size: 12px;
}

.inline-form-item {
  margin-bottom: 4px !important;
}

.model-picker-item {
  margin-bottom: 4px !important;
}

.compact-form-item {
  margin-bottom: 6px !important;
}

.compact-textarea {
  :deep(.el-textarea__inner) {
    min-height: 58px !important;
    max-height: 76px;
  }
}

.rule-checks {
  display: grid;
  grid-template-columns: repeat(2, minmax(92px, 1fr));
  gap: 4px 10px;
  overflow: visible;

  :deep(.el-checkbox) {
    display: flex;
    min-width: 0;
    height: 24px;
    align-items: center;
    margin-right: 0;
  }

  :deep(.el-checkbox__label) {
    overflow: hidden;
    padding-left: 6px;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
}

.log-panel {
  padding-bottom: 12px;
}

.log-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
  overflow: visible;
  padding-right: 2px;
}

.log-item {
  display: grid;
  grid-template-columns: 10px minmax(0, 1fr);
  gap: 8px;
  border-radius: 7px;
  padding: 6px 8px;
  background: var(--el-fill-color-lighter);

  p {
    display: -webkit-box;
    overflow: hidden;
    margin: 4px 0 0;
    color: var(--el-text-color-secondary);
    font-size: 12px;
    line-height: 1.5;
    -webkit-box-orient: vertical;
    -webkit-line-clamp: 2;
  }
}

.log-item.active {
  box-shadow: inset 0 0 0 1px rgba(37, 99, 235, 0.18);
}

.log-dot {
  width: 8px;
  height: 8px;
  margin-top: 6px;
  border-radius: 50%;
  background: var(--el-color-info);
}

.log-head {
  display: flex;
  justify-content: space-between;
  gap: 8px;
  align-items: center;

  strong {
    color: var(--el-text-color-primary);
    font-size: 13px;
  }

  span {
    color: var(--el-text-color-placeholder);
    font-size: 12px;
  }
}

.log-item.is-success .log-dot {
  background: var(--el-color-success);
}

.log-item.is-warning .log-dot {
  background: var(--el-color-warning);
}

.log-item.is-error .log-dot {
  background: var(--el-color-danger);
}

.mining-right {
  display: flex;
  min-width: 0;
  min-height: 0;
  flex: 1 1 auto;
  overflow: hidden;

  :deep(.v-content-wrap) {
    width: 100%;
    min-height: 0;
    overflow: hidden;
  }

  :deep(.v-content-wrap > .el-card__body) {
    display: flex;
    height: 100%;
    min-height: 0;
    flex-direction: column;
    overflow: hidden;
  }

  :deep(.v-content-wrap > .el-card__body > div) {
    display: flex;
    height: 100%;
    min-height: 0;
    flex-direction: column;
    overflow: hidden;
  }
}

.mining-kicker {
  color: var(--el-color-primary);
  font-size: 13px;
  font-weight: 650;
  line-height: 1.4;
}

h2,
h3 {
  margin: 2px 0 0;
  color: var(--el-text-color-primary);
  font-weight: 700;
  line-height: 1.3;
}

h2 {
  font-size: 19px;
}

h3 {
  font-size: 16px;
}

.right-header p,
.section-head p {
  margin: 3px 0 0;
  color: var(--el-text-color-secondary);
  font-size: 13px;
  line-height: 1.5;
}

.right-header.compact {
  align-items: center;
}

.header-progress {
  width: 220px;

  span {
    display: block;
    margin-bottom: 8px;
    color: var(--el-text-color-secondary);
    font-size: 12px;
  }
}

.search-alert {
  margin-top: 10px;
}

.summary-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 10px;
  margin-top: 12px;
}

.summary-item {
  display: flex;
  min-height: 64px;
  align-items: center;
  gap: 10px;
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 8px;
  padding: 10px;
  background: var(--el-fill-color-blank);

  span {
    display: block;
    color: var(--el-text-color-secondary);
    font-size: 12px;
  }

  strong {
    display: block;
    margin-top: 3px;
    color: var(--el-text-color-primary);
    font-size: 20px;
    line-height: 1;
  }

  em {
    margin-left: 3px;
    color: var(--el-text-color-secondary);
    font-size: 12px;
    font-style: normal;
  }
}

.summary-icon {
  display: grid;
  width: 34px;
  height: 34px;
  flex: 0 0 auto;
  place-items: center;
  border-radius: 8px;
  color: #fff;
  background: #2563eb;
}

.summary-item.green .summary-icon {
  background: #16a34a;
}

.summary-item.orange .summary-icon {
  background: #f59e0b;
}

.summary-item.purple .summary-icon {
  background: #7c3aed;
}

.result-switch-tabs {
  display: flex;
  min-height: 0;
  flex: 1;
  flex-direction: column;
  margin-top: 10px;
  overflow: hidden;

  :deep(.el-tabs__header) {
    flex: 0 0 auto;
    margin-bottom: 10px;
  }

  :deep(.el-tabs__content) {
    min-height: 0;
    flex: 1;
    overflow: hidden;
  }

  :deep(.el-tab-pane) {
    height: 100%;
    min-height: 0;
    overflow: hidden;
  }
}

.chart-grid {
  display: grid;
  height: 100%;
  min-height: 0;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  grid-template-rows: repeat(2, minmax(0, 1fr));
  gap: 10px;
}

.chart-grid.compact {
  margin-top: 0;
}

.chart-panel {
  display: flex;
  min-width: 0;
  min-height: 0;
  flex-direction: column;
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 8px;
  padding: 10px;
  background: var(--el-fill-color-blank);
}

.chart-title {
  color: var(--el-text-color-primary);
  font-size: 13px;
  font-weight: 650;
}

.latest-section {
  min-width: 0;
  min-height: 0;
  overflow: hidden;
}

.section-head {
  margin-bottom: 10px;
  align-items: center;
}

.data-tabs {
  height: 100%;
  min-height: 0;
  margin-top: 0;
  overflow: hidden;
}

.data-tabs.compact {
  :deep(.el-tabs__header) {
    margin-bottom: 8px;
  }

  :deep(.deal-page-header) {
    margin-bottom: 10px;
  }

  :deep(.deal-page-header h2) {
    font-size: 18px;
  }

  :deep(.deal-page-header p) {
    font-size: 13px;
  }

  :deep(.deal-table .el-table__cell) {
    padding: 6px 0;
  }

  :deep(.deal-pagination) {
    margin-top: 10px;
  }
}

.inner-tabs {
  min-width: 0;
  min-height: 0;
}

@media (max-width: 1280px) {
  :global(.dw-main-body:has(.mining-workbench)) {
    overflow-y: auto;
  }

  :global(.dw-page-frame:has(.mining-workbench)) {
    display: block;
    height: auto;
    min-height: 100%;
    overflow: visible;
  }

  .mining-workbench {
    height: auto;
    min-height: 100%;
    flex-direction: column;
    overflow: visible;
  }

  .mining-left {
    position: static;
    display: grid;
    width: 100%;
    height: auto;
    max-height: none;
    flex: none;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    overflow: visible;
    padding-right: 0;
  }

  .mining-right {
    min-height: 640px;
    overflow: visible;
  }

  .log-panel {
    grid-column: 1 / -1;
  }
}

@media (max-width: 920px) {
  .summary-grid,
  .chart-grid,
  .mining-left {
    grid-template-columns: 1fr;
  }

  .right-header,
  .section-head {
    flex-direction: column;
    align-items: stretch;
  }

  .header-progress {
    width: 100%;
  }
}

@media (max-width: 560px) {
  .form-row,
  .rule-checks {
    grid-template-columns: 1fr;
  }
}
</style>
