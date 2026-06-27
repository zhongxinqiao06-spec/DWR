<script lang="tsx">
import { defineComponent, computed } from 'vue'
import { Collapse } from '@/components/Collapse'
import { SizeDropdown } from '@/components/SizeDropdown'
import { UserInfo } from '@/components/UserInfo'
import { Screenfull } from '@/components/Screenfull'
import { useAppStore } from '@/store/modules/app'
import { useDesign } from '@/hooks/web/useDesign'

const { getPrefixCls, variables } = useDesign()

const prefixCls = getPrefixCls('tool-header')

const appStore = useAppStore()

// 折叠图标
const hamburger = computed(() => appStore.getHamburger)

// 全屏图标
const screenfull = computed(() => appStore.getScreenfull)

// 尺寸图标
const size = computed(() => appStore.getSize)

// 布局
const layout = computed(() => appStore.getLayout)

export default defineComponent({
  name: 'ToolHeader',
  setup() {
    return () => (
      <div
        id={`${variables.namespace}-tool-header`}
        class={[
          prefixCls,
          'relative flex items-center justify-between h-full w-full'
        ]}
      >
        {layout.value !== 'top' ? (
          <div class="dw-header__left h-full flex items-center">
            {hamburger.value && layout.value !== 'cutMenu' ? (
              <Collapse
                class={['custom-hover', 'dw-header-action']}
                color="var(--dw-electric-purple)"
              ></Collapse>
            ) : undefined}
          </div>
        ) : undefined}
        <div class="dw-header__right h-full flex items-center ml-auto">
          {screenfull.value ? (
            <Screenfull
              class={['custom-hover', 'dw-header-action']}
              color="var(--dw-electric-purple)"
            ></Screenfull>
          ) : undefined}
          {size.value ? (
            <SizeDropdown
              class={['custom-hover', 'dw-header-action']}
              color="var(--dw-electric-purple)"
            ></SizeDropdown>
          ) : undefined}

          <UserInfo></UserInfo>
        </div>
      </div>
    )
  }
})
</script>

<style lang="less" scoped>
@prefix-cls: ~'@{namespace}-tool-header';

.@{prefix-cls} {
  transition: left var(--transition-time-02);
}
</style>
