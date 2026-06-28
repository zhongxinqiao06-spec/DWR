<script setup lang="ts">
import { computed, onMounted, reactive, ref, unref, watch } from 'vue'
import {
  ElDialog,
  ElEmpty,
  ElForm,
  ElFormItem,
  ElInput,
  ElInputNumber,
  ElMessage,
  ElMessageBox,
  ElOption,
  ElPagination,
  ElSelect,
  ElTabPane,
  ElTable,
  ElTableColumn,
  ElTabs,
  ElTag,
  ElUpload
} from 'element-plus'
import type { UploadRequestOptions } from 'element-plus'
import { ContentWrap } from '@/components/ContentWrap'
import { BaseButton } from '@/components/Button'
import { dealDataApi } from '@/api/deal/data'
import DealFileUploadField from '../components/DealFileUploadField.vue'
import DealJsonFieldEditor from '../components/DealJsonFieldEditor.vue'

defineOptions({ name: 'DealRequirementManagement' })

const requirementStatusOptions = [
  { label: '草稿', value: 'draft' },
  { label: '分析中', value: 'analyzing' },
  { label: '已确认', value: 'confirmed' },
  { label: '已关闭', value: 'closed' }
]

const priorityOptions = [
  { label: '高', value: 'high' },
  { label: '中', value: 'medium' },
  { label: '低', value: 'low' }
]

const materialTabs = [
  { label: '需求文件', value: 'requirement_file' },
  { label: '标书', value: 'bid_file' },
  { label: '沟通记录', value: 'communication_record' }
]

const parseStatusOptions = [
  { label: '待解析', value: 'pending' },
  { label: '解析中', value: 'parsing' },
  { label: '已解析', value: 'parsed' },
  { label: '失败', value: 'failed' }
]

const requirementUploadAccept =
  '.docx,.pdf,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document'

const requirements = ref<any[]>([])
const requirementTotal = ref(0)
const requirementPage = ref(1)
const requirementPageSize = ref(10)
const requirementKeyword = ref('')
const requirementStatus = ref('')
const requirementLoading = ref(false)
const activeRequirementId = ref<number>()

const materials = ref<any[]>([])
const materialTotal = ref(0)
const materialPage = ref(1)
const materialPageSize = ref(10)
const materialKeyword = ref('')
const activeMaterialTab = ref('requirement_file')
const materialLoading = ref(false)

const requirementDialogVisible = ref(false)
const requirementDialogTitle = ref('')
const requirementAction = ref<'add' | 'edit'>('add')
const requirementSaveLoading = ref(false)
const requirementParseLoading = ref(false)
const requirementForm = reactive<Record<string, any>>({})

const materialDialogVisible = ref(false)
const materialDialogTitle = ref('')
const materialAction = ref<'add' | 'edit'>('add')
const materialSaveLoading = ref(false)
const materialForm = reactive<Record<string, any>>({})

const activeRequirement = computed(() =>
  requirements.value.find((item) => item.id === activeRequirementId.value)
)

const activeMaterialTabLabel = computed(
  () => materialTabs.find((item) => item.value === activeMaterialTab.value)?.label || '材料'
)

const optionLabel = (options: Array<{ label: string; value: any }>, value: any) =>
  options.find((item) => item.value === value)?.label || value || '-'

const tagType = (value: string) => {
  if (value === 'confirmed' || value === 'parsed') return 'success'
  if (value === 'analyzing' || value === 'parsing') return 'warning'
  if (value === 'failed' || value === 'closed') return 'danger'
  return 'info'
}

const resetObject = (target: Record<string, any>) => {
  Object.keys(target).forEach((key) => delete target[key])
}

const parseJsonField = (value: any, fallback: any) => {
  if (value === null || value === undefined || value === '') return fallback
  if (typeof value !== 'string') return value
  try {
    return JSON.parse(value)
  } catch {
    throw new Error('JSON 格式不正确')
  }
}

const parsedRequirementKeys = [
  'requirement_code',
  'requirement_title',
  'buyer_name',
  'business_scenario',
  'budget_range',
  'priority',
  'summary',
  'scope_json',
  'pain_points_json',
  'stakeholders_json',
  'tags_json'
]

const mergeParsedRequirementFields = (fields: Record<string, any>) => {
  parsedRequirementKeys.forEach((key) => {
    const value = fields?.[key]
    if (value === undefined || value === null || value === '') return
    if (Array.isArray(value) && !value.length) return
    requirementForm[key] = value
  })
}

const parseRequirementUpload = async (options: UploadRequestOptions) => {
  const file = options.file as File
  const suffix = file.name.split('.').pop()?.toLowerCase()
  if (!['docx', 'pdf'].includes(suffix || '')) {
    const error = new Error('请上传 Word(docx) 或 PDF 文件')
    ElMessage.warning(error.message)
    options.onError?.(error as any)
    return
  }

  requirementParseLoading.value = true
  try {
    const data = new FormData()
    data.append('file', file)
    const res = await dealDataApi.parseRequirementFile(data)
    mergeParsedRequirementFields(res.data?.fields || {})
    options.onSuccess?.(res)
    ElMessage.success('解析完成，已回填表单')
  } catch (error) {
    options.onError?.(error as any)
    throw error
  } finally {
    requirementParseLoading.value = false
  }
}

const loadRequirements = async () => {
  requirementLoading.value = true
  try {
    const res = await dealDataApi.list('requirements', {
      page: unref(requirementPage),
      limit: unref(requirementPageSize),
      keyword: unref(requirementKeyword),
      requirement_status: unref(requirementStatus)
    })
    requirements.value = res.data || []
    requirementTotal.value = res.count || 0
    if (!requirements.value.some((item) => item.id === activeRequirementId.value)) {
      activeRequirementId.value = requirements.value[0]?.id
    }
    await loadMaterials()
  } finally {
    requirementLoading.value = false
  }
}

const loadMaterials = async () => {
  if (!activeRequirementId.value) {
    materials.value = []
    materialTotal.value = 0
    return
  }
  materialLoading.value = true
  try {
    const res = await dealDataApi.list('materials', {
      page: unref(materialPage),
      limit: unref(materialPageSize),
      keyword: unref(materialKeyword),
      requirement_id: activeRequirementId.value,
      material_category: activeMaterialTab.value
    })
    materials.value = res.data || []
    materialTotal.value = res.count || 0
  } finally {
    materialLoading.value = false
  }
}

const searchRequirements = () => {
  requirementPage.value = 1
  loadRequirements()
}

const searchMaterials = () => {
  materialPage.value = 1
  loadMaterials()
}

const selectRequirement = (item: any) => {
  activeRequirementId.value = item.id
  materialPage.value = 1
  loadMaterials()
}

const fillRequirementForm = (row?: any) => {
  resetObject(requirementForm)
  Object.assign(requirementForm, {
    project_id: row?.project_id,
    requirement_code: row?.requirement_code || '',
    requirement_title: row?.requirement_title || '',
    buyer_name: row?.buyer_name || '',
    business_scenario: row?.business_scenario || '',
    budget_range: row?.budget_range || '',
    priority: row?.priority || 'medium',
    requirement_status: row?.requirement_status || 'draft',
    summary: row?.summary || '',
    scope_json: parseJsonField(row?.scope_json, []),
    pain_points_json: parseJsonField(row?.pain_points_json, []),
    stakeholders_json: parseJsonField(row?.stakeholders_json, []),
    tags_json: parseJsonField(row?.tags_json, [])
  })
  if (row?.id) requirementForm.id = row.id
}

const openRequirementDialog = (row?: any) => {
  requirementAction.value = row?.id ? 'edit' : 'add'
  requirementDialogTitle.value = row?.id ? '编辑需求' : '新增需求'
  requirementParseLoading.value = false
  fillRequirementForm(row)
  requirementDialogVisible.value = true
}

const submitRequirement = async () => {
  requirementSaveLoading.value = true
  try {
    const payload = {
      ...requirementForm,
      scope_json: parseJsonField(requirementForm.scope_json, []),
      pain_points_json: parseJsonField(requirementForm.pain_points_json, []),
      stakeholders_json: parseJsonField(requirementForm.stakeholders_json, []),
      tags_json: parseJsonField(requirementForm.tags_json, [])
    }
    if (requirementAction.value === 'add') {
      const res = await dealDataApi.create('requirements', payload)
      activeRequirementId.value = res.data?.id
      ElMessage.success('新增成功')
    } else {
      await dealDataApi.update('requirements', payload)
      ElMessage.success('更新成功')
    }
    requirementDialogVisible.value = false
    await loadRequirements()
  } catch (error: any) {
    ElMessage.error(error?.message || '保存失败')
  } finally {
    requirementSaveLoading.value = false
  }
}

const deleteRequirement = async (row: any) => {
  await ElMessageBox.confirm(`确认删除「${row.requirement_title}」？`, '删除确认', {
    type: 'warning'
  })
  await dealDataApi.remove('requirements', [row.id])
  ElMessage.success('删除成功')
  if (activeRequirementId.value === row.id) activeRequirementId.value = undefined
  await loadRequirements()
}

const fillMaterialForm = (row?: any) => {
  resetObject(materialForm)
  Object.assign(materialForm, {
    project_id: row?.project_id || activeRequirement.value?.project_id,
    requirement_id: row?.requirement_id || activeRequirementId.value,
    material_category: row?.material_category || activeMaterialTab.value,
    material_type: row?.material_type || activeMaterialTab.value,
    title: row?.title || '',
    source_type: row?.source_type || 'manual',
    source_url: row?.source_url || '',
    communication_channel: row?.communication_channel || '',
    occurred_at: row?.occurred_at || '',
    participants_json: parseJsonField(row?.participants_json, []),
    evidence_json: parseJsonField(row?.evidence_json, []),
    file_url: row?.file_url || '',
    file_size: row?.file_size,
    content_type: row?.content_type || '',
    file_hash: row?.file_hash || '',
    summary: row?.summary || '',
    parse_status: row?.parse_status || 'pending',
    parsed_text_id: row?.parsed_text_id || '',
    tags_json: parseJsonField(row?.tags_json, [])
  })
  if (row?.id) materialForm.id = row.id
}

const openMaterialDialog = (row?: any) => {
  if (!activeRequirementId.value) {
    ElMessage.warning('请先选择需求')
    return
  }
  materialAction.value = row?.id ? 'edit' : 'add'
  materialDialogTitle.value = row?.id ? '编辑材料' : `新增${activeMaterialTabLabel.value}`
  fillMaterialForm(row)
  materialDialogVisible.value = true
}

const submitMaterial = async () => {
  materialSaveLoading.value = true
  try {
    const payload = {
      ...materialForm,
      participants_json: parseJsonField(materialForm.participants_json, []),
      evidence_json: parseJsonField(materialForm.evidence_json, []),
      tags_json: parseJsonField(materialForm.tags_json, [])
    }
    if (materialAction.value === 'add') {
      await dealDataApi.create('materials', payload)
      ElMessage.success('新增成功')
    } else {
      await dealDataApi.update('materials', payload)
      ElMessage.success('更新成功')
    }
    materialDialogVisible.value = false
    await loadMaterials()
  } catch (error: any) {
    ElMessage.error(error?.message || '保存失败')
  } finally {
    materialSaveLoading.value = false
  }
}

const deleteMaterial = async (row: any) => {
  await ElMessageBox.confirm(`确认删除「${row.title}」？`, '删除确认', { type: 'warning' })
  await dealDataApi.remove('materials', [row.id])
  ElMessage.success('删除成功')
  await loadMaterials()
}

const materialUploadPath = computed(
  () => `deal/materials/${materialForm.requirement_id || materialForm.project_id || 'shared'}`
)

const onMaterialUploaded = (payload: { url: string; file_size: number; content_type: string }) => {
  materialForm.file_url = payload.url
  materialForm.source_type = 'upload'
  materialForm.file_size = payload.file_size
  materialForm.content_type = payload.content_type
}

watch(activeMaterialTab, () => {
  materialPage.value = 1
  loadMaterials()
})

onMounted(loadRequirements)
</script>

<template>
  <ContentWrap>
    <div class="requirement-workbench">
      <aside class="requirement-panel">
        <div class="panel-head">
          <div>
            <div class="panel-kicker">数据管理</div>
            <h2>需求管理</h2>
          </div>
          <BaseButton type="primary" @click="openRequirementDialog()">新增</BaseButton>
        </div>
        <div class="requirement-filters">
          <ElInput
            v-model="requirementKeyword"
            clearable
            placeholder="搜索需求/甲方"
            @keyup.enter="searchRequirements"
            @clear="searchRequirements"
          />
          <ElSelect
            v-model="requirementStatus"
            clearable
            placeholder="状态"
            @change="searchRequirements"
          >
            <ElOption
              v-for="option in requirementStatusOptions"
              :key="option.value"
              :label="option.label"
              :value="option.value"
            />
          </ElSelect>
        </div>

        <div v-loading="requirementLoading" class="requirement-list">
          <ElEmpty v-if="!requirements.length" description="暂无需求" />
          <button
            v-for="item in requirements"
            v-else
            :key="item.id"
            type="button"
            class="requirement-card"
            :class="{ active: item.id === activeRequirementId }"
            @click="selectRequirement(item)"
          >
            <div class="card-title-row">
              <span class="card-title">{{ item.requirement_title }}</span>
              <ElTag :type="tagType(item.requirement_status)" size="small">
                {{ optionLabel(requirementStatusOptions, item.requirement_status) }}
              </ElTag>
            </div>
            <div class="card-meta">{{ item.buyer_name || '未填写甲方' }}</div>
            <div class="card-summary">{{ item.summary || item.business_scenario || '暂无摘要' }}</div>
            <div class="card-actions" @click.stop>
              <BaseButton type="primary" link size="small" @click="openRequirementDialog(item)">
                编辑
              </BaseButton>
              <BaseButton type="danger" link size="small" @click="deleteRequirement(item)">
                删除
              </BaseButton>
            </div>
          </button>
        </div>

        <ElPagination
          v-model:current-page="requirementPage"
          v-model:page-size="requirementPageSize"
          small
          layout="prev, pager, next"
          :total="requirementTotal"
          @current-change="loadRequirements"
          @size-change="loadRequirements"
        />
      </aside>

      <section class="material-panel">
        <div class="material-head">
          <div>
            <div class="panel-kicker">材料工作台</div>
            <h2>{{ activeRequirement?.requirement_title || '请选择需求' }}</h2>
            <p>{{ activeRequirement?.buyer_name || '选择左侧需求后管理关联材料' }}</p>
          </div>
          <BaseButton type="primary" :disabled="!activeRequirementId" @click="openMaterialDialog()">
            新增材料
          </BaseButton>
        </div>

        <ElTabs v-model="activeMaterialTab" class="material-tabs">
          <ElTabPane
            v-for="tab in materialTabs"
            :key="tab.value"
            :label="tab.label"
            :name="tab.value"
          >
            <div class="material-toolbar">
              <ElInput
                v-model="materialKeyword"
                clearable
                placeholder="搜索材料"
                class="material-search"
                @keyup.enter="searchMaterials"
                @clear="searchMaterials"
              />
              <BaseButton type="primary" @click="searchMaterials">查询</BaseButton>
            </div>

            <ElTable v-loading="materialLoading" :data="materials" border stripe>
              <ElTableColumn prop="title" label="标题" min-width="220" show-overflow-tooltip />
              <ElTableColumn prop="material_type" label="类型" width="120" show-overflow-tooltip />
              <ElTableColumn prop="parse_status" label="解析状态" width="120">
                <template #default="{ row }">
                  <ElTag :type="tagType(row.parse_status)" size="small">
                    {{ optionLabel(parseStatusOptions, row.parse_status) }}
                  </ElTag>
                </template>
              </ElTableColumn>
              <ElTableColumn prop="communication_channel" label="渠道" width="120" show-overflow-tooltip />
              <ElTableColumn prop="summary" label="摘要" min-width="260" show-overflow-tooltip />
              <ElTableColumn label="操作" fixed="right" width="140">
                <template #default="{ row }">
                  <BaseButton type="primary" link size="small" @click="openMaterialDialog(row)">
                    编辑
                  </BaseButton>
                  <BaseButton type="danger" link size="small" @click="deleteMaterial(row)">
                    删除
                  </BaseButton>
                </template>
              </ElTableColumn>
            </ElTable>

            <div class="material-pagination">
              <ElPagination
                v-model:current-page="materialPage"
                v-model:page-size="materialPageSize"
                layout="total, sizes, prev, pager, next"
                :total="materialTotal"
                @current-change="loadMaterials"
                @size-change="loadMaterials"
              />
            </div>
          </ElTabPane>
        </ElTabs>
      </section>
    </div>
  </ContentWrap>

  <ElDialog
    v-model="requirementDialogVisible"
    :title="requirementDialogTitle"
    width="1080px"
    class="deal-wide-dialog"
    destroy-on-close
  >
    <ElForm label-position="top">
      <div class="form-grid">
        <ElFormItem label="文件解析" class="span-2">
          <div class="requirement-parse-upload">
            <ElUpload
              :show-file-list="false"
              :http-request="parseRequirementUpload"
              :disabled="requirementParseLoading"
              :accept="requirementUploadAccept"
            >
              <BaseButton type="primary" plain :loading="requirementParseLoading">
                上传 Word/PDF 解析
              </BaseButton>
            </ElUpload>
          </div>
        </ElFormItem>
        <ElFormItem label="项目/机会ID">
          <ElInputNumber v-model="requirementForm.project_id" controls-position="right" class="full-input" />
        </ElFormItem>
        <ElFormItem label="需求编号">
          <ElInput v-model="requirementForm.requirement_code" clearable />
        </ElFormItem>
        <ElFormItem label="需求标题" class="span-2">
          <ElInput v-model="requirementForm.requirement_title" clearable />
        </ElFormItem>
        <ElFormItem label="甲方名称">
          <ElInput v-model="requirementForm.buyer_name" clearable />
        </ElFormItem>
        <ElFormItem label="业务场景">
          <ElInput v-model="requirementForm.business_scenario" clearable />
        </ElFormItem>
        <ElFormItem label="预算范围">
          <ElInput v-model="requirementForm.budget_range" clearable />
        </ElFormItem>
        <ElFormItem label="优先级">
          <ElSelect v-model="requirementForm.priority" class="full-input">
            <ElOption v-for="option in priorityOptions" :key="option.value" :label="option.label" :value="option.value" />
          </ElSelect>
        </ElFormItem>
        <ElFormItem label="需求状态">
          <ElSelect v-model="requirementForm.requirement_status" class="full-input">
            <ElOption
              v-for="option in requirementStatusOptions"
              :key="option.value"
              :label="option.label"
              :value="option.value"
            />
          </ElSelect>
        </ElFormItem>
        <ElFormItem label="摘要" class="span-2">
          <ElInput v-model="requirementForm.summary" type="textarea" :rows="3" resize="vertical" />
        </ElFormItem>
        <ElFormItem label="需求范围" class="span-2">
          <DealJsonFieldEditor v-model="requirementForm.scope_json" kind="tag-list" />
        </ElFormItem>
        <ElFormItem label="痛点">
          <DealJsonFieldEditor v-model="requirementForm.pain_points_json" kind="tag-list" />
        </ElFormItem>
        <ElFormItem label="干系人">
          <DealJsonFieldEditor
            v-model="requirementForm.stakeholders_json"
            kind="object-list"
            :object-fields="[
              { field: 'role', label: '角色' },
              { field: 'name', label: '姓名' },
              { field: 'influence', label: '影响' }
            ]"
          />
        </ElFormItem>
        <ElFormItem label="标签" class="span-2">
          <DealJsonFieldEditor v-model="requirementForm.tags_json" kind="tag-list" />
        </ElFormItem>
      </div>
    </ElForm>
    <template #footer>
      <BaseButton @click="requirementDialogVisible = false">取消</BaseButton>
      <BaseButton type="primary" :loading="requirementSaveLoading" @click="submitRequirement">
        保存
      </BaseButton>
    </template>
  </ElDialog>

  <ElDialog
    v-model="materialDialogVisible"
    :title="materialDialogTitle"
    width="1080px"
    class="deal-wide-dialog"
    destroy-on-close
  >
    <ElForm label-position="top">
      <div class="form-grid">
        <ElFormItem label="需求ID">
          <ElInputNumber v-model="materialForm.requirement_id" controls-position="right" class="full-input" />
        </ElFormItem>
        <ElFormItem label="项目ID">
          <ElInputNumber v-model="materialForm.project_id" controls-position="right" class="full-input" />
        </ElFormItem>
        <ElFormItem label="材料分类">
          <ElSelect v-model="materialForm.material_category" class="full-input">
            <ElOption v-for="tab in materialTabs" :key="tab.value" :label="tab.label" :value="tab.value" />
          </ElSelect>
        </ElFormItem>
        <ElFormItem label="材料类型">
          <ElInput v-model="materialForm.material_type" clearable />
        </ElFormItem>
        <ElFormItem label="标题" class="span-2">
          <ElInput v-model="materialForm.title" clearable />
        </ElFormItem>
        <ElFormItem label="来源类型">
          <ElInput v-model="materialForm.source_type" clearable />
        </ElFormItem>
        <ElFormItem label="解析状态">
          <ElSelect v-model="materialForm.parse_status" class="full-input">
            <ElOption
              v-for="option in parseStatusOptions"
              :key="option.value"
              :label="option.label"
              :value="option.value"
            />
          </ElSelect>
        </ElFormItem>
        <ElFormItem label="来源URL" class="span-2">
          <ElInput v-model="materialForm.source_url" clearable />
        </ElFormItem>
        <ElFormItem label="文件地址" class="span-2">
          <DealFileUploadField
            v-model="materialForm.file_url"
            :path="materialUploadPath"
            @uploaded="onMaterialUploaded"
          />
        </ElFormItem>
        <ElFormItem label="沟通渠道">
          <ElInput v-model="materialForm.communication_channel" clearable />
        </ElFormItem>
        <ElFormItem label="发生时间">
          <ElInput v-model="materialForm.occurred_at" clearable />
        </ElFormItem>
        <ElFormItem label="摘要" class="span-2">
          <ElInput v-model="materialForm.summary" type="textarea" :rows="3" resize="vertical" />
        </ElFormItem>
        <ElFormItem label="参与人">
          <DealJsonFieldEditor
            v-model="materialForm.participants_json"
            kind="object-list"
            :object-fields="[
              { field: 'name', label: '姓名' },
              { field: 'role', label: '角色' },
              { field: 'organization', label: '组织' }
            ]"
          />
        </ElFormItem>
        <ElFormItem label="证据">
          <DealJsonFieldEditor
            v-model="materialForm.evidence_json"
            kind="object-list"
            :object-fields="[
              { field: 'field', label: '字段' },
              { field: 'quote', label: '原文/摘要' },
              { field: 'source', label: '来源' }
            ]"
          />
        </ElFormItem>
        <ElFormItem label="解析文本ID">
          <ElInput v-model="materialForm.parsed_text_id" clearable />
        </ElFormItem>
        <ElFormItem label="标签">
          <DealJsonFieldEditor v-model="materialForm.tags_json" kind="tag-list" />
        </ElFormItem>
      </div>
    </ElForm>
    <template #footer>
      <BaseButton @click="materialDialogVisible = false">取消</BaseButton>
      <BaseButton type="primary" :loading="materialSaveLoading" @click="submitMaterial">
        保存
      </BaseButton>
    </template>
  </ElDialog>
</template>

<style scoped lang="less">
:global(.deal-wide-dialog) {
  max-width: calc(100vw - 32px);
}

.requirement-workbench {
  display: grid;
  grid-template-columns: minmax(300px, 360px) minmax(0, 1fr);
  gap: 16px;
  min-height: 680px;
}

.requirement-panel,
.material-panel {
  min-width: 0;
}

.requirement-panel {
  display: flex;
  flex-direction: column;
  gap: 14px;
  border-right: 1px solid var(--el-border-color-lighter);
  padding-right: 16px;
}

.panel-head,
.material-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
}

.panel-kicker {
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

.material-head p {
  margin: 4px 0 0;
  color: var(--el-text-color-secondary);
  font-size: 13px;
}

.requirement-filters,
.material-toolbar {
  display: flex;
  gap: 10px;
}

.requirement-list {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: 10px;
  min-height: 420px;
}

.requirement-card {
  width: 100%;
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 8px;
  background: var(--el-bg-color);
  padding: 12px;
  color: inherit;
  text-align: left;
  cursor: pointer;
  transition:
    border-color 0.2s ease,
    box-shadow 0.2s ease;
}

.requirement-card.active {
  border-color: var(--el-color-primary);
  box-shadow: 0 0 0 2px var(--el-color-primary-light-9);
}

.card-title-row {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 8px;
}

.card-title {
  overflow: hidden;
  color: var(--el-text-color-primary);
  font-weight: 650;
  line-height: 1.4;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.card-meta,
.card-summary {
  overflow: hidden;
  margin-top: 6px;
  color: var(--el-text-color-secondary);
  font-size: 13px;
  line-height: 1.5;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.card-actions {
  display: flex;
  gap: 8px;
  margin-top: 8px;
}

.material-panel {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.material-tabs {
  min-width: 0;
}

.material-search {
  max-width: 280px;
}

.material-pagination {
  display: flex;
  justify-content: flex-end;
  margin-top: 14px;
}

.form-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0 16px;
}

.span-2 {
  grid-column: span 2;
}

.full-input {
  width: 100%;
}

.requirement-parse-upload {
  display: flex;
  align-items: center;
  gap: 10px;
  min-height: 32px;
}

@media (max-width: 960px) {
  .requirement-workbench {
    grid-template-columns: 1fr;
  }

  .requirement-panel {
    border-right: 0;
    border-bottom: 1px solid var(--el-border-color-lighter);
    padding-right: 0;
    padding-bottom: 16px;
  }
}

@media (max-width: 640px) {
  .panel-head,
  .material-head,
  .requirement-filters,
  .material-toolbar {
    flex-direction: column;
    align-items: stretch;
  }

  .form-grid {
    grid-template-columns: 1fr;
  }

  .span-2 {
    grid-column: span 1;
  }

  .material-search {
    max-width: none;
  }
}
</style>
