<script lang="tsx">
import { computed, defineComponent, unref, PropType } from 'vue'
import { ElMenu, ElScrollbar } from 'element-plus'
import { useAppStore } from '@/store/modules/app'
import { usePermissionStore } from '@/store/modules/permission'
import { useRenderMenuItem } from './components/useRenderMenuItem'
import { useRouter } from 'vue-router'
import { isUrl } from '@/utils/is'
import { useDesign } from '@/hooks/web/useDesign'

const { getPrefixCls } = useDesign()

const prefixCls = getPrefixCls('menu')

export default defineComponent({
  name: 'Menu',
  props: {
    menuSelect: {
      type: Function as PropType<(index: string) => void>,
      default: undefined
    }
  },
  setup(props) {
    const appStore = useAppStore()

    const layout = computed(() => appStore.getLayout)

    const { push, currentRoute } = useRouter()

    const permissionStore = usePermissionStore()

    const menuMode = computed((): 'vertical' | 'horizontal' => {
      // 竖
      const vertical: LayoutType[] = ['classic', 'topLeft', 'cutMenu']

      if (vertical.includes(unref(layout))) {
        return 'vertical'
      } else {
        return 'horizontal'
      }
    })

    const routers = computed(() =>
      unref(layout) === 'cutMenu' ? permissionStore.getMenuTabRouters : permissionStore.getRouters
    )

    const collapse = computed(() => appStore.getCollapse)

    const uniqueOpened = computed(() => appStore.getUniqueOpened)

    const activeMenu = computed(() => {
      const { meta, path } = unref(currentRoute)
      // if set path, the sidebar will highlight the path you set
      if (meta.activeMenu) {
        return meta.activeMenu as string
      }
      return path
    })

    const menuSelect = (index: string) => {
      if (props.menuSelect) {
        props.menuSelect(index)
      }
      // 自定义事件
      if (isUrl(index)) {
        window.open(index)
      } else {
        push(index)
      }
    }

    const renderMenuWrap = () => {
      if (unref(layout) === 'top') {
        return renderMenu()
      } else {
        return <ElScrollbar>{renderMenu()}</ElScrollbar>
      }
    }

    const renderMenu = () => {
      return (
        <ElMenu
          defaultActive={unref(activeMenu)}
          mode={unref(menuMode)}
          collapse={
            unref(layout) === 'top' || unref(layout) === 'cutMenu' ? false : unref(collapse)
          }
          uniqueOpened={unref(layout) === 'top' ? false : unref(uniqueOpened)}
          backgroundColor="var(--left-menu-bg-color)"
          textColor="var(--left-menu-text-color)"
          activeTextColor="var(--left-menu-text-active-color)"
          onSelect={menuSelect}
        >
          {{
            default: () => {
              const { renderMenuItem } = useRenderMenuItem()
              return renderMenuItem(unref(routers))
            }
          }}
        </ElMenu>
      )
    }

    return () => (
      <div
        id={prefixCls}
        class={[
          `${prefixCls} ${prefixCls}__${unref(menuMode)}`,
          'h-[100%] overflow-hidden flex-col bg-[var(--left-menu-bg-color)]',
          {
            'w-[var(--left-menu-min-width)]': unref(collapse) && unref(layout) !== 'cutMenu',
            'w-[var(--left-menu-max-width)]': !unref(collapse) && unref(layout) !== 'cutMenu'
          }
        ]}
      >
        {renderMenuWrap()}
      </div>
    )
  }
})
</script>

<style lang="less" scoped>
@prefix-cls: ~'@{namespace}-menu';

.menu-active-vertex(@radius: var(--dw-radius-md)) {
  position: relative;
  overflow: hidden;
  color: #fff !important;
  background: linear-gradient(
    105deg,
    rgba(var(--dw-electric-purple-rgb), 0.4) 0%,
    rgba(var(--dw-neon-purple-rgb), 0.34) 35%,
    rgba(18, 10, 52, 0.9) 100%
  ) !important;
  border: 1px solid rgba(var(--dw-electric-purple-rgb), 0.45) !important;
  border-radius: @radius !important;
  box-shadow:
    0 6px 18px rgba(12, 6, 32, 0.32),
    inset 0 1px 0 rgba(255, 255, 255, 0.18),
    inset 0 0 12px rgba(var(--dw-electric-purple-rgb), 0.14);
  backdrop-filter: blur(8px) saturate(1.1);

  .@{elNamespace}-icon:not(.@{elNamespace}-sub-menu__icon-arrow),
  .@{namespace}-icon,
  .dw-menu-icon {
    position: relative;
    z-index: 1;
  }

  .@{elNamespace}-sub-menu__icon-arrow {
    z-index: 1;
  }

  .@{prefix-cls}__title {
    position: relative;
    z-index: 1;
  }
}

.@{prefix-cls} {
  position: relative;
  transition: width var(--transition-time-02);

  :deep(.@{elNamespace}-menu) {
    width: 100% !important;
    border-right: none;
    padding: 4px 0;

    .@{elNamespace}-sub-menu__title,
    .@{elNamespace}-menu-item {
      height: 44px;
      line-height: 44px;
      margin: 2px 10px;
      border-radius: var(--dw-radius-sm);
      color: var(--left-menu-text-color) !important;
      display: flex;
      align-items: center;
      transition:
        color 0.2s ease,
        background 0.2s ease,
        box-shadow 0.2s ease;

      .dw-menu-icon {
        flex-shrink: 0;

        .@{elNamespace}-icon,
        .@{namespace}-icon {
          margin: 0 !important;
          width: 18px !important;
          height: 18px !important;
        }
      }

      .@{elNamespace}-icon,
      .@{namespace}-icon,
      .dw-menu-icon .@{elNamespace}-icon,
      .dw-menu-icon .@{namespace}-icon {
        transition: color 0.2s ease;
      }

      &:hover {
        color: var(--left-menu-text-active-color) !important;
        background: rgba(var(--dw-electric-purple-rgb), 0.16) !important;
      }
    }

    .is-active {
      & > .@{elNamespace}-sub-menu__title {
        .menu-active-vertex();
      }
    }

    .@{elNamespace}-menu-item.is-active {
      .menu-active-vertex();

      &:hover {
        background: linear-gradient(
          105deg,
          rgba(var(--dw-electric-purple-rgb), 0.48) 0%,
          rgba(var(--dw-neon-purple-rgb), 0.4) 35%,
          rgba(18, 10, 52, 0.94) 100%
        ) !important;
        box-shadow:
          0 8px 20px rgba(12, 6, 32, 0.28),
          inset 0 1px 0 rgba(255, 255, 255, 0.2);
      }
    }

    .@{elNamespace}-menu {
      background: rgba(52, 42, 100, 0.42) !important;

      .@{elNamespace}-sub-menu__title,
      .@{elNamespace}-menu-item:not(.is-active) {
        background-color: transparent !important;
      }
    }
  }

  :deep(.@{elNamespace}-menu--collapse) {
    width: var(--left-menu-min-width);

    .@{elNamespace}-menu-item,
    .@{elNamespace}-sub-menu__title {
      margin: 2px 6px;
      justify-content: center;
      padding-left: 0 !important;
      padding-right: 0 !important;
    }

    .dw-menu-icon {
      margin-right: 0 !important;
    }

    & > .is-active,
    & > .is-active > .@{elNamespace}-sub-menu__title {
      .menu-active-vertex();
    }
  }

  :deep(.horizontal-collapse-transition) {
    .@{prefix-cls}__title {
      display: none;
    }
  }

  &__horizontal {
    height: var(--dw-header-height) !important;

    :deep(.@{elNamespace}-menu--horizontal) {
      height: var(--dw-header-height);
      border-bottom: none;
      background: transparent !important;

      .@{elNamespace}-menu-item,
      .@{elNamespace}-sub-menu__title {
        height: 36px !important;
        line-height: 36px !important;
        margin: 0 4px;
        padding: 0 16px !important;
        border-radius: var(--dw-radius-md) !important;
        border-bottom: none !important;
        color: var(--dw-text-sub) !important;

        &:hover {
          color: var(--dw-text-main) !important;
          background: rgba(var(--dw-electric-purple-rgb), 0.16) !important;
        }
      }

      & > .@{elNamespace}-sub-menu.is-active,
      & > .@{elNamespace}-menu-item.is-active {
        .@{elNamespace}-sub-menu__title,
        &.@{elNamespace}-menu-item {
          .menu-active-vertex(var(--dw-radius-md));
        }
      }

      & > .@{elNamespace}-sub-menu.is-active {
        .@{elNamespace}-sub-menu__title {
          border-bottom: none !important;
        }
      }

      .@{elNamespace}-menu-item.is-active {
        &::after {
          display: none !important;
        }
      }

      .@{prefix-cls}__title {
        max-height: calc(var(--dw-header-height) - 2px) !important;
        line-height: calc(var(--dw-header-height) - 2px);
      }
    }
  }
}
</style>

<style lang="less">
@prefix-cls: ~'@{namespace}-menu-popper';

.menu-popper-active-vertex() {
  position: relative;
  overflow: hidden;
  color: #fff !important;
  background: linear-gradient(
    105deg,
    rgba(var(--dw-electric-purple-rgb), 0.4) 0%,
    rgba(var(--dw-neon-purple-rgb), 0.34) 35%,
    rgba(18, 10, 52, 0.9) 100%
  ) !important;
  border: 1px solid rgba(var(--dw-electric-purple-rgb), 0.45) !important;
  box-shadow:
    0 6px 18px rgba(12, 6, 32, 0.32),
    inset 0 1px 0 rgba(255, 255, 255, 0.18);
  backdrop-filter: blur(8px) saturate(1.1);
}

.@{prefix-cls}--vertical,
.@{prefix-cls}--horizontal {
  background: rgba(18, 10, 52, 0.94) !important;
  border: 1px solid rgba(var(--dw-electric-purple-rgb), 0.26) !important;
  box-shadow: var(--dw-shadow-deep);
  backdrop-filter: blur(18px) saturate(1.15);

  .el-sub-menu__title,
  .el-menu-item {
    color: var(--left-menu-text-color) !important;
    border-radius: var(--dw-radius-sm);
    margin: 2px 6px;

    &:hover {
      color: var(--left-menu-text-active-color) !important;
      background: rgba(var(--dw-electric-purple-rgb), 0.16) !important;
    }
  }

  .is-active > .el-sub-menu__title {
    .menu-popper-active-vertex();
  }

  .el-menu-item.is-active {
    .menu-popper-active-vertex();

    &:hover {
      background: linear-gradient(
        105deg,
        rgba(var(--dw-electric-purple-rgb), 0.48) 0%,
        rgba(var(--dw-neon-purple-rgb), 0.4) 35%,
        rgba(18, 10, 52, 0.94) 100%
      ) !important;
    }
  }
}
</style>
