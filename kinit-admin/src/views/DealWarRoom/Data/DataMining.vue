<script setup lang="ts">
import { computed, reactive, ref } from 'vue'
import {
  ElAlert,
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
import { ContentWrap } from '@/components/ContentWrap'
import { BaseButton } from '@/components/Button'
import { dealDataApi } from '@/api/deal/data'
import DealCrudPage from '../components/DealCrudPage.vue'

defineOptions({ name: 'DealDataMining' })

const searchScopes = [
  { label: '综合', value: 'all' },
  { label: '公司基础信息', value: 'company' },
  { label: '招投标/成交', value: 'tender' },
  { label: '新闻公告', value: 'news' },
  { label: '官网信息', value: 'official' }
]

const searchForm = reactive({
  buyer_keyword: '',
  search_scope: 'all',
  result_limit: 5,
  crawl_depth: 1,
  use_model_extract: true,
  manual_urls: ''
})

const activeTab = ref('buyer-search')
const vectorTab = ref('collections')
const cleaningTab = ref('rules')
const searchLoading = ref(false)
const refreshKey = ref(0)
const searchResult = ref<any>()

const latestIntelRows = computed(() => searchResult.value?.buyer_intel_records || [])
const latestTask = computed(() => searchResult.value?.task)

const runBuyerSearch = async () => {
  if (!searchForm.buyer_keyword.trim()) {
    ElMessage.warning('请输入甲方关键词')
    return
  }
  searchLoading.value = true
  try {
    const res = await dealDataApi.miningSearch({
      ...searchForm,
      manual_urls: searchForm.manual_urls
    })
    searchResult.value = res.data
    refreshKey.value += 1
    activeTab.value = 'buyer-search'
    if (res.data?.degraded) {
      ElMessage.warning(res.data?.message || '已使用降级采集')
    } else {
      ElMessage.success('采集任务已完成')
    }
  } finally {
    searchLoading.value = false
  }
}
</script>

<template>
  <ContentWrap>
    <div class="mining-header">
      <div>
        <div class="mining-kicker">数据管理</div>
        <h2>数据挖掘</h2>
        <p>甲方关键词搜索、采集、结构化抽取与画像证据沉淀。</p>
      </div>
      <BaseButton type="primary" :loading="searchLoading" @click="runBuyerSearch">开始采集</BaseButton>
    </div>

    <ElForm label-position="top" class="search-grid">
      <ElFormItem label="甲方关键词" class="span-2">
        <ElInput
          v-model="searchForm.buyer_keyword"
          clearable
          placeholder="输入公司名、集团名或采购主体"
          @keyup.enter="runBuyerSearch"
        />
      </ElFormItem>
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
      <ElFormItem label="结果数量">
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
      <ElFormItem label="模型抽取">
        <ElSwitch v-model="searchForm.use_model_extract" />
      </ElFormItem>
      <ElFormItem label="手工 URL" class="span-2">
        <ElInput
          v-model="searchForm.manual_urls"
          type="textarea"
          :rows="3"
          resize="vertical"
          placeholder="每行一个 URL"
        />
      </ElFormItem>
    </ElForm>

    <ElAlert
      v-if="searchResult?.message"
      :type="searchResult?.degraded ? 'warning' : 'success'"
      :title="searchResult.message"
      show-icon
      :closable="false"
      class="search-alert"
    />
  </ContentWrap>

  <div class="mining-tabs">
    <ElTabs v-model="activeTab">
      <ElTabPane label="甲方搜索" name="buyer-search">
        <div v-if="latestTask" class="last-run-panel">
          <div class="last-run-meta">
            <span>任务：{{ latestTask.task_name }}</span>
            <ElTag :type="searchResult?.degraded ? 'warning' : 'success'" size="small">
              {{ searchResult?.provider }}
            </ElTag>
            <span>结果数：{{ latestTask.result_count }}</span>
          </div>
          <ElTable :data="latestIntelRows" border stripe>
            <ElTableColumn prop="title" label="标题" min-width="260" show-overflow-tooltip />
            <ElTableColumn prop="company_name" label="公司" width="180" show-overflow-tooltip />
            <ElTableColumn prop="info_type" label="类型" width="140" show-overflow-tooltip />
            <ElTableColumn prop="confidence_score" label="置信度" width="100" />
            <ElTableColumn prop="source_url" label="来源" min-width="260" show-overflow-tooltip />
          </ElTable>
        </div>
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

      <ElTabPane label="清洗规则" name="cleaning-rules">
        <ElTabs v-model="cleaningTab" class="inner-tabs">
          <ElTabPane label="清洗规则" name="rules">
            <DealCrudPage resource="cleaning-rules" />
          </ElTabPane>
          <ElTabPane label="字段映射" name="field-mapping">
            <DealCrudPage resource="field-mapping-rules" />
          </ElTabPane>
        </ElTabs>
      </ElTabPane>
    </ElTabs>
  </div>
</template>

<style scoped lang="less">
.mining-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
}

.mining-kicker {
  color: var(--el-text-color-secondary);
  font-size: 13px;
  line-height: 1.4;
}

h2 {
  margin: 2px 0 0;
  color: var(--el-text-color-primary);
  font-size: 20px;
  font-weight: 650;
  line-height: 1.3;
}

.mining-header p {
  margin: 4px 0 0;
  color: var(--el-text-color-secondary);
  font-size: 13px;
}

.search-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 0 14px;
  margin-top: 16px;
}

.span-2 {
  grid-column: span 2;
}

.full-input {
  width: 100%;
}

.search-alert {
  margin-top: 4px;
}

.mining-tabs {
  margin-top: 14px;
}

.last-run-panel {
  margin-bottom: 14px;
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 8px;
  background: var(--el-bg-color);
  padding: 12px;
}

.last-run-meta {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px;
  margin-bottom: 10px;
  color: var(--el-text-color-secondary);
  font-size: 13px;
}

.inner-tabs {
  min-width: 0;
}

@media (max-width: 960px) {
  .search-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 640px) {
  .mining-header {
    flex-direction: column;
    align-items: stretch;
  }

  .search-grid {
    grid-template-columns: 1fr;
  }

  .span-2 {
    grid-column: span 1;
  }
}
</style>
