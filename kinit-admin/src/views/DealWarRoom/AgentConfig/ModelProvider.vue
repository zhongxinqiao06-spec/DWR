<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import type { UploadProps, UploadRequestOptions } from 'element-plus'
import {
  ElDialog,
  ElEmpty,
  ElForm,
  ElFormItem,
  ElInput,
  ElMessage,
  ElOption,
  ElSelect,
  ElSwitch,
  ElUpload
} from 'element-plus'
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
const activeTab = ref<'base' | 'key' | 'models'>('key')

const configTabs = [
  { label: '基础信息', value: 'base' as const },
  { label: 'API Key', value: 'key' as const },
  { label: '模型列表', value: 'models' as const }
]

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

const providerKeyConfigured = (providerId: number) =>
  visibleDeployments.value
    .filter((item) => item.provider_id === providerId)
    .some((item) => item.api_key_id && keyMap.value[item.api_key_id])

const providerStatusClass = (provider: any) => {
  if (provider.enabled !== 1) return 'disabled'
  if (!providerKeyConfigured(provider.id)) return 'warning'
  return 'enabled'
}

const providerStatusText = (provider: any) => {
  if (provider.enabled !== 1) return '停用'
  if (!providerKeyConfigured(provider.id)) return '待配置'
  return '启用'
}

const overview = computed(() => ({
  enabledProviders: providerCards.value.filter((item) => item.enabled === 1).length,
  availableModels: visibleDeployments.value.length,
  missingKeys: providerCards.value.filter(
    (item) => item.enabled === 1 && !providerKeyConfigured(item.id)
  ).length,
  lastTest: testLoading.value ? '测试中' : chatReply.value ? '正常' : '--'
}))

const testResultStatus = computed(() => {
  if (testLoading.value) return '测试中'
  if (chatReply.value) return '成功'
  return '等待测试'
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
  return deployment.model_name || deployment.model_code || `#${deployment.id}`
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
  activeTab.value = 'key'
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
  <div class="model-provider-wrap">
    <div class="model-provider-page">
      <section class="page-hero">
        <div>
          <div class="hero-tag">Agent 角色配置</div>
          <h1>模型与密钥</h1>
          <p>选择供应商后从可用模型下拉中配置 Key，可上传本地图标到 MinIO 并做聊天测试。</p>
        </div>
        <div class="hero-actions">
          <BaseButton @click="loadData">刷新状态</BaseButton>
          <BaseButton type="primary" @click="openAddProvider">新增供应商</BaseButton>
        </div>
      </section>

      <section class="overview-grid">
        <div class="overview-card">
          <span>已启用供应商</span>
          <strong>{{ overview.enabledProviders }}</strong>
          <em>Providers Enabled</em>
        </div>
        <div class="overview-card">
          <span>可用模型</span>
          <strong>{{ overview.availableModels }}</strong>
          <em>Models Available</em>
        </div>
        <div class="overview-card warning">
          <span>缺失 Key</span>
          <strong>{{ overview.missingKeys }}</strong>
          <em>Need Configuration</em>
        </div>
        <div class="overview-card success">
          <span>最近测试</span>
          <strong>{{ overview.lastTest }}</strong>
          <em>Connectivity</em>
        </div>
      </section>

      <section v-loading="loading" class="workspace-grid">
        <aside class="provider-panel dw-panel">
          <div class="panel-title">
            <div>
              <h2>供应商接入</h2>
              <p>选择一个模型供应商进行配置</p>
            </div>
            <span class="tiny-badge">Provider</span>
          </div>

          <div class="provider-list">
            <button
              v-for="provider in providerCards"
              :key="provider.id"
              type="button"
              class="provider-card"
              :class="{ active: provider.id === selectedProviderId }"
              @click="selectProvider(provider)"
            >
              <div class="provider-logo">
                <img v-if="providerIcon(provider)" :src="providerIcon(provider)" alt="" />
                <span v-else>{{
                  displayInitial(provider.provider_name || provider.provider_code)
                }}</span>
              </div>
              <div class="provider-main">
                <div class="provider-row">
                  <strong>{{ provider.provider_name }}</strong>
                  <span class="status" :class="providerStatusClass(provider)">
                    {{ providerStatusText(provider) }}
                  </span>
                </div>
                <p>{{ provider.provider_type }}</p>
                <small>{{ provider.base_url || '-' }}</small>
                <div class="provider-meta">
                  <span>{{ providerModelCount(provider.id) }} 个模型</span>
                  <span :class="{ danger: !providerKeyConfigured(provider.id) }">
                    {{ providerKeyConfigured(provider.id) ? 'Key 已配置' : 'Key 缺失' }}
                  </span>
                </div>
              </div>
            </button>
            <ElEmpty v-if="!providerCards.length && !loading" description="暂无可用供应商" />
          </div>
        </aside>

        <main v-if="selectedProvider && selectedDeployment" class="config-panel dw-panel">
          <div class="config-header">
            <div class="provider-logo large">
              <img v-if="quickForm.model_icon_url" :src="quickForm.model_icon_url" alt="" />
              <span v-else>{{ displayInitial(selectedProvider.provider_name) }}</span>
            </div>
            <div>
              <h2>{{ selectedProvider.provider_name }}</h2>
              <p>{{ selectedProvider.provider_type }} · {{ selectedProvider.base_url || '-' }}</p>
            </div>
            <span class="status" :class="providerStatusClass(selectedProvider)">
              {{ providerStatusText(selectedProvider) }}
            </span>
          </div>

          <div class="config-tabs">
            <button
              v-for="tab in configTabs"
              :key="tab.value"
              type="button"
              :class="{ active: activeTab === tab.value }"
              @click="activeTab = tab.value"
            >
              {{ tab.label }}
            </button>
          </div>

          <div v-if="activeTab === 'base'" class="tab-content">
            <div class="form-grid">
              <label class="field">
                <span>供应商名称</span>
                <ElInput :model-value="selectedProvider.provider_name" readonly />
              </label>
              <label class="field">
                <span>接入类型</span>
                <ElInput :model-value="selectedProvider.provider_type" readonly />
              </label>
              <label class="field full">
                <span>Base URL</span>
                <ElInput :model-value="selectedProvider.base_url || '-'" readonly />
              </label>
              <label class="field full">
                <span>Chat Endpoint</span>
                <ElInput :model-value="selectedChatEndpoint" readonly />
              </label>
              <label class="field">
                <span>当前模型</span>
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
              </label>
              <label class="field">
                <span>启用状态</span>
                <ElInput
                  :model-value="selectedProvider.enabled === 1 ? '启用' : '停用'"
                  readonly
                />
              </label>
            </div>
            <div class="action-row">
              <BaseButton @click="openEditProvider">编辑供应商</BaseButton>
            </div>
          </div>

          <div v-else-if="activeTab === 'key'" class="tab-content">
            <div class="key-status-card">
              <div>
                <h3>{{ selectedKey?.key_name || `${selectedProvider.provider_code} Key` }}</h3>
                <p>
                  {{
                    selectedKey
                      ? '当前密钥已绑定，系统不会展示完整 Key。'
                      : '当前供应商尚未配置 API Key。'
                  }}
                </p>
              </div>
              <span :class="['key-dot', selectedKey ? 'ok' : 'bad']"></span>
            </div>

            <ElForm label-position="top" class="model-form">
              <ElFormItem label="更新 API Key">
                <ElInput
                  v-model="quickForm.api_key"
                  type="password"
                  show-password
                  clearable
                  :placeholder="keyPlaceholder"
                />
              </ElFormItem>
            </ElForm>

            <div class="secure-note">
              Key 保存后将绑定到当前模型部署，留空则保持现有密钥不变。
            </div>

            <div class="action-row">
              <BaseButton type="primary" :loading="saveLoading" @click="saveKey">
                保存 Key
              </BaseButton>
            </div>
          </div>

          <div v-else class="tab-content">
            <ElEmpty
              v-if="!selectedProviderDeployments.length"
              description="该供应商暂无可用模型"
              class="provider-empty"
            />
            <div v-else class="model-chip-list">
              <div
                v-for="deployment in selectedProviderDeployments"
                :key="deployment.id"
                class="model-chip-card"
                :class="{ selected: deployment.id === selectedDeploymentId }"
                @click="selectDeploymentById(deployment.id)"
              >
                <div>
                  <strong>{{ deploymentLabel(deployment) }}</strong>
                  <p>{{ deployment.model_code }}</p>
                </div>
                <div class="tag-row">
                  <span>{{ deployment.model_type || 'chat' }}</span>
                  <span>{{ deployment.api_key_id ? 'Key 已绑定' : 'Key 缺失' }}</span>
                </div>
              </div>
            </div>

            <ElForm label-position="top" class="model-form model-icon-form">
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
            </ElForm>
          </div>
        </main>

        <main v-else class="config-panel dw-panel config-empty">
          <ElEmpty description="请选择一个供应商" />
        </main>

        <aside class="test-panel dw-panel">
          <div class="panel-title">
            <div>
              <h2>测试控制台</h2>
              <p>验证供应商与模型是否可用</p>
            </div>
            <span class="tiny-badge live">Console</span>
          </div>

          <div class="test-current">
            <span>当前供应商</span>
            <strong>{{ selectedProvider?.provider_name || '未选择' }}</strong>
          </div>

          <div class="test-field">
            <span class="field-label">测试模型</span>
            <ElSelect
              v-model="selectedDeploymentId"
              filterable
              class="deal-form-full"
              :disabled="!selectedProviderDeployments.length"
              @change="selectDeploymentById"
            >
              <ElOption
                v-for="deployment in selectedProviderDeployments"
                :key="deployment.id"
                :label="deploymentLabel(deployment)"
                :value="deployment.id"
              />
            </ElSelect>
          </div>

          <div class="test-field">
            <span class="field-label">测试消息</span>
            <ElInput v-model="quickForm.message" type="textarea" :rows="4" />
          </div>

          <BaseButton
            type="primary"
            class="full-btn"
            :loading="testLoading"
            :disabled="!selectedDeployment"
            @click="testChat"
          >
            开始连通性测试
          </BaseButton>

          <div class="console-box">
            <div class="console-line">
              <span>Status</span>
              <strong :class="chatReply ? 'success-text' : testLoading ? 'warning-text' : ''">
                {{ testResultStatus }}
              </strong>
            </div>
            <div class="console-line">
              <span>Endpoint</span>
              <strong class="endpoint-value">{{ selectedChatEndpoint }}</strong>
            </div>
            <pre>{{ chatReply || '点击「开始连通性测试」后，这里会展示模型返回结果。' }}</pre>
          </div>
        </aside>
      </section>

      <section v-if="selectedProvider && selectedProviderDeployments.length" class="matrix-panel dw-panel">
        <div class="panel-title">
          <div>
            <h2>模型能力矩阵</h2>
            <p>当前供应商下可用模型与密钥绑定状态</p>
          </div>
          <span class="tiny-badge">Model Matrix</span>
        </div>

        <div class="matrix-table">
          <div class="matrix-row matrix-head">
            <span>模型名称</span>
            <span>编码</span>
            <span>类型</span>
            <span>Key 绑定</span>
            <span>排序</span>
            <span>状态</span>
          </div>

          <div
            v-for="deployment in selectedProviderDeployments"
            :key="deployment.id"
            class="matrix-row"
            :class="{ selected: deployment.id === selectedDeploymentId }"
            @click="selectDeploymentById(deployment.id)"
          >
            <span>{{ deploymentLabel(deployment) }}</span>
            <span>{{ deployment.model_code }}</span>
            <span>{{ deployment.model_type || 'chat' }}</span>
            <span>{{ deployment.api_key_id ? '已绑定' : '缺失' }}</span>
            <span>{{ deployment.sort ?? '-' }}</span>
            <span>
              <b class="status enabled">{{ deployment.status === 1 ? '可用' : '停用' }}</b>
            </span>
          </div>
        </div>
      </section>
    </div>
  </div>

  <ElDialog
    v-model="providerDialogVisible"
    :title="providerDialogTitle"
    width="760px"
    destroy-on-close
    class="model-provider-dialog"
  >
    <ElForm label-position="top" class="form-grid">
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
      <BaseButton type="primary" :loading="providerSaveLoading" @click="saveProvider">
        保存
      </BaseButton>
    </template>
  </ElDialog>
</template>

<style scoped lang="less">
@mp-radius: 10px;
@mp-radius-sm: 6px;
@mp-border: rgba(148, 162, 194, 0.18);
@mp-border-subtle: rgba(148, 162, 194, 0.1);
@mp-surface: rgba(40, 46, 60, 0.9);
@mp-surface-hover: rgba(52, 60, 76, 0.92);
@mp-text: #eef1f8;
@mp-text-sub: #b0b8cc;
@mp-text-dim: #6e7488;
@mp-purple: var(--dw-neon-purple);
@mp-purple-light: var(--dw-electric-purple);
@mp-purple-soft: rgba(var(--dw-electric-purple-rgb), 0.14);
@mp-purple-active: rgba(var(--dw-electric-purple-rgb), 0.22);
@mp-neon: rgba(var(--dw-laser-pink-rgb), 0.4);
@mp-neon-soft: rgba(var(--dw-electric-purple-rgb), 0.18);

.mp-glow-frame() {
  position: relative;
  isolation: isolate;
  overflow: hidden;
  background:
    linear-gradient(90deg, rgba(var(--dw-laser-pink-rgb), 0.42), transparent 48px) left top / 82px 1px no-repeat,
    linear-gradient(180deg, rgba(var(--dw-electric-purple-rgb), 0.36), transparent 48px) left top / 1px 82px no-repeat,
    linear-gradient(270deg, rgba(var(--dw-cyber-cyan-rgb), 0.34), transparent 56px) right bottom / 98px 1px no-repeat,
    linear-gradient(0deg, rgba(var(--dw-cyber-cyan-rgb), 0.28), transparent 56px) right bottom / 1px 98px no-repeat,
    radial-gradient(circle at 92% 82%, rgba(var(--dw-cyber-cyan-rgb), 0.14) 0%, transparent 18%),
    linear-gradient(165deg, rgba(var(--dw-electric-purple-rgb), 0.07) 0%, transparent 30%),
    linear-gradient(180deg, rgba(46, 53, 68, 0.94) 0%, rgba(32, 38, 50, 0.96) 100%);
  border: 1px solid rgba(148, 162, 194, 0.18);
  box-shadow:
    0 6px 18px rgba(4, 6, 12, 0.42),
    inset 0 0 18px rgba(var(--dw-electric-purple-rgb), 0.05),
    inset 0 1px 0 rgba(200, 210, 230, 0.08);
  transition:
    border-color 0.18s ease,
    box-shadow 0.18s ease,
    transform 0.18s ease;

  &::before {
    content: '';
    position: absolute;
    top: 0;
    left: 10%;
    right: 10%;
    height: 1px;
    pointer-events: none;
    z-index: 2;
    background: linear-gradient(
      90deg,
      transparent 0%,
      rgba(var(--dw-electric-purple-rgb), 0.34) 30%,
      rgba(var(--dw-cyber-cyan-rgb), 0.3) 70%,
      transparent 100%
    );
  }

  &::after {
    content: '';
    position: absolute;
    inset: 0;
    pointer-events: none;
    border-radius: inherit;
    z-index: 2;
    background:
      radial-gradient(circle at 0 0, rgba(var(--dw-laser-pink-rgb), 0.58) 0, rgba(var(--dw-electric-purple-rgb), 0.22) 2px, transparent 8px),
      radial-gradient(circle at 100% 0, rgba(var(--dw-laser-pink-rgb), 0.42) 0, rgba(var(--dw-electric-purple-rgb), 0.16) 2px, transparent 8px),
      radial-gradient(circle at 100% 100%, rgba(var(--dw-cyber-cyan-rgb), 0.46) 0, rgba(var(--dw-cyber-cyan-rgb), 0.18) 2px, transparent 9px),
      radial-gradient(circle at 0 100%, rgba(var(--dw-cyber-cyan-rgb), 0.32) 0, rgba(var(--dw-cyber-cyan-rgb), 0.12) 2px, transparent 8px);
  }

  &:hover {
    border-color: rgba(var(--dw-electric-purple-rgb), 0.28);
    box-shadow:
      0 10px 26px rgba(4, 6, 12, 0.5),
      0 0 0 1px rgba(var(--dw-cyber-cyan-rgb), 0.08),
      inset 0 0 20px rgba(var(--dw-electric-purple-rgb), 0.05),
      inset 0 1px 0 rgba(200, 210, 230, 0.1);
    transform: translateY(-1px);
  }
}

.mp-glow-frame-soft() {
  position: relative;
  background: rgba(148, 162, 194, 0.03);
  border: 1px solid rgba(148, 162, 194, 0.18);
  box-shadow:
    0 4px 12px rgba(4, 6, 12, 0.32),
    inset 0 0 14px rgba(var(--dw-electric-purple-rgb), 0.04);
}

.model-provider-wrap {
  min-height: 100%;
  color: @mp-text;
}

.model-provider-page {
  min-height: 100%;
  max-width: 100%;
  overflow-x: hidden;
  padding: 4px 0 0;
  color: @mp-text;
  box-sizing: border-box;

  :deep(.el-loading-mask) {
    background-color: rgba(8, 10, 16, 0.65) !important;
  }
}

.page-hero {
  padding: 20px 24px;
  margin-bottom: 16px;
  border-radius: @mp-radius;
  display: flex;
  align-items: center;
  justify-content: space-between;
  .mp-glow-frame();

  > * {
    position: relative;
    z-index: 3;
  }
}

.hero-tag,
.tiny-badge {
  display: inline-flex;
  align-items: center;
  height: 24px;
  padding: 0 10px;
  border-radius: @mp-radius-sm;
  color: @mp-purple-light;
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.02em;
  background: @mp-purple-soft;
  border: none;
}

.tiny-badge.live {
  color: @mp-text-sub;
  background: rgba(255, 255, 255, 0.05);
}

.page-hero h1 {
  margin: 8px 0 6px;
  font-size: 26px;
  line-height: 1.2;
  font-weight: 700;
  color: @mp-text;
}

.page-hero p {
  margin: 0;
  color: @mp-text-sub;
  font-size: 13px;
  line-height: 1.5;
}

.hero-actions {
  display: flex;
  align-items: center;
  gap: 10px;
}

.overview-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 12px;
  margin-bottom: 16px;
}

.overview-card,
.dw-panel {
  .mp-glow-frame();
}

.overview-card {
  padding: 16px;
  border-radius: @mp-radius;

  > * {
    position: relative;
    z-index: 3;
  }

  span {
    color: @mp-text-sub;
    font-size: 12px;
  }

  strong {
    display: block;
    margin: 8px 0 4px;
    font-size: 26px;
    line-height: 1;
    font-weight: 700;
    color: @mp-text;
  }

  em {
    color: @mp-text-dim;
    font-size: 11px;
    font-style: normal;
  }

  &.warning strong {
    color: #c4a0ff;
  }

  &.success strong {
    color: #9d8cff;
  }
}

.workspace-grid {
  display: grid;
  grid-template-columns: minmax(0, 280px) minmax(0, 1fr) minmax(0, 300px);
  gap: 14px;
  align-items: stretch;
  max-width: 100%;
  min-width: 0;
}

.dw-panel {
  border-radius: @mp-radius;
  overflow: hidden;

  > .panel-title,
  > .config-header,
  > .config-tabs,
  > .tab-content,
  > .provider-list,
  > .matrix-table,
  > .test-field,
  > .test-current,
  > .full-btn,
  > .console-box,
  > .config-empty {
    position: relative;
    z-index: 3;
  }
}

.provider-panel,
.config-panel,
.test-panel {
  min-height: 580px;
}

.config-empty {
  display: flex;
  align-items: center;
  justify-content: center;
}

.panel-title {
  padding: 16px 18px;
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  border-bottom: 1px solid rgba(150, 110, 230, 0.2);
  background: linear-gradient(180deg, rgba(var(--dw-electric-purple-rgb), 0.08) 0%, transparent 100%);

  h2 {
    margin: 0;
    font-size: 15px;
    font-weight: 600;
    color: @mp-text;
  }

  p {
    margin: 4px 0 0;
    color: @mp-text-dim;
    font-size: 12px;
  }
}

.provider-list {
  height: calc(100% - 56px);
  padding: 12px;
  overflow: auto;
}

.provider-card {
  width: 100%;
  margin-bottom: 8px;
  padding: 12px;
  border-radius: @mp-radius-sm;
  display: flex;
  gap: 10px;
  text-align: left;
  cursor: pointer;
  color: @mp-text;
  background: transparent;
  border: 1px solid transparent;
  transition: background 0.15s ease, border-color 0.15s ease;

  &:hover {
    background: @mp-purple-soft;
    border-color: @mp-border-subtle;
  }

  &.active {
    background: @mp-purple-active;
    border-color: @mp-border;
    border-left: 3px solid @mp-purple;
    padding-left: 10px;
  }
}

.provider-logo {
  width: 40px;
  height: 40px;
  flex: none;
  border-radius: @mp-radius-sm;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #c4b5fd;
  font-size: 16px;
  font-weight: 600;
  background: @mp-purple-soft;
  overflow: hidden;

  &.large {
    width: 52px;
    height: 52px;
    font-size: 22px;
  }

  img {
    width: 100%;
    height: 100%;
    object-fit: contain;
  }
}

.provider-main {
  flex: 1;
  min-width: 0;
}

.provider-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;

  strong {
    font-size: 14px;
    font-weight: 600;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
}

.provider-main p,
.provider-main small {
  display: block;
  margin: 3px 0 0;
  color: @mp-text-sub;
  font-size: 12px;
}

.provider-main small {
  color: @mp-text-dim;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.provider-meta {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
  margin-top: 8px;

  span {
    padding: 2px 8px;
    border-radius: @mp-radius-sm;
    color: @mp-text-sub;
    font-size: 11px;
    background: rgba(255, 255, 255, 0.04);
  }

  .danger {
    color: #c4a0ff;
    background: @mp-purple-soft;
  }
}

.status {
  display: inline-flex;
  align-items: center;
  height: 22px;
  padding: 0 8px;
  border-radius: @mp-radius-sm;
  font-size: 11px;
  font-weight: 500;
  flex-shrink: 0;

  &.enabled {
    color: var(--dw-electric-purple);
    background: @mp-purple-soft;
  }

  &.warning {
    color: #c4a0ff;
    background: rgba(var(--dw-electric-purple-rgb), 0.1);
  }

  &.disabled {
    color: @mp-text-dim;
    background: rgba(255, 255, 255, 0.04);
  }
}

.config-header {
  padding: 16px 18px;
  display: flex;
  align-items: center;
  gap: 14px;
  border-bottom: 1px solid rgba(150, 110, 230, 0.2);
  background: linear-gradient(180deg, rgba(var(--dw-electric-purple-rgb), 0.06) 0%, transparent 100%);

  h2 {
    margin: 0;
    font-size: 18px;
    font-weight: 600;
  }

  p {
    margin: 4px 0 0;
    color: @mp-text-sub;
    font-size: 12px;
  }

  .status {
    margin-left: auto;
  }
}

.config-tabs {
  display: flex;
  gap: 0;
  padding: 0 18px;
  border-bottom: 1px solid @mp-border-subtle;

  button {
    height: 40px;
    padding: 0 16px;
    border: none;
    border-bottom: 2px solid transparent;
    border-radius: 0;
    color: @mp-text-dim;
    font-size: 13px;
    font-weight: 500;
    cursor: pointer;
    background: transparent;
    transition: color 0.15s ease, border-color 0.15s ease;

    &:hover {
      color: @mp-text-sub;
    }

    &.active {
      color: @mp-text;
      border-bottom-color: @mp-purple;
    }
  }
}

.tab-content {
  padding: 18px;
}

.form-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 14px;
}

.field {
  display: block;

  &.full {
    grid-column: 1 / -1;
  }

  span {
    display: block;
    margin-bottom: 6px;
    color: @mp-text-sub;
    font-size: 12px;
    font-weight: 500;
  }
}

.field-label {
  display: block;
  margin-bottom: 6px;
  color: @mp-text-sub;
  font-size: 12px;
  font-weight: 500;
}

.action-row {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
  margin-top: 16px;
  padding-top: 16px;
  border-top: 1px solid @mp-border-subtle;
}

.key-status-card,
.secure-note,
.console-box,
.test-current {
  border-radius: @mp-radius-sm;
  .mp-glow-frame-soft();
}

.key-status-card {
  padding: 14px 16px;
  margin-bottom: 16px;
  display: flex;
  align-items: center;
  justify-content: space-between;

  h3 {
    margin: 0;
    font-size: 15px;
    font-weight: 600;
  }

  p {
    margin: 6px 0 0;
    color: @mp-text-sub;
    font-size: 12px;
  }
}

.key-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  flex-shrink: 0;

  &.ok {
    background: @mp-purple;
  }

  &.bad {
    background: var(--dw-electric-purple);
    opacity: 0.5;
  }
}

.secure-note {
  margin-top: 12px;
  padding: 12px;
  color: @mp-text-dim;
  font-size: 12px;
  line-height: 1.6;
}

.model-chip-list {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 10px;
}

.model-chip-card {
  padding: 14px;
  border-radius: @mp-radius-sm;
  cursor: pointer;
  background: rgba(255, 255, 255, 0.02);
  border: 1px solid rgba(150, 110, 230, 0.22);
  box-shadow: inset 0 0 12px rgba(var(--dw-electric-purple-rgb), 0.05);
  transition: background 0.15s ease, border-color 0.15s ease, box-shadow 0.15s ease;

  &:hover {
    background: @mp-purple-soft;
    border-color: rgba(168, 120, 255, 0.38);
    box-shadow:
      0 0 10px rgba(var(--dw-electric-purple-rgb), 0.12),
      inset 0 0 14px rgba(var(--dw-electric-purple-rgb), 0.08);
  }

  &.selected {
    border-color: rgba(178, 130, 255, 0.55);
    background: @mp-purple-active;
    box-shadow:
      0 0 12px rgba(var(--dw-electric-purple-rgb), 0.16),
      inset 0 0 16px rgba(var(--dw-electric-purple-rgb), 0.1);
  }

  strong {
    font-size: 14px;
    font-weight: 600;
  }

  p {
    margin: 6px 0 10px;
    color: @mp-text-sub;
    font-size: 12px;
    line-height: 1.5;
  }
}

.tag-row {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;

  span {
    padding: 2px 8px;
    border-radius: @mp-radius-sm;
    color: @mp-text-dim;
    font-size: 11px;
    background: rgba(255, 255, 255, 0.04);
  }
}

.model-icon-form {
  margin-top: 16px;
  padding-top: 16px;
  border-top: 1px solid @mp-border-subtle;
}

.test-panel {
  padding-bottom: 16px;
}

.test-field,
.test-current,
.full-btn,
.console-box {
  margin: 12px 16px 0;
}

.test-current {
  padding: 12px;

  span {
    display: block;
    color: @mp-text-dim;
    font-size: 11px;
  }

  strong {
    display: block;
    margin-top: 4px;
    font-size: 14px;
    font-weight: 600;
  }
}

.full-btn {
  width: calc(100% - 32px);
}

.console-box {
  padding: 12px;
}

.console-line {
  display: flex;
  justify-content: space-between;
  margin-bottom: 8px;
  color: @mp-text-dim;
  font-size: 12px;

  strong {
    color: @mp-text;
    font-weight: 500;
  }
}

.endpoint-value {
  max-width: 58%;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: 11px;
}

.success-text {
  color: var(--dw-electric-purple) !important;
}

.warning-text {
  color: #c4a0ff !important;
}

.console-box pre {
  min-height: 100px;
  margin: 10px 0 0;
  padding: 10px;
  border-radius: @mp-radius-sm;
  overflow: auto;
  white-space: pre-wrap;
  color: @mp-text-sub;
  background: rgba(0, 0, 0, 0.2);
  border: none;
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  font-size: 12px;
  line-height: 1.55;
}

.matrix-panel {
  margin-top: 14px;
}

.matrix-table {
  padding: 0 16px 16px;
}

.matrix-row {
  display: grid;
  grid-template-columns: 1.3fr 0.9fr 0.7fr 0.7fr 0.5fr 0.6fr;
  gap: 10px;
  min-height: 42px;
  align-items: center;
  padding: 0 12px;
  margin-top: 6px;
  border-radius: @mp-radius-sm;
  color: @mp-text-sub;
  font-size: 13px;
  background: rgba(255, 255, 255, 0.02);
  border: 1px solid rgba(140, 100, 220, 0.16);
  cursor: pointer;
  transition: background 0.15s ease, border-color 0.15s ease, box-shadow 0.15s ease;

  &:not(.matrix-head):hover {
    background: @mp-purple-soft;
    border-color: rgba(168, 120, 255, 0.32);
    box-shadow: 0 0 8px rgba(var(--dw-electric-purple-rgb), 0.1);
  }

  &.selected {
    background: @mp-purple-active;
    border-color: rgba(178, 130, 255, 0.48);
    box-shadow:
      0 0 10px rgba(var(--dw-electric-purple-rgb), 0.14),
      inset 0 0 12px rgba(var(--dw-electric-purple-rgb), 0.08);
  }
}

.matrix-head {
  color: @mp-text-dim;
  font-size: 11px;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  cursor: default;
  margin-top: 0;
  padding-bottom: 4px;
  border-bottom: 1px solid @mp-border-subtle;
  border-radius: 0;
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

.provider-empty {
  margin: 4px 0 12px;
}

.model-form,
.field,
.test-field {
  :deep(.el-form-item__label) {
    color: @mp-text-sub;
    font-weight: 500;
    font-size: 12px;
  }

  :deep(.el-input__wrapper),
  :deep(.el-textarea__inner),
  :deep(.el-select__wrapper) {
    background: rgba(255, 255, 255, 0.04);
    border: 1px solid @mp-border-subtle;
    border-radius: @mp-radius-sm;
    box-shadow: none !important;
  }

  :deep(.el-input__wrapper.is-focus),
  :deep(.el-textarea__inner:focus),
  :deep(.el-select__wrapper.is-focused) {
    border-color: @mp-border;
  }

  :deep(.el-input__inner),
  :deep(.el-textarea__inner),
  :deep(.el-select__selected-item),
  :deep(.el-select__placeholder) {
    color: @mp-text;
  }
}

:deep(.el-button) {
  height: 36px;
  padding: 0 16px;
  border-radius: @mp-radius-sm;
  font-weight: 500;
  font-size: 13px;
}

:deep(.el-button--primary) {
  border: 1px solid rgba(var(--dw-electric-purple-rgb), 0.58) !important;
  color: #fff !important;
  background: var(--dw-gradient-brand) !important;
  box-shadow: var(--dw-glow-purple) !important;

  &:hover,
  &:focus {
    background: var(--dw-gradient-brand-hover) !important;
    border-color: rgba(var(--dw-laser-pink-rgb), 0.72) !important;
    box-shadow: var(--dw-glow-purple-strong) !important;
  }
}

:deep(.el-button--default) {
  color: @mp-text-sub !important;
  background: rgba(var(--dw-aurora-white-rgb), 0.055) !important;
  border: 1px solid @mp-border-subtle !important;
  box-shadow: inset 0 1px 0 rgba(var(--dw-aurora-white-rgb), 0.08) !important;

  &:hover,
  &:focus {
    color: @mp-text !important;
    background: @mp-purple-soft !important;
    border-color: @mp-border !important;
  }
}

:deep(.el-empty__image svg) {
  opacity: 0.3;
}

:deep(.el-empty__description p) {
  color: @mp-text-dim;
}

.provider-list::-webkit-scrollbar,
.console-box pre::-webkit-scrollbar {
  width: 6px;
}

.provider-list::-webkit-scrollbar-track,
.console-box pre::-webkit-scrollbar-track {
  background: transparent;
}

.provider-list::-webkit-scrollbar-thumb,
.console-box pre::-webkit-scrollbar-thumb {
  background: rgba(var(--dw-electric-purple-rgb), 0.35);
  border-radius: 3px;
}

@media (max-width: 1400px) {
  .workspace-grid {
    grid-template-columns: 280px 1fr;
  }

  .test-panel {
    grid-column: 1 / -1;
    min-height: auto;
  }

  .overview-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}

@media (max-width: 1000px) {
  .workspace-grid,
  .overview-grid,
  .form-grid,
  .model-chip-list {
    grid-template-columns: 1fr;
  }

  .page-hero {
    align-items: flex-start;
    flex-direction: column;
    gap: 14px;
  }

  .matrix-row {
    grid-template-columns: 1fr;
    gap: 4px;
    padding: 10px;
  }

  .icon-upload-row {
    grid-template-columns: 1fr;
  }
}
</style>

<style lang="less">
.model-provider-dialog.el-dialog {
  position: relative;
  overflow: hidden;
  background: var(--dw-card-bg) !important;
  border: 1px solid rgba(var(--dw-electric-purple-rgb), 0.45) !important;
  box-shadow:
    0 0 18px rgba(var(--dw-electric-purple-rgb), 0.22),
    0 12px 40px rgba(0, 0, 0, 0.35),
    inset 0 0 24px rgba(var(--dw-electric-purple-rgb), 0.08) !important;
  border-radius: 10px;

  &::before {
    content: '';
    position: absolute;
    top: 0;
    left: 12%;
    right: 12%;
    height: 1px;
    pointer-events: none;
    background: linear-gradient(
      90deg,
      transparent,
      rgba(200, 160, 255, 0.4) 50%,
      transparent
    );
  }

  .el-dialog__header {
    border-bottom: 1px solid rgba(190, 166, 230, 0.12);
    margin-right: 0;
    padding-bottom: 12px;
  }

  .el-dialog__title {
    color: #f0ecff;
    font-weight: 600;
    font-size: 15px;
  }

  .el-dialog__body {
    .el-form-item__label {
      color: #a8a0c8;
      font-size: 12px;
    }

    .el-input__wrapper,
    .el-textarea__inner,
    .el-select__wrapper {
      background: rgba(255, 255, 255, 0.04);
      border: 1px solid rgba(190, 166, 230, 0.12);
      box-shadow: none;
      border-radius: 6px;
    }

    .el-input__inner,
    .el-textarea__inner {
      color: #f0ecff;
    }
  }

  .el-dialog__footer {
    border-top: 1px solid rgba(190, 166, 230, 0.12);
  }
}
</style>
