<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import {
  ElAlert,
  ElCollapse,
  ElCollapseItem,
  ElInput,
  ElOption,
  ElSelect,
  ElTabPane,
  ElTabs
} from 'element-plus'
import VueJsonPretty from 'vue-json-pretty'
import 'vue-json-pretty/lib/styles.css'
import { BaseButton } from '@/components/Button'

defineOptions({ name: 'DealJsonFieldEditor' })

export type DealJsonEditorKind =
  | 'raw-json'
  | 'tag-list'
  | 'key-value-list'
  | 'object-list'
  | 'condition-builder'

interface ObjectField {
  field: string
  label: string
}

const props = withDefaults(
  defineProps<{
    modelValue?: any
    kind?: DealJsonEditorKind
    objectFields?: ObjectField[]
    rawRows?: number
  }>(),
  {
    kind: 'raw-json',
    rawRows: 5
  }
)

const emit = defineEmits<{
  (event: 'update:modelValue', value: any): void
}>()

const rawText = ref('')
const rawError = ref('')
const rawPanel = ref<string[]>([])
const rawMode = ref<'visual' | 'source'>('visual')
const visualRows = ref<any[]>([])
const operators = [
  { label: '=', value: '=' },
  { label: '>', value: '>' },
  { label: '<', value: '<' },
  { label: '包含', value: 'contains' },
  { label: '自定义', value: 'custom' }
]

const objectFields = computed<ObjectField[]>(() =>
  props.objectFields?.length
    ? props.objectFields
    : [
        { field: 'name', label: '名称' },
        { field: 'value', label: '值' }
      ]
)

const parseJsonMaybe = (value: any) => {
  if (typeof value !== 'string') return value
  const trimmed = value.trim()
  if (!trimmed) return undefined
  if (!['[', '{'].includes(trimmed[0])) return value
  try {
    return JSON.parse(trimmed)
  } catch {
    return value
  }
}

const parseRawText = (value: string) => {
  const trimmed = value.trim()
  if (!trimmed) return { valid: true, empty: true, value: null }
  try {
    return { valid: true, empty: false, value: JSON.parse(trimmed) }
  } catch {
    return { valid: false, empty: false, value: null }
  }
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

const currentRawValue = () => parseJsonMaybe(props.modelValue)

const toTagRows = (value: any) => {
  value = parseJsonMaybe(value)
  if (!value) return []
  if (Array.isArray(value)) return value.map((item) => formatScalar(item))
  if (typeof value === 'object') return Object.values(value).map((item) => formatScalar(item))
  return String(value)
    .split(/[、,，\n]/)
    .map((item) => item.trim())
    .filter(Boolean)
}

const toKeyValueRows = (value: any) => {
  value = parseJsonMaybe(value)
  if (!value) return [{ key: '', value: '' }]
  if (Array.isArray(value)) {
    return value.map((item, index) => ({
      key: typeof item === 'object' && item?.key ? String(item.key) : String(index + 1),
      value: typeof item === 'object' && 'value' in item ? formatScalar(item.value) : formatScalar(item)
    }))
  }
  if (typeof value === 'object') {
    return Object.entries(value).map(([key, val]) => ({ key, value: formatScalar(val) }))
  }
  return [{ key: 'value', value: String(value) }]
}

const toObjectRows = (value: any) => {
  value = parseJsonMaybe(value)
  const rows = Array.isArray(value)
    ? value
    : value && typeof value === 'object'
      ? Object.entries(value).map(([key, val]) => ({ name: key, value: formatScalar(val) }))
      : []
  return rows.map((row) => {
    if (row && typeof row === 'object' && !Array.isArray(row)) return { ...row }
    return objectFields.value.reduce<Record<string, any>>((result, item, index) => {
      result[item.field] = index === 0 ? formatScalar(row) : ''
      return result
    }, {})
  })
}

const toConditionRows = (value: any) => {
  value = parseJsonMaybe(value)
  if (!value || typeof value !== 'object' || Array.isArray(value)) {
    return [{ key: '', operator: '=', value: '' }]
  }
  return Object.entries(value).flatMap(([key, val]) => {
    if (val && typeof val === 'object' && !Array.isArray(val)) {
      const inner = Object.entries(val)
      if (inner.length === 1) {
        return inner.map(([operator, conditionValue]) => ({
          key,
          operator,
          value: formatScalar(conditionValue)
        }))
      }
    }
    return [{ key, operator: '=', value: formatScalar(val) }]
  })
}

const normalizeVisualRows = (value: any) => {
  if (props.kind === 'tag-list') return toTagRows(value)
  if (props.kind === 'key-value-list') return toKeyValueRows(value)
  if (props.kind === 'object-list') return toObjectRows(value)
  if (props.kind === 'condition-builder') return toConditionRows(value)
  return []
}

const fromKeyValueRows = (rows: Array<{ key: string; value: any }>) =>
  rows.reduce<Record<string, any>>((result, row) => {
    if (!row.key) return result
    result[row.key] = parseScalar(row.value)
    return result
  }, {})

const fromObjectRows = (rows: Array<Record<string, any>>) =>
  rows
    .map((row) =>
      objectFields.value.reduce<Record<string, any>>((result, item) => {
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

const serializedValue = () => {
  if (props.kind === 'tag-list') return (visualRows.value || []).filter(Boolean)
  if (props.kind === 'key-value-list') return fromKeyValueRows(visualRows.value || [])
  if (props.kind === 'object-list') return fromObjectRows(visualRows.value || [])
  if (props.kind === 'condition-builder') return fromConditionRows(visualRows.value || [])
  return parseJsonMaybe(props.modelValue)
}

const syncRawText = () => {
  const value = props.kind === 'raw-json' ? currentRawValue() : serializedValue()
  rawText.value =
    value === undefined || value === null || value === ''
      ? ''
      : typeof value === 'string'
        ? value
        : JSON.stringify(value, null, 2)
}

const rawPreview = computed(() => parseRawText(rawText.value))

const rawVisualModel = computed({
  get: () => rawPreview.value.value,
  set: (value) => {
    rawText.value =
      value === undefined || value === null || value === ''
        ? ''
        : JSON.stringify(value, null, 2)
    rawError.value = ''
    emit('update:modelValue', rawText.value)
  }
})

watch(
  () => [props.modelValue, props.kind],
  () => {
    if (props.kind !== 'raw-json') {
      visualRows.value = normalizeVisualRows(props.modelValue)
    }
    if (!rawPanel.value.length) syncRawText()
  },
  { deep: true, immediate: true }
)

watch(
  visualRows,
  () => {
    if (props.kind !== 'raw-json') emit('update:modelValue', visualRows.value)
  },
  { deep: true }
)

const updateRows = (rows: any[]) => {
  visualRows.value = [...rows]
  rawError.value = ''
}

const addRow = () => {
  const rows = [...(visualRows.value || [])]
  if (props.kind === 'tag-list') rows.push('')
  if (props.kind === 'key-value-list') rows.push({ key: '', value: '' })
  if (props.kind === 'object-list') rows.push({})
  if (props.kind === 'condition-builder') rows.push({ key: '', operator: '=', value: '' })
  updateRows(rows)
}

const removeRow = (index: number) => {
  const rows = [...(visualRows.value || [])]
  rows.splice(index, 1)
  updateRows(rows)
}

const updateRawText = (value: string) => {
  rawText.value = value
  rawError.value = ''
  if (props.kind === 'raw-json') emit('update:modelValue', value)
}

const applyRawJson = () => {
  try {
    const parsed = rawText.value.trim() ? JSON.parse(rawText.value) : props.kind === 'raw-json' ? '' : []
    if (props.kind === 'tag-list') visualRows.value = toTagRows(parsed)
    else if (props.kind === 'key-value-list') visualRows.value = toKeyValueRows(parsed)
    else if (props.kind === 'object-list') visualRows.value = toObjectRows(parsed)
    else if (props.kind === 'condition-builder') visualRows.value = toConditionRows(parsed)
    else emit('update:modelValue', parsed)
    rawPanel.value = []
    rawError.value = ''
  } catch {
    rawError.value = 'JSON 格式不正确'
  }
}

const formatRawJson = () => {
  try {
    rawText.value = rawText.value.trim()
      ? JSON.stringify(JSON.parse(rawText.value), null, 2)
      : props.kind === 'raw-json'
        ? ''
        : '[]'
    rawError.value = ''
    if (props.kind === 'raw-json') emit('update:modelValue', rawText.value)
  } catch {
    rawError.value = 'JSON 格式不正确'
  }
}
</script>

<template>
  <div class="deal-json-field-editor">
    <template v-if="kind !== 'raw-json'">
      <div v-if="kind === 'tag-list'" class="structured-list">
        <div v-for="(_, index) in visualRows" :key="index" class="structured-row">
          <ElInput v-model="visualRows[index]" clearable placeholder="输入一项" />
          <BaseButton type="danger" link @click="removeRow(index)">删除</BaseButton>
        </div>
      </div>

      <div v-else-if="kind === 'key-value-list'" class="structured-list">
        <div v-for="(row, index) in visualRows" :key="index" class="structured-row two-col">
          <ElInput v-model="row.key" clearable placeholder="名称" />
          <ElInput v-model="row.value" clearable placeholder="值" />
          <BaseButton type="danger" link @click="removeRow(index)">删除</BaseButton>
        </div>
      </div>

      <div v-else-if="kind === 'object-list'" class="structured-list">
        <div v-for="(row, index) in visualRows" :key="index" class="structured-row object-row">
          <ElInput
            v-for="item in objectFields"
            :key="item.field"
            v-model="row[item.field]"
            clearable
            :placeholder="item.label"
          />
          <BaseButton type="danger" link @click="removeRow(index)">删除</BaseButton>
        </div>
      </div>

      <div v-else-if="kind === 'condition-builder'" class="structured-list">
        <div v-for="(row, index) in visualRows" :key="index" class="structured-row condition-row">
          <ElInput v-model="row.key" clearable placeholder="字段/条件" />
          <ElSelect v-model="row.operator" class="operator-select">
            <ElOption
              v-for="option in operators"
              :key="option.value"
              :label="option.label"
              :value="option.value"
            />
          </ElSelect>
          <ElInput v-model="row.value" clearable placeholder="值" />
          <BaseButton type="danger" link @click="removeRow(index)">删除</BaseButton>
        </div>
      </div>

      <BaseButton @click="addRow">添加</BaseButton>
    </template>

    <div v-if="kind === 'raw-json'" class="raw-json-editor">
      <ElTabs v-model="rawMode" class="raw-json-tabs">
        <ElTabPane label="可视化" name="visual">
          <div v-if="rawPreview.valid && !rawPreview.empty" class="raw-json-viewer">
            <VueJsonPretty
              v-model:data="rawVisualModel"
              :deep="5"
              :show-length="true"
              :show-line-number="true"
              :show-line-numbers="true"
              :show-icon="true"
              :show-double-quotes="true"
              :editable="true"
              editable-trigger="dblclick"
            />
          </div>
          <div v-else class="raw-json-empty">
            {{ rawPreview.empty ? '暂无 JSON 内容' : 'JSON 格式不正确' }}
          </div>
        </ElTabPane>
        <ElTabPane label="源码" name="source">
          <ElInput
            :model-value="rawText"
            type="textarea"
            :rows="rawRows"
            resize="vertical"
            @update:model-value="updateRawText"
          />
          <div class="raw-actions">
            <BaseButton link @click="formatRawJson">格式化</BaseButton>
          </div>
        </ElTabPane>
      </ElTabs>
    </div>

    <ElCollapse v-else v-model="rawPanel" class="advanced-json">
      <ElCollapseItem title="高级 JSON" name="raw">
        <ElInput
          :model-value="rawText"
          type="textarea"
          :rows="rawRows"
          resize="vertical"
          @update:model-value="updateRawText"
        />
        <div class="raw-actions">
          <BaseButton link @click="formatRawJson">格式化</BaseButton>
          <BaseButton type="primary" link @click="applyRawJson">应用 JSON</BaseButton>
        </div>
      </ElCollapseItem>
    </ElCollapse>

    <ElAlert v-if="rawError" :title="rawError" type="error" show-icon :closable="false" />
  </div>
</template>

<style scoped lang="less">
.deal-json-field-editor {
  display: flex;
  flex-direction: column;
  gap: 10px;
  width: 100%;
}

.structured-list {
  display: flex;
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
  grid-template-columns: minmax(0, 1fr) minmax(0, 1fr) auto;
}

.structured-row.object-row {
  grid-template-columns: repeat(auto-fit, minmax(140px, 1fr)) auto;
}

.structured-row.condition-row {
  grid-template-columns: minmax(0, 1fr) 120px minmax(0, 1fr) auto;
}

.operator-select {
  width: 120px;
}

.advanced-json {
  border-top: 0;
  border-bottom: 0;
}

.raw-json-tabs {
  width: 100%;
}

.raw-json-viewer,
.raw-json-empty {
  min-height: 160px;
  max-height: 360px;
  overflow: auto;
  padding: 10px 12px;
  border: 1px solid var(--el-border-color-light);
  border-radius: 6px;
  background: var(--el-fill-color-blank);
}

.raw-json-empty {
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--el-text-color-secondary);
}

.raw-json-viewer :deep(.vjs-tree) {
  color: var(--el-text-color-regular);
}

.raw-actions {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
  margin-top: 6px;
}

@media (max-width: 640px) {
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
