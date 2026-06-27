<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import type { UploadProps, UploadRequestOptions } from 'element-plus'
import {
  ElCard,
  ElCol,
  ElDialog,
  ElEmpty,
  ElForm,
  ElFormItem,
  ElInput,
  ElMessage,
  ElOption,
  ElRow,
  ElSelect,
  ElSwitch,
  ElTag,
  ElUpload
} from 'element-plus'
import { ContentWrap } from '@/components/ContentWrap'
import { BaseButton } from '@/components/Button'
import { dealAgentConfigApi } from '@/api/deal/agentConfig'
import { testModelChatApi } from '@/api/deal/agentRuntime'
import { uploadImageToOSSApi } from '@/api/vadmin/system/files'

defineOptions({ name: 'DealModelProvider' })

const loading = ref(false)
const saveLoading = ref(false)
const testLoading = ref(false)
const uploadLoading = ref(false)
const providerDialogVisible = ref(false)
const providerSaveLoading = ref(false)
const providerDialogTitle = ref('新增供应商')
const providers = ref<any[]>([])
const deployments = ref<any[]>([])
const keys = ref<any[]>([])
const selectedProviderId = ref<number>()
const selectedDeploymentId = ref<number>()
const chatReply = ref('')

const quickForm = reactive({
  api_key: '',
  model_icon_url: '',
  message: '你好，请用一句话回复模型已连通。'
})

const providerForm = reactive<Record<string, any>>({
  id: undefined,
  provider_code: '',
  provider_name: '',
  provider_type: 'openai_next',
  base_url: '',
  auth_type: 'bearer',
  enabled: 1,
  health_status: 'unknown',
  status: 1
})

const providerMap = computed(() =>
  providers.value.reduce<Record<number, any>>((map, item) => {
    map[item.id] = item
    return map
  }, {})
)

const keyMap = computed(() =>
  keys.value.reduce<Record<number, any>>((map, item) => {
    map[item.id] = item
    return map
  }, {})
)

const visibleDeployments = computed(() =>
  deployments.value.filter((item) => {
    const provider = providerMap.value[item.provider_id]
    return (
      item.status === 1 &&
      item.model_type === 'chat' &&
      item.model_code !== 'mock-chat' &&
      provider?.provider_type !== 'mock'
    )
  })
)

const providerCards = computed(() =>
  providers.value.filter((provider) => {
    if (provider.provider_type === 'mock') return false
    return provider.status !== 0
  })
)

const selectedProvider = computed(() =>
  selectedProviderId.value ? providerMap.value[selectedProviderId.value] : undefined
)

const selectedProviderDeployments = computed(() =>
  visibleDeployments.value.filter(
    (deployment) => deployment.provider_id === selectedProviderId.value
  )
)

const selectedDeployment = computed(() =>
  visibleDeployments.value.find((item) => item.id === selectedDeploymentId.value)
)

const selectedKey = computed(() =>
  selectedDeployment.value?.api_key_id
    ? keyMap.value[selectedDeployment.value.api_key_id]
    : undefined
)

const selectedChatEndpoint = computed(() => {
  const baseUrl = String(selectedProvider.value?.base_url || '').replace(/\/+$/, '')
  if (!baseUrl) return '-'
  if (baseUrl.endsWith('/chat/completions')) return baseUrl
  if (baseUrl.endsWith('/v1') || baseUrl.endsWith('/v4')) return `${baseUrl}/chat/completions`
  return `${baseUrl}/v1/chat/completions`
})

const keyPlaceholder = computed(() => {
  if (selectedKey.value?.api_key_masked)
    return `当前：${selectedKey.value.api_key_masked}，留空则不改`
  if (selectedKey.value?.env_var_name)
    return `当前绑定环境变量：${selectedKey.value.env_var_name}，留空则不改`
  return '粘贴 API Key'
})

const providerIcon = (provider: any) => {
  const deployment = visibleDeployments.value.find(
    (item) => item.provider_id === provider.id && item.model_icon_url
  )
  return deployment?.model_icon_url || ''
}

const providerModelCount = (providerId: number) =>
  visibleDeployments.value.filter((item) => item.provider_id === providerId).length

const displayInitial = (text: string) => (text || '?').trim().slice(0, 1).toUpperCase()

const deploymentLabel = (deployment: any) => {
  const provider = providerMap.value[deployment.provider_id]
  const providerName = provider?.provider_name || provider?.provider_code || '未绑定供应商'
  return `${providerName} / ${deployment.model_name || deployment.model_code}`
}

const selectDeployment = (deployment: any) => {
  if (!deployment) {
    selectedDeploymentId.value = undefined
    quickForm.api_key = ''
    quickForm.model_icon_url = ''
    chatReply.value = ''
    return
  }
  selectedProviderId.value = deployment.provider_id
  selectedDeploymentId.value = deployment.id
  quickForm.api_key = ''
  quickForm.model_icon_url = deployment.model_icon_url || ''
  chatReply.value = ''
}

const selectProvider = (provider: any) => {
  selectedProviderId.value = provider.id
  const current = selectedDeployment.value
  if (current?.provider_id === provider.id) return
  selectDeployment(visibleDeployments.value.find((item) => item.provider_id === provider.id))
}

const selectDeploymentById = (id: number) => {
  selectDeployment(visibleDeployments.value.find((item) => item.id === id))
}

const getDefaultDeployment = () =>
  visibleDeployments.value.find((item) => item.model_code === 'deepseek-v4-pro') ||
  visibleDeployments.value[0]

const loadData = async () => {
  loading.value = true
  try {
    const [providerRes, deploymentRes, keyRes] = await Promise.all([
      dealAgentConfigApi.list('model-providers', { limit: 200, v_order_field: 'sort' }),
      dealAgentConfigApi.list('model-deployments', { limit: 300, v_order_field: 'sort' }),
      dealAgentConfigApi.list('model-api-keys', { limit: 200, v_order_field: 'sort' })
    ])
    providers.value = providerRes.data || []
    deployments.value = deploymentRes.data || []
    keys.value = keyRes.data || []
    const current = visibleDeployments.value.find((item) => item.id === selectedDeploymentId.value)
    selectDeployment(current || getDefaultDeployment())
  } finally {
    loading.value = false
  }
}

const resetProviderForm = () => {
  Object.assign(providerForm, {
    id: undefined,
    provider_code: '',
    provider_name: '',
    provider_type: 'openai_next',
    base_url: '',
    auth_type: 'bearer',
    enabled: 1,
    health_status: 'unknown',
    status: 1
  })
}

const openAddProvider = () => {
  resetProviderForm()
  providerDialogTitle.value = '新增供应商'
  providerDialogVisible.value = true
}

const openEditProvider = () => {
  if (!selectedProvider.value) return
  resetProviderForm()
  Object.assign(providerForm, {
    id: selectedProvider.value.id,
    provider_code: selectedProvider.value.provider_code,
    provider_name: selectedProvider.value.provider_name,
    provider_type: selectedProvider.value.provider_type,
    base_url: selectedProvider.value.base_url,
    auth_type: selectedProvider.value.auth_type || 'bearer',
    enabled: selectedProvider.value.enabled,
    health_status: selectedProvider.value.health_status || 'unknown',
    status: selectedProvider.value.status
  })
  providerDialogTitle.value = '编辑供应商'
  providerDialogVisible.value = true
}

const saveProvider = async () => {
  if (!providerForm.provider_code || !providerForm.provider_name || !providerForm.base_url) {
    ElMessage.warning('请填写供应商编码、名称和 Base URL')
    return
  }
  providerSaveLoading.value = true
  try {
    const payload = { ...providerForm }
    const res = payload.id
      ? await dealAgentConfigApi.update('model-providers', payload)
      : await dealAgentConfigApi.create('model-providers', payload)
    providerDialogVisible.value = false
    ElMessage.success('供应商已保存')
    await loadData()
    selectedProviderId.value = res.data?.id || payload.id || selectedProviderId.value
  } finally {
    providerSaveLoading.value = false
  }
}

const updateDeploymentIcon = async (iconUrl: string) => {
  const deployment = selectedDeployment.value
  if (!deployment) return
  await dealAgentConfigApi.update('model-deployments', {
    id: deployment.id,
    model_icon_url: iconUrl,
    status: deployment.status
  })
}

const beforeIconUpload: UploadProps['beforeUpload'] = (rawFile) => {
  const acceptTypes = ['image/png', 'image/jpeg', 'image/gif', 'image/x-icon']
  if (!acceptTypes.includes(rawFile.type)) {
    ElMessage.error('图标只支持 PNG/JPG/JPEG/GIF/ICO')
    return false
  }
  if (rawFile.size / 1024 / 1024 > 2) {
    ElMessage.error('图标大小不能超过 2MB')
    return false
  }
  return true
}

const uploadModelIcon = async (options: UploadRequestOptions) => {
  if (!selectedDeployment.value) {
    ElMessage.warning('请先选择可用模型')
    return
  }
  uploadLoading.value = true
  try {
    const data = new FormData()
    data.append('file', options.file)
    data.append('path', 'deal/model-icons')
    const res = await uploadImageToOSSApi(data)
    const url = res.data
    quickForm.model_icon_url = url
    await updateDeploymentIcon(url)
    options.onSuccess?.(res)
    ElMessage.success('图标已上传')
    await loadData()
  } catch (error) {
    options.onError?.(error as any)
    throw error
  } finally {
    uploadLoading.value = false
  }
}

const saveKey = async () => {
  const deployment = selectedDeployment.value
  const provider = selectedProvider.value
  if (!deployment || !provider) {
    ElMessage.warning('请先选择供应商和可用模型')
    return
  }
  if (!quickForm.api_key) {
    ElMessage.warning('请输入新的 API Key')
    return
  }
  saveLoading.value = true
  try {
    let apiKeyId = deployment.api_key_id
    const keyPayload = {
      id: apiKeyId,
      provider_id: provider.id,
      key_name: `${provider.provider_code} Key`,
      api_key: quickForm.api_key,
      env_var_name: '',
      status: 1
    }
    const keyRes = apiKeyId
      ? await dealAgentConfigApi.update('model-api-keys', keyPayload)
      : await dealAgentConfigApi.create('model-api-keys', keyPayload)
    apiKeyId = keyRes.data?.id || apiKeyId
    await dealAgentConfigApi.update('model-deployments', {
      id: deployment.id,
      api_key_id: apiKeyId,
      status: deployment.status
    })
    ElMessage.success('API Key 已保存')
    quickForm.api_key = ''
    await loadData()
  } finally {
    saveLoading.value = false
  }
}

const testChat = async () => {
  const deployment = selectedDeployment.value
  if (!deployment) {
    ElMessage.warning('请先选择可用模型')
    return
  }
  testLoading.value = true
  chatReply.value = ''
  try {
    const res = await testModelChatApi(deployment.id, {
      message: quickForm.message,
      api_key: quickForm.api_key || undefined
    })
    chatReply.value = res.data?.content || '模型已返回空响应'
    ElMessage.success('模型联通成功')
  } finally {
    testLoading.value = false
  }
}

onMounted(loadData)
</script>

<template>
  <ContentWrap class="model-provider-wrap">
    <div class="model-console-header">
      <div>
        <div class="deal-page-kicker">Agent 角色配置</div>
        <h2>模型供应商配置</h2>
        <p>选择供应商后从可用模型下拉中配置 Key，可上传本地图标到 MinIO 并做聊天测试。</p>
      </div>
      <div class="header-actions">
        <BaseButton @click="openAddProvider">新增供应商</BaseButton>
        <BaseButton type="primary" :loading="loading" @click="loadData">刷新</BaseButton>
      </div>
    </div>

    <ElRow :gutter="16">
      <ElCol :xs="24" :lg="9">
        <div v-loading="loading" class="provider-list">
          <ElCard
            v-for="provider in providerCards"
            :key="provider.id"
            shadow="never"
            class="provider-card"
            :class="{ active: provider.id === selectedProviderId }"
            @click="selectProvider(provider)"
          >
            <div class="provider-main">
              <div class="provider-logo">
                <img v-if="providerIcon(provider)" :src="providerIcon(provider)" alt="" />
                <span v-else>{{
                  displayInitial(provider.provider_name || provider.provider_code)
                }}</span>
              </div>
              <div class="provider-copy">
                <strong>{{ provider.provider_name }}</strong>
                <span>{{ provider.provider_code }}</span>
                <small>{{ provider.base_url || '-' }}</small>
              </div>
            </div>
            <div class="provider-tags">
              <ElTag size="small" :type="provider.enabled === 1 ? 'success' : 'info'">
                {{ provider.enabled === 1 ? '启用' : '停用' }}
              </ElTag>
              <ElTag size="small" type="success"
                >{{ providerModelCount(provider.id) }} 个模型</ElTag
              >
            </div>
          </ElCard>
          <ElEmpty v-if="!providerCards.length && !loading" description="暂无可用供应商" />
        </div>
      </ElCol>

      <ElCol :xs="24" :lg="15">
        <ElCard shadow="never" class="model-detail-card">
          <template v-if="selectedProvider && selectedDeployment">
            <div class="selected-provider">
              <div class="provider-logo large">
                <img v-if="quickForm.model_icon_url" :src="quickForm.model_icon_url" alt="" />
                <span v-else>{{ displayInitial(selectedProvider.provider_name) }}</span>
              </div>
              <div>
                <h3>{{ selectedProvider.provider_name }}</h3>
                <p>{{ selectedProvider.base_url || '-' }}</p>
                <p class="endpoint-line">Chat Endpoint：{{ selectedChatEndpoint }}</p>
              </div>
            </div>

            <ElForm label-position="top" class="model-form">
              <ElFormItem label="可用模型">
                <ElSelect
                  v-model="selectedDeploymentId"
                  filterable
                  class="deal-form-full"
                  @change="selectDeploymentById"
                >
                  <ElOption
                    v-for="deployment in selectedProviderDeployments"
                    :key="deployment.id"
                    :label="deploymentLabel(deployment)"
                    :value="deployment.id"
                  />
                </ElSelect>
              </ElFormItem>

              <ElEmpty
                v-if="!selectedProviderDeployments.length"
                description="该供应商暂无可用模型"
                class="provider-empty"
              />

              <ElFormItem label="API Key">
                <ElInput
                  v-model="quickForm.api_key"
                  type="password"
                  show-password
                  clearable
                  :placeholder="keyPlaceholder"
                />
              </ElFormItem>

              <ElFormItem label="模型图标">
                <div class="icon-upload-row">
                  <ElInput
                    v-model="quickForm.model_icon_url"
                    readonly
                    placeholder="上传后自动保存 MinIO URL"
                  />
                  <ElUpload
                    :show-file-list="false"
                    :http-request="uploadModelIcon"
                    :before-upload="beforeIconUpload"
                  >
                    <BaseButton :loading="uploadLoading">上传图标</BaseButton>
                  </ElUpload>
                </div>
              </ElFormItem>

              <ElFormItem label="测试消息">
                <ElInput v-model="quickForm.message" type="textarea" :rows="3" />
              </ElFormItem>
            </ElForm>

            <div class="model-actions">
              <BaseButton @click="openEditProvider">编辑供应商</BaseButton>
              <BaseButton type="primary" :loading="saveLoading" @click="saveKey"
                >保存 Key</BaseButton
              >
              <BaseButton :loading="testLoading" @click="testChat">聊天测试</BaseButton>
            </div>

            <div v-if="chatReply" class="chat-reply">
              <div class="reply-title">模型回复</div>
              <p>{{ chatReply }}</p>
            </div>
          </template>
          <ElEmpty v-else description="请选择一个供应商" />
        </ElCard>
      </ElCol>
    </ElRow>
  </ContentWrap>

  <ElDialog
    v-model="providerDialogVisible"
    :title="providerDialogTitle"
    width="620px"
    destroy-on-close
  >
    <ElForm label-position="top">
      <ElFormItem label="供应商编码">
        <ElInput v-model="providerForm.provider_code" clearable placeholder="例如 open-ainext" />
      </ElFormItem>
      <ElFormItem label="供应商名称">
        <ElInput v-model="providerForm.provider_name" clearable placeholder="例如 open-ainext" />
      </ElFormItem>
      <ElFormItem label="供应商类型">
        <ElSelect
          v-model="providerForm.provider_type"
          filterable
          allow-create
          class="deal-form-full"
        >
          <ElOption label="OpenAI Compatible" value="openai_next" />
          <ElOption label="DeepSeek" value="deepseek" />
          <ElOption label="智谱 GLM" value="zhipu" />
          <ElOption label="通义兼容模式" value="dashscope" />
          <ElOption label="Ollama" value="ollama" />
          <ElOption label="vLLM" value="vllm" />
        </ElSelect>
      </ElFormItem>
      <ElFormItem label="Base URL">
        <ElInput
          v-model="providerForm.base_url"
          clearable
          placeholder="https://api.openai-next.com/v1"
        />
      </ElFormItem>
      <ElFormItem label="认证类型">
        <ElSelect v-model="providerForm.auth_type" class="deal-form-full">
          <ElOption label="Bearer" value="bearer" />
          <ElOption label="X-API-Key" value="api_key_header" />
          <ElOption label="None" value="none" />
        </ElSelect>
      </ElFormItem>
      <ElFormItem label="启用">
        <ElSwitch v-model="providerForm.enabled" :active-value="1" :inactive-value="0" />
      </ElFormItem>
    </ElForm>
    <template #footer>
      <BaseButton @click="providerDialogVisible = false">取消</BaseButton>
      <BaseButton type="primary" :loading="providerSaveLoading" @click="saveProvider"
        >保存</BaseButton
      >
    </template>
  </ElDialog>
</template>

<style scoped lang="less">
.model-provider-wrap {
  margin-top: 16px;
}

.model-console-header {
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

.header-actions,
.provider-tags {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  justify-content: flex-end;
}

.provider-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
  min-height: 240px;
}

.provider-card {
  border-radius: 8px;
  cursor: pointer;
  border-color: var(--el-border-color-light);
  transition:
    border-color 0.16s ease,
    background-color 0.16s ease;

  &.active {
    border-color: var(--el-color-primary);
    background: var(--el-color-primary-light-9);
  }

  :deep(.el-card__body) {
    display: flex;
    justify-content: space-between;
    gap: 12px;
    align-items: center;
  }
}

.provider-main,
.selected-provider {
  display: flex;
  gap: 12px;
  align-items: center;
  min-width: 0;
}

.provider-logo {
  width: 44px;
  height: 44px;
  display: grid;
  place-items: center;
  flex: 0 0 auto;
  border: 1px solid var(--el-border-color-light);
  border-radius: 8px;
  background: var(--el-fill-color-lighter);
  color: var(--el-color-primary);
  font-weight: 700;

  &.large {
    width: 56px;
    height: 56px;
    font-size: 20px;
  }

  img {
    width: 100%;
    height: 100%;
    object-fit: contain;
    border-radius: 8px;
  }
}

.provider-copy {
  display: flex;
  flex-direction: column;
  min-width: 0;

  strong,
  span,
  small {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  span,
  small {
    color: var(--el-text-color-secondary);
  }
}

.model-detail-card {
  border-radius: 8px;
  min-height: 420px;
}

.selected-provider {
  margin-bottom: 18px;

  h3 {
    margin: 0 0 6px;
    font-size: 18px;
  }

  p {
    margin: 0;
    color: var(--el-text-color-secondary);
    word-break: break-all;
  }
}

.endpoint-line {
  margin-top: 4px !important;
  font-size: 13px;
}

.model-form {
  max-width: 960px;
}

.provider-empty {
  margin: 4px 0 16px;
}

.deal-form-full {
  width: 100%;
}

.icon-upload-row {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: 8px;
  width: 100%;
}

.model-actions {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  justify-content: flex-end;
}

.chat-reply {
  margin-top: 16px;
  padding: 12px;
  border: 1px solid var(--el-border-color-light);
  border-radius: 8px;
  background: var(--el-fill-color-lighter);

  p {
    margin: 6px 0 0;
    line-height: 1.6;
    white-space: pre-wrap;
  }
}

.reply-title {
  font-weight: 600;
  color: var(--el-text-color-primary);
}

@media (max-width: 768px) {
  .model-console-header {
    flex-direction: column;
  }

  .provider-card :deep(.el-card__body) {
    align-items: flex-start;
    flex-direction: column;
  }

  .icon-upload-row {
    grid-template-columns: 1fr;
  }
}
</style>
