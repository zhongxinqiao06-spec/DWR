<script setup lang="ts">
import { computed, ref } from 'vue'
import { ElInput, ElMessage, ElUpload } from 'element-plus'
import type { UploadRequestOptions } from 'element-plus'
import { BaseButton } from '@/components/Button'
import { uploadFileToOSSApi } from '@/api/vadmin/system/files'

defineOptions({ name: 'DealFileUploadField' })

const props = withDefaults(
  defineProps<{
    modelValue?: string
    path?: string
    disabled?: boolean
  }>(),
  {
    modelValue: '',
    path: 'deal/materials',
    disabled: false
  }
)

const emit = defineEmits<{
  (event: 'update:modelValue', value: string): void
  (
    event: 'uploaded',
    value: {
      url: string
      file: File
      file_size: number
      content_type: string
    }
  ): void
}>()

const uploadLoading = ref(false)
const fileUrl = computed({
  get: () => props.modelValue || '',
  set: (value: string) => emit('update:modelValue', value)
})

const uploadFile = async (options: UploadRequestOptions) => {
  uploadLoading.value = true
  try {
    const data = new FormData()
    data.append('file', options.file)
    data.append('path', props.path)
    const res = await uploadFileToOSSApi(data)
    const url = String(res.data || '')
    fileUrl.value = url
    emit('uploaded', {
      url,
      file: options.file,
      file_size: options.file.size,
      content_type: options.file.type || 'application/octet-stream'
    })
    options.onSuccess?.(res)
    ElMessage.success('文件已上传')
  } catch (error) {
    options.onError?.(error as any)
    throw error
  } finally {
    uploadLoading.value = false
  }
}

const clearFile = () => {
  fileUrl.value = ''
}
</script>

<template>
  <div class="deal-file-upload-field">
    <ElInput v-model="fileUrl" clearable placeholder="上传后自动回填 MinIO URL" />
    <ElUpload
      :show-file-list="false"
      :http-request="uploadFile"
      :disabled="disabled || uploadLoading"
    >
      <BaseButton :loading="uploadLoading" :disabled="disabled">上传</BaseButton>
    </ElUpload>
    <BaseButton v-if="fileUrl" link @click="clearFile">清空</BaseButton>
    <a v-if="fileUrl" :href="fileUrl" target="_blank" rel="noreferrer">打开</a>
  </div>
</template>

<style scoped lang="less">
.deal-file-upload-field {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto auto auto;
  gap: 8px;
  align-items: center;
  width: 100%;
}

a {
  color: var(--el-color-primary);
  white-space: nowrap;
}

@media (max-width: 640px) {
  .deal-file-upload-field {
    grid-template-columns: minmax(0, 1fr) auto;
  }
}
</style>
