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
const structuredTypes = ['tag-list', 'key-value-list', 'object-list', 'condition-builder']
const conditionOperators = [
  { label: '=', value: '=' },
  { label: '>', value: '>' },
  { label: '<', value: '<' },
  { label: '包含', value: 'contains' },
  { label: '自定义', value: 'custom' }
]

const normalizeJson = (value: any) => {
  if (value === null || value === undefined || value === '') return ''
  if (typeof value === 'string') return value
  return JSON.stringify(value, null, 2)
}

const formatScalar = (value: any) => {
  if (value === null || value === undefined) return ''
  if (typeof value === 'object') return JSON.stringify(value)
  return String(value)
}

const parseScalar = (value: any) => {
  if (value === '' || value === undefined) return null
  if (typeof value !== 'string') return value
  const trimmed = value.trim()
  if (!trimmed) return null
  if (trimmed === 'true') return true
  if (trimmed === 'false') return false
  const numeric = Number(trimmed)
  return Number.isFinite(numeric) && String(numeric) === trimmed ? numeric : trimmed
}

const formatStructuredValue = (value: any) => {
  if (Array.isArray(value)) {
    return (
      value
        .slice(0, 4)
        .map((item) =>
          typeof item === 'object'
            ? Object.values(item)
                .filter((val) => val !== null && val !== undefined && val !== '')
                .join('/')
            : formatScalar(item)
        )
        .filter(Boolean)
        .join('；') || '-'
    )
  }
  if (value && typeof value === 'object') {
    return Object.entries(value)
      .slice(0, 4)
      .map(([key, val]) => `${key}:${formatScalar(val)}`)
      .join('；')
  }
  return formatScalar(value) || '-'
}

const displayValue = (row: any, field: DealFieldConfig) => {
  const value = row[field.field]
  if (value === null || value === undefined || value === '') return '-'
  if (field.type && structuredTypes.includes(field.type)) return formatStructuredValue(value)
  if (field.type === 'json') return normalizeJson(value).replace(/\s+/g, ' ').slice(0, 120)
  if (field.type === 'select' && field.options?.length) {
    return field.options.find((item) => item.value === value)?.label || value
  }
  return value
}

const toList = (value: any): string[] => {
  if (!value) return []
  if (Array.isArray(value)) return value.map((item) => formatScalar(item))
  if (typeof value === 'object') return Object.values(value).map((item) => formatScalar(item))
  return String(value)
    .split(/[、,]/)
    .map((item) => item.trim())
    .filter(Boolean)
}

const toKeyValueRows = (value: any) => {
  if (!value) return [{ key: '', value: '' }]
  if (Array.isArray(value)) return value.map((item, index) => ({ key: String(index + 1), value: formatScalar(item) }))
  if (typeof value === 'object') {
    return Object.entries(value).map(([key, val]) => ({ key, value: formatScalar(val) }))
  }
  return [{ key: 'value', value: String(value) }]
}

const objectFieldsFor = (field: DealFieldConfig) =>
  field.objectFields?.length
    ? field.objectFields
    : [
        { field: 'name', label: '名称', type: 'text' as const },
        { field: 'value', label: '值', type: 'text' as const }
      ]

const toObjectRows = (value: any, field: DealFieldConfig) => {
  const objectFields = objectFieldsFor(field)
  const rows = Array.isArray(value)
    ? value
    : value && typeof value === 'object'
      ? Object.entries(value).map(([key, val]) => ({ name: key, value: formatScalar(val) }))
      : []
  return rows.map((row) => {
    if (row && typeof row === 'object' && !Array.isArray(row)) return { ...row }
    return objectFields.reduce<Record<string, any>>((result, item, index) => {
      result[item.field] = index === 0 ? formatScalar(row) : ''
      return result
    }, {})
  })
}

const toConditionRows = (value: any) => {
  if (!value || typeof value !== 'object') return [{ key: '', operator: '=', value: '' }]
  return Object.entries(value).flatMap(([key, val]) => {
    if (val && typeof val === 'object' && !Array.isArray(val)) {
      const inner = Object.entries(val)
      if (inner.length === 1) {
        return inner.map(([operator, conditionValue]) => ({ key, operator, value: formatScalar(conditionValue) }))
      }
    }
    return [{ key, operator: '=', value: formatScalar(val) }]
  })
}

const fromKeyValueRows = (rows: Array<{ key: string; value: any }>) =>
  rows.reduce<Record<string, any>>((result, row) => {
    if (!row.key) return result
    result[row.key] = parseScalar(row.value)
    return result
  }, {})

const fromObjectRows = (rows: Array<Record<string, any>>, field: DealFieldConfig) =>
  rows
    .map((row) =>
      objectFieldsFor(field).reduce<Record<string, any>>((result, item) => {
        if (row[item.field] !== null && row[item.field] !== undefined && row[item.field] !== '') {
          result[item.field] = parseScalar(row[item.field])
        }
        return result
      }, {})
    )
    .filter((row) => Object.keys(row).length)

const fromConditionRows = (rows: Array<{ key: string; operator: string; value: any }>) =>
  rows.reduce<Record<string, any>>((result, row) => {
    if (!row.key) return result
    const parsed = parseScalar(row.value)
    result[row.key] = row.operator && row.operator !== '=' ? { [row.operator]: parsed } : parsed
    return result
  }, {})

const defaultValueFor = (field: DealFieldConfig) => {
  if (field.type === 'number') return undefined
  if (field.type === 'switch') return 1
  if (field.type === 'tag-list') return []
  if (field.type === 'key-value-list') return [{ key: '', value: '' }]
  if (field.type === 'object-list') return []
  if (field.type === 'condition-builder') return [{ key: '', operator: '=', value: '' }]
  return ''
}

const hydrateFieldValue = (field: DealFieldConfig, value: any) => {
  if (field.type === 'json') return normalizeJson(value)
  if (field.type === 'tag-list') return toList(value)
  if (field.type === 'key-value-list') return toKeyValueRows(value)
  if (field.type === 'object-list') return toObjectRows(value, field)
  if (field.type === 'condition-builder') return toConditionRows(value)
  return value
}

const serializeFieldValue = (field: DealFieldConfig, value: any) => {
  if (field.type === 'tag-list') return (value || []).filter(Boolean)
  if (field.type === 'key-value-list') return fromKeyValueRows(value || [])
  if (field.type === 'object-list') return fromObjectRows(value || [], field)
  if (field.type === 'condition-builder') return fromConditionRows(value || [])
  return value
}

const resetForm = () => {
  Object.keys(formData).forEach((key) => delete formData[key])
  config.value.formFields.forEach((field) => {
    formData[field.field] = defaultValueFor(field)
  })
}

const fillForm = (row: any) => {
  resetForm()
  formData.id = row.id
  config.value.formFields.forEach((field) => {
    const value = row[field.field]
    formData[field.field] = hydrateFieldValue(field, value)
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
    const payload = { ...formData }
    config.value.formFields.forEach((field) => {
      payload[field.field] = serializeFieldValue(field, formData[field.field])
    })
    if (actionType.value === 'add') {
      await api.value.create(props.resource, payload)
      ElMessage.success('新增成功')
    } else {
      await api.value.update(props.resource, payload)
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

const addTag = (field: DealFieldConfig) => {
  formData[field.field] = formData[field.field] || []
  formData[field.field].push('')
}

const addKeyValueRow = (field: DealFieldConfig) => {
  formData[field.field] = formData[field.field] || []
  formData[field.field].push({ key: '', value: '' })
}

const addObjectRow = (field: DealFieldConfig) => {
  formData[field.field] = formData[field.field] || []
  formData[field.field].push({})
}

const addConditionRow = (field: DealFieldConfig) => {
  formData[field.field] = formData[field.field] || []
  formData[field.field].push({ key: '', operator: '=', value: '' })
}

const removeStructuredRow = (field: DealFieldConfig, index: number) => {
  formData[field.field].splice(index, 1)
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
        <div v-else-if="field.type === 'tag-list'" class="structured-list">
          <div v-for="(_, index) in formData[field.field]" :key="index" class="structured-row">
            <ElInput v-model="formData[field.field][index]" clearable />
            <BaseButton type="danger" link @click="removeStructuredRow(field, index)">删除</BaseButton>
          </div>
          <BaseButton @click="addTag(field)">添加</BaseButton>
        </div>
        <div v-else-if="field.type === 'key-value-list'" class="structured-list">
          <div v-for="(row, index) in formData[field.field]" :key="index" class="structured-row two-col">
            <ElInput v-model="row.key" placeholder="名称" clearable />
            <ElInput v-model="row.value" placeholder="值" clearable />
            <BaseButton type="danger" link @click="removeStructuredRow(field, index)">删除</BaseButton>
          </div>
          <BaseButton @click="addKeyValueRow(field)">添加</BaseButton>
        </div>
        <div v-else-if="field.type === 'object-list'" class="structured-list">
          <div v-for="(row, index) in formData[field.field]" :key="index" class="structured-row object-row">
            <ElInput
              v-for="item in objectFieldsFor(field)"
              :key="item.field"
              v-model="row[item.field]"
              :placeholder="item.label"
              clearable
            />
            <BaseButton type="danger" link @click="removeStructuredRow(field, index)">删除</BaseButton>
          </div>
          <BaseButton @click="addObjectRow(field)">添加</BaseButton>
        </div>
        <div v-else-if="field.type === 'condition-builder'" class="structured-list">
          <div v-for="(row, index) in formData[field.field]" :key="index" class="structured-row condition-row">
            <ElInput v-model="row.key" placeholder="字段/条件" clearable />
            <ElSelect v-model="row.operator" class="operator-select">
              <ElOption
                v-for="option in conditionOperators"
                :key="option.value"
                :label="option.label"
                :value="option.value"
              />
            </ElSelect>
            <ElInput v-model="row.value" placeholder="值" clearable />
            <BaseButton type="danger" link @click="removeStructuredRow(field, index)">删除</BaseButton>
          </div>
          <BaseButton @click="addConditionRow(field)">添加</BaseButton>
        </div>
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

.structured-list {
  display: flex;
  width: 100%;
  flex-direction: column;
  gap: 8px;
}

.structured-row {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: 8px;
  align-items: center;
}

.structured-row.two-col {
  grid-template-columns: minmax(120px, 0.6fr) minmax(160px, 1fr) auto;
}

.structured-row.object-row {
  grid-template-columns: repeat(auto-fit, minmax(140px, 1fr)) auto;
}

.structured-row.condition-row {
  grid-template-columns: minmax(120px, 1fr) 120px minmax(140px, 1fr) auto;
}

.operator-select {
  width: 120px;
}

@media (max-width: 768px) {
  .deal-page-header {
    flex-direction: column;
  }

  .deal-page-actions,
  .deal-search {
    width: 100%;
  }

  .structured-row,
  .structured-row.two-col,
  .structured-row.object-row,
  .structured-row.condition-row {
    grid-template-columns: 1fr;
  }

  .operator-select {
    width: 100%;
  }
}
</style>
