<script setup lang="ts">
import { computed, nextTick, reactive, ref, unref, watch } from 'vue'
import {
  ElDialog,
  ElForm,
  ElFormItem,
  ElInput,
  ElInputNumber,
  ElMessage,
  ElMessageBox,
  ElOption,
  ElPagination,
  ElSelect,
  ElSwitch,
  ElTable,
  ElTableColumn,
  ElTag
} from 'element-plus'
import { ContentWrap } from '@/components/ContentWrap'
import { BaseButton } from '@/components/Button'
import { dealAgentConfigApi } from '@/api/deal/agentConfig'
import { dealBuyerConfigApi } from '@/api/deal/buyerConfig'
import { dealDataApi } from '@/api/deal/data'
import { DealCrudApi } from '@/api/deal/shared'
import { dealSystemApi } from '@/api/deal/system'
import { dealVendorConfigApi } from '@/api/deal/vendorConfig'
import { dealWorkbenchApi } from '@/api/deal/workbench'
import { DealApiModule, DealFieldConfig, getDealPageConfig } from '../config/pageConfigs'

defineOptions({
  name: 'DealCrudPage'
})

const props = defineProps<{
  resource: string
}>()

const apiMap: Record<DealApiModule, DealCrudApi> = {
  data: dealDataApi,
  vendorConfig: dealVendorConfigApi,
  buyerConfig: dealBuyerConfigApi,
  agentConfig: dealAgentConfigApi,
  workbench: dealWorkbenchApi,
  system: dealSystemApi
}

const config = computed(() => getDealPageConfig(props.resource))
const api = computed(() => apiMap[config.value.apiModule])
const loading = ref(false)
const saveLoading = ref(false)
const dataList = ref<any[]>([])
const total = ref(0)
const currentPage = ref(1)
const pageSize = ref(10)
const keyword = ref('')
const dialogVisible = ref(false)
const dialogTitle = ref('')
const actionType = ref<'add' | 'edit'>('add')
const formData = reactive<Record<string, any>>({})

const normalizeJson = (value: any) => {
  if (value === null || value === undefined || value === '') return ''
  if (typeof value === 'string') return value
  return JSON.stringify(value, null, 2)
}

const displayValue = (row: any, field: DealFieldConfig) => {
  const value = row[field.field]
  if (value === null || value === undefined || value === '') return '-'
  if (field.type === 'json') return normalizeJson(value).replace(/\s+/g, ' ').slice(0, 120)
  if (field.type === 'select' && field.options?.length) {
    return field.options.find((item) => item.value === value)?.label || value
  }
  return value
}

const resetForm = () => {
  Object.keys(formData).forEach((key) => delete formData[key])
  config.value.formFields.forEach((field) => {
    formData[field.field] = field.type === 'number' ? undefined : field.type === 'switch' ? 1 : ''
  })
}

const fillForm = (row: any) => {
  resetForm()
  formData.id = row.id
  config.value.formFields.forEach((field) => {
    const value = row[field.field]
    formData[field.field] = field.type === 'json' ? normalizeJson(value) : value
  })
}

const getList = async () => {
  loading.value = true
  try {
    const res = await api.value.list(props.resource, {
      page: unref(currentPage),
      limit: unref(pageSize),
      keyword: unref(keyword)
    })
    dataList.value = res.data || []
    total.value = res.count || 0
  } finally {
    loading.value = false
  }
}

const search = () => {
  currentPage.value = 1
  getList()
}

const addAction = () => {
  actionType.value = 'add'
  dialogTitle.value = `新增${config.value.title}`
  resetForm()
  dialogVisible.value = true
}

const editAction = (row: any) => {
  actionType.value = 'edit'
  dialogTitle.value = `编辑${config.value.title}`
  fillForm(row)
  dialogVisible.value = true
}

const submit = async () => {
  saveLoading.value = true
  try {
    if (actionType.value === 'add') {
      await api.value.create(props.resource, formData)
      ElMessage.success('新增成功')
    } else {
      await api.value.update(props.resource, formData)
      ElMessage.success('更新成功')
    }
    dialogVisible.value = false
    getList()
  } finally {
    saveLoading.value = false
  }
}

const delData = async (row: any) => {
  await ElMessageBox.confirm(`确认删除「${row.name || row.title || row.id}」？`, '删除确认', {
    type: 'warning'
  })
  await api.value.remove(props.resource, [row.id])
  ElMessage.success('删除成功')
  getList()
}

watch(
  () => props.resource,
  async () => {
    currentPage.value = 1
    keyword.value = ''
    await nextTick()
    getList()
  },
  { immediate: true }
)
</script>

<template>
  <ContentWrap>
    <div class="deal-page-header">
      <div>
        <div class="deal-page-kicker">{{ config.module }}</div>
        <h2>{{ config.title }}</h2>
        <p>{{ config.description }}</p>
      </div>
      <div class="deal-page-actions">
        <ElInput
          v-model="keyword"
          clearable
          :placeholder="config.keywordPlaceholder || '搜索关键词'"
          class="deal-search"
          @keyup.enter="search"
          @clear="search"
        />
        <BaseButton type="primary" @click="search">查询</BaseButton>
        <BaseButton type="primary" @click="addAction">新增</BaseButton>
      </div>
    </div>

    <ElTable v-loading="loading" :data="dataList" border stripe class="deal-table">
      <ElTableColumn
        v-for="column in config.columns"
        :key="column.field"
        :prop="column.field"
        :label="column.label"
        :width="column.width"
        show-overflow-tooltip
      >
        <template #default="{ row }">
          <ElTag
            v-if="column.field === 'status' || column.field === 'enabled'"
            :type="row[column.field] === 1 ? 'success' : 'info'"
          >
            {{ displayValue(row, column) }}
          </ElTag>
          <span v-else>{{ displayValue(row, column) }}</span>
        </template>
      </ElTableColumn>
      <ElTableColumn label="操作" fixed="right" width="140">
        <template #default="{ row }">
          <BaseButton type="primary" link size="small" @click="editAction(row)">编辑</BaseButton>
          <BaseButton type="danger" link size="small" @click="delData(row)">删除</BaseButton>
        </template>
      </ElTableColumn>
    </ElTable>

    <div class="deal-pagination">
      <ElPagination
        v-model:current-page="currentPage"
        v-model:page-size="pageSize"
        layout="total, sizes, prev, pager, next"
        :total="total"
        @size-change="getList"
        @current-change="getList"
      />
    </div>
  </ContentWrap>

  <ElDialog v-model="dialogVisible" :title="dialogTitle" width="760px" destroy-on-close>
    <ElForm label-position="top">
      <ElFormItem v-for="field in config.formFields" :key="field.field" :label="field.label">
        <ElInputNumber
          v-if="field.type === 'number'"
          v-model="formData[field.field]"
          class="deal-form-full"
          :precision="2"
          controls-position="right"
        />
        <ElSelect
          v-else-if="field.type === 'select'"
          v-model="formData[field.field]"
          clearable
          filterable
          class="deal-form-full"
        >
          <ElOption
            v-for="option in field.options || []"
            :key="String(option.value)"
            :label="option.label"
            :value="option.value"
          />
        </ElSelect>
        <ElSwitch
          v-else-if="field.type === 'switch'"
          v-model="formData[field.field]"
          :active-value="1"
          :inactive-value="0"
        />
        <ElInput
          v-else-if="field.type === 'textarea' || field.type === 'json'"
          v-model="formData[field.field]"
          type="textarea"
          :rows="field.type === 'json' ? 6 : 4"
          resize="vertical"
        />
        <ElInput v-else v-model="formData[field.field]" clearable />
      </ElFormItem>
    </ElForm>
    <template #footer>
      <BaseButton @click="dialogVisible = false">取消</BaseButton>
      <BaseButton type="primary" :loading="saveLoading" @click="submit">保存</BaseButton>
    </template>
  </ElDialog>
</template>

<style scoped lang="less">
.deal-page-header {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  align-items: flex-start;
  margin-bottom: 16px;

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

.deal-page-actions {
  display: flex;
  gap: 8px;
  align-items: center;
  flex-wrap: wrap;
  justify-content: flex-end;
}

.deal-search {
  width: 260px;
}

.deal-table {
  width: 100%;
}

.deal-pagination {
  display: flex;
  justify-content: flex-end;
  margin-top: 16px;
}

.deal-form-full {
  width: 100%;
}

@media (max-width: 768px) {
  .deal-page-header {
    flex-direction: column;
  }

  .deal-page-actions,
  .deal-search {
    width: 100%;
  }
}
</style>
