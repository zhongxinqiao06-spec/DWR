<script setup lang="ts">
import { computed, ref } from 'vue'
import { LoginForm, TelephoneCodeForm } from './components'
import { useI18n } from '@/hooks/web/useI18n'
import { underlineToHump } from '@/utils'
import { useAppStore } from '@/store/modules/app'
import { useDesign } from '@/hooks/web/useDesign'
import { ElButton } from 'element-plus'
import loginGlassBg from '@/assets/images/loogin-glass-bg.jpg'

const { getPrefixCls } = useDesign()
const prefixCls = getPrefixCls('login')
const appStore = useAppStore()
const { t } = useI18n()

const activeTab = ref<'password' | 'sms'>('password')
const logo = computed(() => appStore.getLogoImage)
const icpNumber = computed(() => appStore.getIcpNumber)

const backgroundStyle = computed(() => ({
  backgroundImage: `
    linear-gradient(
      90deg,
      rgba(3, 5, 12, 0.42) 0%,
      rgba(3, 5, 12, 0.16) 22%,
      rgba(3, 5, 12, 0.04) 42%,
      rgba(3, 5, 12, 0.10) 68%,
      rgba(3, 5, 12, 0.24) 100%
    ),
    url(${loginGlassBg})
  `
}))

const toICO = () => {
  window.open('https://beian.miit.gov.cn/#/Integrated/index')
}
</script>

<template>
  <div :class="prefixCls" class="login-page">
    <div class="bg" :style="backgroundStyle"></div>
    <div class="bg-mask"></div>

    <header class="topbar">
      <div class="brand">
        <div class="logo">
          <img v-if="logo" :src="logo" alt="" class="logo__img" />
          <span v-else>DW</span>
        </div>
        <div>
          <h1>{{ underlineToHump(appStore.getTitle) }}</h1>
          <p>乙方项目接单与谈判预演系统</p>
        </div>
      </div>
    </header>

    <section class="left-panel">
      <div class="left-panel__content">
        <div class="kicker">Deal War Room · 谈判预演</div>

        <h2>
          <span class="white">在正式谈判前，</span>
          <br />
          <span class="grad">先赢下一局。</span>
        </h2>

        <p>
          模拟甲方多维度施压，生成候选话术策略，帮助乙方团队在接单、报价与条款博弈中提前演练、快速决策。
        </p>

        <div class="metrics">
          <div class="metric">
            <strong>5+</strong>
            <span>甲方施压维度</span>
          </div>
          <div class="metric">
            <strong>3</strong>
            <span>候选话术策略</span>
          </div>
          <div class="metric">
            <strong>1</strong>
            <span>用户最终拍板</span>
          </div>
        </div>
      </div>
    </section>

    <section class="login-card">
      <div class="login-card__edge" aria-hidden="true"></div>
      <div class="login-card__shine" aria-hidden="true"></div>

      <div class="login-card__header">
        <div class="login-card__logo">
          <img v-if="logo" :src="logo" alt="" class="login-card__logo-img" />
          <span v-else>DW</span>
        </div>
        <div class="login-card__intro">
          <h3>{{ underlineToHump(appStore.getTitle) }}</h3>
          <p>{{ t('login.message') }}</p>
        </div>
      </div>

      <div class="tabs">
        <button
          type="button"
          class="tab"
          :class="{ active: activeTab === 'password' }"
          @click="activeTab = 'password'"
        >
          {{ t('login.passwordLogin') }}
        </button>
        <button
          type="button"
          class="tab"
          :class="{ active: activeTab === 'sms' }"
          @click="activeTab = 'sms'"
        >
          {{ t('login.smsLogin') }}
        </button>
      </div>

      <Transition name="login-form-switch" mode="out-in">
        <LoginForm v-if="activeTab === 'password'" key="password" class="login-form-wrap" />
        <TelephoneCodeForm v-else key="sms" class="login-form-wrap" />
      </Transition>
    </section>

    <footer class="icp">
      <ElButton type="info" link @click="toICO">{{ icpNumber }}</ElButton>
    </footer>
  </div>
</template>

<style lang="less" scoped>
@prefix-cls: ~'@{namespace}-login';

.login-form-switch-enter-active,
.login-form-switch-leave-active {
  transition: opacity 0.22s ease, transform 0.22s ease;
}

.login-form-switch-enter-from {
  opacity: 0;
  transform: translateY(6px);
}

.login-form-switch-leave-to {
  opacity: 0;
  transform: translateY(-4px);
}

@keyframes login-fade-up {
  from {
    opacity: 0;
    transform: translateY(18px);
  }

  to {
    opacity: 1;
    transform: translateY(0);
  }
}

@keyframes login-grad-flow {
  0%,
  100% {
    background-position: 0% 50%;
  }

  50% {
    background-position: 100% 50%;
  }
}

@keyframes login-dot-pulse {
  0%,
  100% {
    opacity: 0.55;
    transform: scale(1);
  }

  50% {
    opacity: 1;
    transform: scale(1.2);
  }
}

@keyframes login-card-fade {
  from {
    opacity: 0;
  }

  to {
    opacity: 1;
  }
}

@keyframes login-card-glow {
  0%,
  100% {
    box-shadow:
      0 24px 64px rgba(0, 0, 0, 0.4),
      0 0 0 1px rgba(255, 255, 255, 0.06),
      inset 0 1px 0 rgba(255, 255, 255, 0.14),
      0 0 32px rgba(160, 59, 255, 0.12),
      0 0 64px rgba(255, 255, 255, 0.04);
  }

  50% {
    box-shadow:
      0 28px 72px rgba(0, 0, 0, 0.44),
      0 0 0 1px rgba(255, 255, 255, 0.1),
      inset 0 1px 0 rgba(255, 255, 255, 0.18),
      0 0 48px rgba(160, 59, 255, 0.28),
      0 0 88px rgba(255, 255, 255, 0.08);
  }
}

@keyframes login-border-flow {
  0% {
    background-position: 0% 50%;
  }

  50% {
    background-position: 100% 50%;
  }

  100% {
    background-position: 0% 50%;
  }
}

@keyframes login-shine-sweep {
  0%,
  100% {
    opacity: 0.35;
    transform: translateX(-120%);
  }

  45%,
  55% {
    opacity: 0.75;
  }

  50% {
    transform: translateX(120%);
  }
}

@keyframes login-btn-glow {
  0%,
  100% {
    box-shadow:
      0 12px 28px rgba(145, 50, 255, 0.24),
      0 0 0 1px rgba(255, 255, 255, 0.1),
      inset 0 1px 0 rgba(255, 255, 255, 0.18),
      0 0 20px rgba(255, 255, 255, 0.06);
  }

  50% {
    box-shadow:
      0 16px 36px rgba(145, 50, 255, 0.38),
      0 0 0 1px rgba(255, 255, 255, 0.16),
      inset 0 1px 0 rgba(255, 255, 255, 0.24),
      0 0 32px rgba(255, 255, 255, 0.12),
      0 0 40px rgba(160, 59, 255, 0.22);
  }
}

@keyframes login-logo-shine {
  0%,
  100% {
    filter: brightness(1);
  }

  50% {
    filter: brightness(1.12);
  }
}

.@{prefix-cls} {
  &.login-page {
    position: relative;
    width: 100vw;
    height: 100vh;
    height: 100dvh;
    min-width: 1366px;
    min-height: 768px;
    overflow: hidden;
    color: #f6f2ff;
    background: #04060d;
    font-family:
      -apple-system,
      BlinkMacSystemFont,
      'Segoe UI',
      'PingFang SC',
      'Microsoft YaHei',
      Arial,
      sans-serif;
  }

  .bg {
    position: absolute;
    inset: 0;
    background-repeat: no-repeat;
    background-size: cover;
    background-position: 38% center;
    filter: saturate(0.99) contrast(1.01) brightness(0.94);

    &::after {
      position: absolute;
      inset: 0;
      z-index: 1;
      pointer-events: none;
      background:
        linear-gradient(rgba(255, 255, 255, 0.012) 1px, transparent 1px),
        linear-gradient(90deg, rgba(255, 255, 255, 0.012) 1px, transparent 1px);
      background-size: 38px 38px;
      opacity: 0.28;
      content: '';
    }
  }

  .bg-mask {
    position: absolute;
    inset: 0;
    z-index: 1;
    pointer-events: none;
    background: rgba(4, 6, 14, 0.24);
  }

  .topbar {
    position: absolute;
    top: 22px;
    left: 120px;
    right: 56px;
    z-index: 5;
    display: flex;
    align-items: center;
    justify-content: space-between;
  }

  .brand {
    display: flex;
    align-items: center;
    gap: 14px;
    padding: 16px 18px;
    border-radius: 22px;
    background: rgba(9, 8, 22, 0.42);
    border: 1px solid rgba(255, 255, 255, 0.08);
    backdrop-filter: blur(14px);
    box-shadow: 0 10px 30px rgba(0, 0, 0, 0.18);
    animation: login-fade-up 0.55s ease both;
  }

  .logo {
    display: flex;
    align-items: center;
    justify-content: center;
    width: 48px;
    height: 48px;
    border-radius: 16px;
    color: #fff;
    font-size: 22px;
    font-weight: 900;
    background: linear-gradient(135deg, #a03bff, #7068ff);
    box-shadow:
      0 0 18px rgba(160, 59, 255, 0.42),
      0 0 42px rgba(160, 59, 255, 0.16);
    overflow: hidden;
    animation: login-logo-shine 3.5s ease-in-out infinite;
  }

  .logo__img {
    width: 100%;
    height: 100%;
    object-fit: cover;
  }

  .brand h1 {
    margin: 0;
    font-size: 20px;
    font-weight: 900;
    letter-spacing: -0.2px;
  }

  .brand p {
    margin: 4px 0 0;
    font-size: 12px;
    color: #b8b0cd;
  }

  .left-panel {
    position: absolute;
    top: 0;
    bottom: 0;
    left: 120px;
    z-index: 4;
    display: flex;
    align-items: center;
    width: min(680px, calc(100vw - 620px));
    padding: 96px 0 72px;
    pointer-events: none;
  }

  .left-panel__content {
    width: 100%;
    pointer-events: auto;
  }

  .kicker {
    display: inline-flex;
    align-items: center;
    gap: 10px;
    padding: 10px 16px;
    border-radius: 999px;
    background: rgba(140, 54, 255, 0.18);
    border: 1px solid rgba(194, 113, 255, 0.22);
    box-shadow: 0 0 18px rgba(156, 55, 255, 0.2);
    color: #f2ebff;
    font-size: 12px;
    font-weight: 900;
    letter-spacing: 0.4px;
    backdrop-filter: blur(8px);
    animation: login-fade-up 0.6s ease both;

    &::before {
      width: 10px;
      height: 10px;
      border-radius: 50%;
      background: #b44eff;
      box-shadow: 0 0 14px rgba(180, 78, 255, 0.9);
      animation: login-dot-pulse 2.5s ease-in-out infinite;
      content: '';
    }
  }

  .left-panel h2 {
    margin: 28px 0 0;
    font-size: 72px;
    font-weight: 1000;
    line-height: 1.02;
    letter-spacing: -2.5px;
    text-shadow: 0 0 20px rgba(139, 54, 255, 0.1);
    animation: login-fade-up 0.65s ease 0.1s both;
  }

  .left-panel .white {
    color: #fbf9ff;
  }

  .left-panel .grad {
    background: linear-gradient(90deg, #ffffff 0%, #efddff 32%, #d484ff 72%, #b25cff 100%);
    background-size: 200% auto;
    -webkit-background-clip: text;
    background-clip: text;
    color: transparent;
    animation: login-grad-flow 7s ease-in-out infinite;
  }

  .left-panel p {
    max-width: 560px;
    margin: 24px 0 0;
    font-size: 16px;
    line-height: 1.85;
    color: #c9c0dc;
    animation: login-fade-up 0.65s ease 0.2s both;
  }

  .metrics {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 14px;
    margin-top: 36px;
  }

  .metric {
    position: relative;
    width: auto;
    min-height: 104px;
    padding: 18px 20px;
    border-radius: 22px;
    background:
      linear-gradient(160deg, rgba(255, 255, 255, 0.08) 0%, transparent 42%),
      rgba(10, 10, 24, 0.46);
    border: 1px solid rgba(255, 255, 255, 0.1);
    backdrop-filter: blur(14px);
    box-shadow:
      0 12px 30px rgba(0, 0, 0, 0.18),
      inset 0 1px 0 rgba(255, 255, 255, 0.08);
    transition:
      transform 0.22s ease,
      border-color 0.22s ease,
      box-shadow 0.22s ease;
    animation: login-fade-up 0.6s ease both;

    &:nth-child(1) {
      animation-delay: 0.28s;
    }

    &:nth-child(2) {
      animation-delay: 0.38s;
    }

    &:nth-child(3) {
      animation-delay: 0.48s;
    }

    &:hover {
      transform: translateY(-4px);
      border-color: rgba(196, 123, 255, 0.32);
      box-shadow:
        0 16px 36px rgba(0, 0, 0, 0.24),
        0 0 24px rgba(160, 59, 255, 0.18),
        0 0 48px rgba(255, 255, 255, 0.06);
    }

    strong {
      display: block;
      font-size: 28px;
      font-weight: 950;
      line-height: 1;
      color: #fff;
    }

    span {
      display: block;
      margin-top: 12px;
      font-size: 13px;
      color: #b8afcf;
    }
  }

  .login-card {
    position: absolute;
    top: 50%;
    right: 72px;
    z-index: 4;
    width: 420px;
    max-height: calc(100dvh - 80px);
    padding: 24px 26px 22px;
    border-radius: 24px;
    overflow: hidden;
    transform: translateY(-50%);
    background:
      linear-gradient(165deg, rgba(255, 255, 255, 0.1) 0%, rgba(255, 255, 255, 0.02) 28%, transparent 55%),
      linear-gradient(180deg, rgba(22, 12, 48, 0.72) 0%, rgba(10, 8, 26, 0.58) 100%);
    border: 1px solid rgba(255, 255, 255, 0.12);
    backdrop-filter: blur(22px) saturate(1.2);
    animation:
      login-card-fade 0.6s ease both,
      login-card-glow 4.5s ease-in-out 0.6s infinite;
  }

  .login-card__edge {
    position: absolute;
    inset: 0;
    border-radius: 24px;
    padding: 1px;
    pointer-events: none;
    background: linear-gradient(
      135deg,
      rgba(255, 255, 255, 0.55) 0%,
      rgba(196, 123, 255, 0.65) 28%,
      rgba(160, 59, 255, 0.35) 52%,
      rgba(255, 255, 255, 0.42) 78%,
      rgba(180, 78, 255, 0.55) 100%
    );
    background-size: 220% 220%;
    mask:
      linear-gradient(#fff 0 0) content-box,
      linear-gradient(#fff 0 0);
    mask-composite: exclude;
    animation: login-border-flow 6s ease-in-out infinite;
  }

  .login-card__shine {
    position: absolute;
    top: 0;
    left: 0;
    z-index: 0;
    width: 42%;
    height: 100%;
    pointer-events: none;
    background: linear-gradient(
      105deg,
      transparent 0%,
      rgba(255, 255, 255, 0.06) 42%,
      rgba(255, 255, 255, 0.18) 50%,
      rgba(255, 255, 255, 0.06) 58%,
      transparent 100%
    );
    animation: login-shine-sweep 7s ease-in-out infinite;
  }

  .login-card > :not(.login-card__edge):not(.login-card__shine) {
    position: relative;
    z-index: 1;
  }

  .login-card__header {
    display: flex;
    align-items: center;
    gap: 14px;
    padding-bottom: 20px;
    border-bottom: 1px solid rgba(255, 255, 255, 0.08);
  }

  .login-card__logo {
    display: flex;
    flex-shrink: 0;
    align-items: center;
    justify-content: center;
    width: 48px;
    height: 48px;
    border-radius: 14px;
    color: #fff;
    font-size: 18px;
    font-weight: 900;
    background: linear-gradient(135deg, #a03bff, #7068ff);
    border: 1px solid rgba(255, 255, 255, 0.12);
    overflow: hidden;
  }

  .login-card__logo-img {
    width: 100%;
    height: 100%;
    object-fit: cover;
  }

  .login-card__intro {
    min-width: 0;

    h3 {
      margin: 0;
      font-size: 20px;
      font-weight: 800;
      letter-spacing: -0.2px;
      color: #faf7ff;
    }

    p {
      margin: 4px 0 0;
      font-size: 13px;
      line-height: 1.5;
      color: #b8afc8;
    }
  }

  .tabs {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 8px;
    margin-top: 20px;
    padding: 5px;
    border-radius: 16px;
    background: rgba(255, 255, 255, 0.04);
    border: 1px solid rgba(255, 255, 255, 0.06);
  }

  .tab {
    height: 44px;
    border: none;
    border-radius: 12px;
    background: transparent;
    color: #b8afc8;
    font-size: 14px;
    font-weight: 700;
    cursor: pointer;
    transition:
      color 0.22s ease,
      background 0.22s ease,
      border-color 0.22s ease,
      transform 0.22s ease;

    &:hover:not(.active) {
      color: #ddd4ef;
    }

    &.active {
      color: #fff;
      background: rgba(160, 59, 255, 0.28);
      border: 1px solid rgba(196, 123, 255, 0.35);
      transform: scale(1.02);
    }
  }

  .login-form-wrap {
    :deep(.el-form-item) {
      margin-top: 16px;
      margin-bottom: 0;
    }

    :deep(.el-form-item__label) {
      margin-bottom: 8px;
      font-size: 13px;
      font-weight: 700;
      color: #ebe6f5;
      line-height: 1.2;
    }

    :deep(.el-input__wrapper) {
      height: 48px;
      padding: 0 16px;
      border-radius: 14px;
      background: rgba(255, 255, 255, 0.05);
      border: 1px solid rgba(255, 255, 255, 0.1);
      box-shadow: none !important;
      transition:
        border-color 0.22s ease,
        box-shadow 0.22s ease,
        background 0.22s ease;
    }

    :deep(.el-input__wrapper:hover) {
      border-color: rgba(196, 123, 255, 0.22);
    }

    :deep(.el-input__inner) {
      color: #fff;
      font-size: 15px;
    }

    :deep(.el-input__inner::placeholder) {
      color: #b6accf;
    }

    :deep(.el-input__wrapper.is-focus) {
      border-color: rgba(156, 55, 255, 0.34);
      box-shadow:
        0 0 0 4px rgba(156, 55, 255, 0.1),
        0 0 16px rgba(156, 55, 255, 0.12) !important;
    }

    :deep(.el-checkbox__label) {
      color: #d1c7e8;
      font-size: 14px;
    }

    :deep(.el-link) {
      color: #c987ff;
      font-size: 14px;
      font-weight: 900;
      text-decoration: none;
    }

    :deep(.el-input:has(.login-sms-btn) .el-input__wrapper) {
      padding-right: 8px;
    }

    :deep(.el-input__suffix-inner) {
      display: flex;
      align-items: center;
      gap: 8px;
      height: 100%;
    }

    :deep(.el-input__suffix .el-divider--vertical) {
      display: none;
    }

    :deep(.login-sms-btn.el-button) {
      width: auto !important;
      height: 34px;
      margin: 0;
      padding: 0 14px;
      border: 1px solid rgba(255, 255, 255, 0.18);
      border-radius: 10px;
      font-size: 12px;
      font-weight: 700;
      line-height: 1;
      color: #fff !important;
      white-space: nowrap;
      background: linear-gradient(135deg, rgba(145, 50, 255, 0.92) 0%, rgba(180, 78, 255, 0.88) 100%) !important;
      box-shadow:
        0 4px 14px rgba(145, 50, 255, 0.28),
        inset 0 1px 0 rgba(255, 255, 255, 0.2);
      transition:
        transform 0.2s ease,
        box-shadow 0.2s ease,
        border-color 0.2s ease;

      &:hover:not(.is-disabled) {
        transform: translateY(-1px);
        border-color: rgba(255, 255, 255, 0.28);
        box-shadow:
          0 6px 18px rgba(145, 50, 255, 0.36),
          0 0 16px rgba(255, 255, 255, 0.1),
          inset 0 1px 0 rgba(255, 255, 255, 0.26);
      }

      &.is-countdown,
      &.is-disabled {
        color: rgba(255, 255, 255, 0.72) !important;
        background: rgba(145, 50, 255, 0.28) !important;
        box-shadow: none;
      }
    }

    :deep(.login-submit-btn.el-button--primary) {
      width: 100%;
      height: 48px;
      margin-top: 18px;
      border: 1px solid rgba(255, 255, 255, 0.14);
      border-radius: 14px;
      font-size: 16px;
      font-weight: 800;
      letter-spacing: 0.5px;
      color: #fff !important;
      background: linear-gradient(135deg, #8f2fff 0%, #b44eff 48%, #a855f7 100%) !important;
      background-size: 200% auto;
      box-shadow:
        0 12px 28px rgba(145, 50, 255, 0.24),
        0 0 0 1px rgba(255, 255, 255, 0.1),
        inset 0 1px 0 rgba(255, 255, 255, 0.18);
      transition:
        transform 0.22s ease,
        box-shadow 0.22s ease,
        background-position 0.35s ease,
        border-color 0.22s ease;
      animation: login-btn-glow 3s ease-in-out infinite;

      &:hover {
        transform: translateY(-2px);
        border-color: rgba(255, 255, 255, 0.22);
        background-position: 100% 50%;
      }

      &:active {
        transform: translateY(0);
      }
    }

    :deep(.el-divider) {
      margin: 18px 0 12px;
      border-color: rgba(255, 255, 255, 0.1);
    }

    :deep(.el-divider__text) {
      font-size: 14px;
      font-weight: 800;
      color: #ab9fc5;
      background: transparent;
    }

    :deep(.el-form-item:last-child .flex) {
      justify-content: center;
      gap: 34px;
    }

    :deep(.ant-icon) {
      display: flex;
      align-items: center;
      justify-content: center;
      width: 54px;
      height: 54px;
      border-radius: 50%;
      background: rgba(255, 255, 255, 0.05);
      border: 1px solid rgba(255, 255, 255, 0.1);
      transition:
        transform 0.22s ease,
        border-color 0.22s ease,
        box-shadow 0.22s ease;

      &:hover {
        transform: translateY(-3px);
        border-color: rgba(196, 123, 255, 0.35);
        box-shadow: 0 8px 20px rgba(160, 59, 255, 0.18);
      }
    }
  }

  @media (prefers-reduced-motion: reduce) {
    .brand,
    .kicker,
    .left-panel h2,
    .left-panel p,
    .metric,
    .login-card,
    .login-card__edge,
    .login-card__shine,
    .logo,
    .left-panel .grad,
    .kicker::before,
    :deep(.login-submit-btn) {
      animation: none !important;
    }

    .metric:hover,
    :deep(.login-submit-btn:hover),
    :deep(.ant-icon:hover) {
      transform: none;
    }
  }

  .icp {
    position: absolute;
    right: 72px;
    bottom: 24px;
    z-index: 4;
    width: 420px;
    font-size: 12px;
    font-weight: 800;
    color: #a99cc6;
    text-align: center;

    :deep(.el-button) {
      color: #a99cc6;

      &:hover {
        color: #c987ff;
      }
    }
  }

  @media (max-width: 1600px) {
    .topbar {
      left: 96px;
      right: 40px;
    }

    .left-panel {
      left: 96px;
      width: min(560px, calc(100vw - 520px));
      padding: 88px 0 64px;
    }

    .left-panel h2 {
      font-size: 62px;
      letter-spacing: -2px;
    }

    .left-panel p {
      max-width: 500px;
      font-size: 15px;
    }

    .metrics {
      gap: 12px;
      margin-top: 28px;
    }

    .metric {
      min-height: 96px;
      padding: 16px 18px;
    }

    .login-card {
      right: 40px;
      width: 380px;
    }

    .icp {
      right: 40px;
      width: 380px;
    }
  }

  @media (min-width: 1920px) {
    .topbar {
      left: 140px;
    }

    .left-panel {
      left: 140px;
      width: min(760px, calc(100vw - 720px));
      padding: 108px 0 80px;
    }

    .left-panel h2 {
      margin-top: 32px;
      font-size: 80px;
      letter-spacing: -3px;
    }

    .left-panel p {
      max-width: 620px;
      margin-top: 28px;
      font-size: 17px;
      line-height: 1.9;
    }

    .metrics {
      gap: 18px;
      margin-top: 42px;
    }

    .metric {
      min-height: 118px;
      padding: 22px 24px;
      border-radius: 24px;

      strong {
        font-size: 32px;
      }

      span {
        margin-top: 14px;
        font-size: 14px;
      }
    }

    .login-card {
      right: 168px;
      width: 500px;
      padding: 28px 32px 26px;
      border-radius: 26px;
    }

    .login-card__edge {
      border-radius: 26px;
    }

    .login-card__header {
      padding-bottom: 22px;
    }

    .login-card__logo {
      width: 54px;
      height: 54px;
      border-radius: 16px;
      font-size: 20px;
    }

    .login-card__intro {
      h3 {
        font-size: 22px;
      }

      p {
        font-size: 14px;
      }
    }

    .tabs {
      margin-top: 22px;
      padding: 6px;
      border-radius: 18px;
    }

    .tab {
      height: 48px;
      font-size: 15px;
      border-radius: 14px;
    }

    .login-form-wrap {
      :deep(.el-form-item) {
        margin-top: 18px;
      }

      :deep(.el-form-item__label) {
        margin-bottom: 10px;
        font-size: 14px;
      }

      :deep(.el-input__wrapper) {
        height: 52px;
        padding: 0 18px;
        border-radius: 16px;
      }

      :deep(.el-input__inner) {
        font-size: 16px;
      }

      :deep(.login-sms-btn.el-button) {
        height: 36px;
        padding: 0 16px;
        font-size: 13px;
      }

      :deep(.login-submit-btn.el-button--primary) {
        height: 52px;
        margin-top: 20px;
        border-radius: 16px;
        font-size: 17px;
      }
    }

    .icp {
      right: 168px;
      width: 500px;
    }
  }
}
</style>
