<script setup lang="ts">
import { ElDialog, ElScrollbar } from 'element-plus'
import { propTypes } from '@/utils/propTypes'
import {
  computed,
  useAttrs,
  ref,
  unref,
  useSlots,
  watch,
  nextTick,
  onMounted,
  onBeforeUnmount
} from 'vue'
import { isNumber } from '@/utils/is'

const slots = useSlots()

const props = defineProps({
  modelValue: propTypes.bool.def(false),
  title: propTypes.string.def('Dialog'),
  fullscreen: propTypes.bool.def(true),
  top: propTypes.string.def('8vh'),
  height: propTypes.oneOfType([String, Number]).def('500px'),
  width: propTypes.oneOfType([String, Number]).def('900px')
})

const getBindValue = computed(() => {
  const delArr: string[] = ['fullscreen', 'title', 'height', 'top', 'width']
  const attrs = useAttrs()
  const obj = { ...attrs, ...props }
  for (const key in obj) {
    if (delArr.indexOf(key) !== -1) {
      delete obj[key]
    }
  }
  return obj
})

const isFullscreen = ref(false)

const toggleFull = () => {
  isFullscreen.value = !unref(isFullscreen)
}

const normalizeHeight = (height: string | number) => (isNumber(height) ? `${height}px` : height)

const getViewportContentHeight = () => {
  if (typeof window === 'undefined') return normalizeHeight(props.height)
  const windowHeight = document.documentElement.offsetHeight || window.innerHeight
  const headerHeight = 54
  const bodyPadding = 30
  const footerHeight = slots.footer ? 63 : 0
  return `${Math.max(160, windowHeight - 32 - headerHeight - bodyPadding - footerHeight)}px`
}

const dialogMaxHeight = ref(normalizeHeight(props.height))

const refreshDialogMaxHeight = () => {
  if (typeof window === 'undefined') {
    dialogMaxHeight.value = normalizeHeight(props.height)
    return
  }
  if (isFullscreen.value) {
    const windowHeight = document.documentElement.offsetHeight || window.innerHeight
    dialogMaxHeight.value = `${windowHeight - 55 - 60 - (slots.footer ? 63 : 0)}px`
    return
  }
  dialogMaxHeight.value = `min(${normalizeHeight(props.height)}, ${getViewportContentHeight()})`
}

watch(
  () => [isFullscreen.value, props.height],
  async () => {
    await nextTick()
    refreshDialogMaxHeight()
  },
  {
    immediate: true
  }
)

onMounted(() => {
  refreshDialogMaxHeight()
  window.addEventListener('resize', refreshDialogMaxHeight)
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', refreshDialogMaxHeight)
})

const dialogStyle = computed(() => {
  return isFullscreen.value
    ? {
        height: unref(dialogMaxHeight)
      }
    : {
        maxHeight: unref(dialogMaxHeight)
      }
})
</script>

<template>
  <ElDialog
    v-bind="getBindValue"
    :fullscreen="isFullscreen"
    destroy-on-close
    lock-scroll
    draggable
    :top="top"
    :width="width"
    :close-on-click-modal="false"
    :show-close="false"
  >
    <template #header="{ close }">
      <div class="flex justify-between items-center h-54px pl-15px pr-15px relative">
        <slot name="title">
          {{ title }}
        </slot>
        <div
          class="h-54px flex justify-between items-center absolute top-[50%] right-15px translate-y-[-50%]"
        >
          <Icon
            v-if="fullscreen"
            class="cursor-pointer is-hover !h-54px mr-10px"
            :icon="isFullscreen ? 'radix-icons:exit-full-screen' : 'radix-icons:enter-full-screen'"
            color="var(--el-color-info)"
            hover-color="var(--el-color-primary)"
            @click="toggleFull"
          />
          <Icon
            class="cursor-pointer is-hover !h-54px"
            icon="ep:close"
            hover-color="var(--el-color-primary)"
            color="var(--el-color-info)"
            @click="close"
          />
        </div>
      </div>
    </template>

    <ElScrollbar :style="dialogStyle">
      <slot></slot>
    </ElScrollbar>

    <template v-if="slots.footer" #footer>
      <slot name="footer"></slot>
    </template>
  </ElDialog>
</template>

<style lang="less">
.@{elNamespace}-overlay-dialog {
  display: flex;
  justify-content: center;
  align-items: center;
}

.@{elNamespace}-dialog {
  margin: 0 !important;
  max-width: calc(100vw - 32px);

  &__header {
    height: 54px;
    padding: 0;
    margin-right: 0 !important;
    border-bottom: 1px solid var(--el-border-color);
  }

  &__body {
    padding: 15px !important;
  }

  &__footer {
    border-top: 1px solid var(--el-border-color);
  }

  &__headerbtn {
    top: 0;
  }
}
</style>
