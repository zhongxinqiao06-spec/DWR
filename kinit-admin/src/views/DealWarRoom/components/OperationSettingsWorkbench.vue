<script setup lang="ts">
import { computed, onMounted, reactive, ref, watch } from 'vue'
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
import { ContentWrap } from '@/components/ContentWrap'
import { BaseButton } from '@/components/Button'
import { dealBuyerConfigApi } from '@/api/deal/buyerConfig'
import { dealDataApi } from '@/api/deal/data'
import { dealVendorConfigApi } from '@/api/deal/vendorConfig'

defineOptions({ name: 'DealCampProfileCenter' })

const props = defineProps<{ camp: 'vendor' | 'buyer' }>()

const api = computed(() => (props.camp === 'vendor' ? dealVendorConfigApi : dealBuyerConfigApi))
const campName = computed(() => (props.camp === 'vendor' ? '乙方' : '甲方'))
const pageTitle = computed(() => `${campName.value}画像配置`)
const pageDesc = computed(
  () =>
    `${campName.value}画像只配置模型、MCP、RAG 可读取哪些数据，并生成整体画像与角色画像；业务规则不在这里配置。`
)

const sourceTypes = [
  { type: 'project_material', resource: 'materials', label: '项目材料' },
  { type: 'crawler_result', resource: 'crawler-results', label: '爬虫结果' },
  { type: 'history_project', resource: 'history-projects', label: '历史项目' },
  { type: 'vector_collection', resource: 'vector-collections', label: '向量集合' },
  { type: 'cleaning_rule', resource: 'cleaning-rules', label: '清洗规则' }
]

const loading = ref(false)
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

const profileStatus = computed(() => {
  if (!activeProfile.value) return '未选择'
  if (activeProfile.value.enabled === 1 && activeProfile.value.status === 1) return '已发布'
  return '草稿'
})

const normalizeList = (res: any) => res?.data || res || []

const optionName = (row: any) =>
  row?.title ||
  row?.project_name ||
  row?.name ||
  row?.rule_name ||
  row?.code ||
  row?.profile_name ||
  `#${row?.id}`

const optionSummary = (row: any) =>
  row?.summary || row?.review_summary || row?.description || row?.source_url || row?.storage_backend || ''

const sourceLabel = (sourceType: string) =>
  sourceTypes.find((item) => item.type === sourceType)?.label || sourceType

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

const selectProfile = (profile: any) => {
  selectedProfileId.value = profile.id
  activeTab.value = 'overview'
  resetLazyState()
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
  profileDialogTitle.value = `${profile ? '编辑' : '新增'}${campName.value}画像版本`
  profileDialogVisible.value = true
}

const saveProfile = async () => {
  if (!profileForm.profile_code || !profileForm.profile_name) {
    ElMessage.warning('请填写画像编码和名称')
    return
  }
  saveLoading.value = true
  try {
    const payload = {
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
    ElMessage.success('整体画像已保存')
  } finally {
    saveLoading.value = false
  }
}

const loadDataScopes = async () => {
  if (!activeProfile.value) return
  tabLoading.value = true
  try {
    const res = await api.value.listDataScopes(activeProfile.value.id)
    dataScopes.value = normalizeList(res)
    loadedTabs.data = true
  } finally {
    tabLoading.value = false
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

const addDataScope = async (sourceType: string, sourceId?: number) => {
  if (!activeProfile.value || !sourceId) return
  await api.value.addDataScope(activeProfile.value.id, {
    source_type: sourceType,
    source_id: sourceId,
    purpose: 'profile_context',
    enabled: 1,
    status: 1
  })
  await loadDataScopes()
  ElMessage.success('数据源已加入画像范围')
}

const removeDataScope = async (scope: any) => {
  if (!activeProfile.value) return
  await api.value.removeDataScopes(activeProfile.value.id, [scope.id])
  await loadDataScopes()
  ElMessage.success('数据源已移除')
}

const loadRoles = async () => {
  if (!activeProfile.value) return
  tabLoading.value = true
  try {
    const res = await api.value.listRoles(activeProfile.value.id)
    roles.value = normalizeList(res)
    loadedTabs.roles = true
  } finally {
    tabLoading.value = false
  }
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
    await loadRoles()
    ElMessage.success('角色画像已保存')
  } finally {
    saveLoading.value = false
  }
}

const loadGenerationRuns = async () => {
  if (!activeProfile.value) return
  tabLoading.value = true
  try {
    const res = await api.value.listGenerationRuns(activeProfile.value.id)
    generationRuns.value = normalizeList(res)
    loadedTabs.runs = true
  } finally {
    tabLoading.value = false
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
    await Promise.all([loadRoles(), loadGenerationRuns()])
    ElMessage.success('画像已生成，可继续人工编辑后发布')
  } finally {
    generateLoading.value = false
  }
}

const ensureTabLoaded = async () => {
  if (!activeProfile.value) return
  if (activeTab.value === 'data' && !loadedTabs.data) {
    await loadDataScopes()
    await loadDataAssets(sourceTypes[0])
  }
  if (activeTab.value === 'roles' && !loadedTabs.roles) await loadRoles()
  if (activeTab.value === 'runs' && !loadedTabs.runs) await loadGenerationRuns()
}

watch(activeTab, ensureTabLoaded)
watch(selectedProfileId, () => {
  resetLazyState()
  ensureTabLoaded()
})

onMounted(async () => {
  await loadProfiles(false)
})
</script>

<template>
  <ContentWrap>
    <div class="profile-center">
      <header class="profile-head">
        <div>
          <div class="eyebrow">DealWarRoom {{ campName }}配置</div>
          <h2>{{ pageTitle }}</h2>
          <p>{{ pageDesc }}</p>
        </div>
        <div class="head-actions">
          <ElTag :type="profileStatus === '已发布' ? 'success' : 'warning'">{{ profileStatus }}</ElTag>
          <BaseButton @click="loadProfiles(true)">刷新</BaseButton>
          <BaseButton type="primary" @click="openProfileDialog()">新增画像</BaseButton>
        </div>
      </header>

      <div class="profile-layout">
        <aside class="profile-list" v-loading="loading">
          <div
            v-for="profile in profiles"
            :key="profile.id"
            class="profile-card"
            :class="{ active: profile.id === selectedProfileId }"
            @click="selectProfile(profile)"
          >
            <div class="profile-card-title">{{ profile.profile_name }}</div>
            <div class="profile-card-code">{{ profile.profile_code }} / {{ profile.version }}</div>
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
            <ElTabs v-model="activeTab" class="profile-tabs">
              <ElTabPane label="总览" name="overview">
                <div class="overview-grid">
                  <div class="overview-item">
                    <span>画像编码</span>
                    <strong>{{ activeProfile.profile_code }}</strong>
                  </div>
                  <div class="overview-item">
                    <span>版本</span>
                    <strong>{{ activeProfile.version }}</strong>
                  </div>
                  <div class="overview-item">
                    <span>数据摘要</span>
                    <strong>{{ activeProfile.source_digest || '待生成' }}</strong>
                  </div>
                </div>
                <div class="generate-panel">
                  <ElInput
                    v-model="generationInstruction"
                    type="textarea"
                    :rows="4"
                    placeholder="可选：告诉模型这版画像更偏重哪些数据、行业或对抗风格。第一版默认用本地生成，不强制调模型。"
                  />
                  <BaseButton type="primary" :loading="generateLoading" @click="generateProfile">
                    根据数据生成画像
                  </BaseButton>
                </div>
              </ElTabPane>

              <ElTabPane label="可用数据" name="data">
                <div class="data-scope" v-loading="tabLoading">
                  <div class="source-picker">
                    <div v-for="source in sourceTypes" :key="source.type" class="source-row">
                      <div class="source-label">{{ source.label }}</div>
                      <ElSelect
                        filterable
                        clearable
                        placeholder="选择要授权给画像的数据"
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
                    <ElTableColumn label="类型" width="110">
                      <template #default="{ row }">{{ sourceLabel(row.source_type) }}</template>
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
                      <ElInput v-model="activeProfile.profile_json" type="textarea" :rows="10" />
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

    <ElDialog v-model="roleDialogVisible" :title="roleDialogTitle" width="820px" destroy-on-close>
      <ElForm label-position="top">
        <ElFormItem label="角色名称">
          <ElInput v-model="roleForm.role_name" clearable />
        </ElFormItem>
        <ElFormItem label="角色画像文本">
          <ElInput v-model="roleForm.profile_text" type="textarea" :rows="9" />
        </ElFormItem>
        <ElFormItem label="角色画像 JSON">
          <ElInput v-model="roleForm.profile_json" type="textarea" :rows="8" />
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
}

.profile-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  padding-bottom: 12px;

  h2 {
    margin: 2px 0 4px;
    font-size: 22px;
    line-height: 1.25;
  }

  p {
    margin: 0;
    color: #64748b;
  }
}

.eyebrow {
  color: #3b82f6;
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
  grid-template-columns: 300px minmax(0, 1fr);
  gap: 12px;
  min-height: 0;
  flex: 1;
}

.profile-list,
.profile-main {
  min-height: 0;
  border: 1px solid #dbe3ef;
  border-radius: 8px;
  background: #fff;
}

.profile-list {
  overflow: auto;
  padding: 10px;
}

.profile-card {
  padding: 12px;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  cursor: pointer;
  transition: border-color 0.15s ease, background 0.15s ease;

  & + & {
    margin-top: 10px;
  }

  &.active {
    border-color: #3b82f6;
    background: #eff6ff;
  }
}

.profile-card-title {
  font-weight: 700;
  color: #0f172a;
}

.profile-card-code {
  margin-top: 4px;
  color: #64748b;
  font-size: 13px;
}

.profile-card-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-top: 10px;
}

.profile-main {
  overflow: hidden;
  padding: 10px 14px 14px;
}

.profile-tabs {
  display: flex;
  flex-direction: column;
  height: 100%;

  :deep(.el-tabs__content) {
    flex: 1;
    min-height: 0;
  }

  :deep(.el-tab-pane) {
    height: 100%;
    min-height: 0;
  }
}

.overview-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 10px;
  margin-bottom: 12px;
}

.overview-item {
  padding: 12px;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  background: #f8fafc;

  span {
    display: block;
    color: #64748b;
    font-size: 12px;
  }

  strong {
    display: block;
    margin-top: 6px;
    color: #0f172a;
    word-break: break-all;
  }
}

.generate-panel {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: 10px;
  align-items: start;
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
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: 8px;
}

.source-row {
  min-width: 0;

  .source-label {
    margin-bottom: 4px;
    color: #475569;
    font-size: 12px;
    font-weight: 700;
  }
}

.editor-pane,
.role-list {
  height: 100%;
  min-height: 0;
  overflow: auto;
}

.role-card {
  display: grid;
  grid-template-columns: 220px minmax(0, 1fr) auto;
  gap: 12px;
  align-items: start;
  padding: 12px;
  border: 1px solid #e2e8f0;
  border-radius: 8px;

  & + & {
    margin-top: 10px;
  }

  strong {
    display: block;
    color: #0f172a;
  }

  span {
    display: block;
    margin-top: 4px;
    color: #64748b;
    font-size: 12px;
  }

  p {
    margin: 0;
    color: #334155;
    white-space: pre-wrap;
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
  color: #94a3b8;
}
</style>
