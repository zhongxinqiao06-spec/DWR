<script setup lang="ts">
import { computed, nextTick, ref } from 'vue'
import { ElDialog, ElMessage } from 'element-plus'
import { negotiationScenarios, NegotiationScenario, TalkOption } from './scenarios'

defineOptions({ name: 'DealWorkbench' })

interface DialogueRound {
  round: number
  scenario: NegotiationScenario
  vendorReply?: string
}

const angleNames = ['采购视角', '项目视角', '业务视角', '财务视角', '法务视角']
const angleMarks = ['采', '项', '业', '财', '法']
const scenes = ['预算试探', '乙方回应', '条件交换', '付款验收', '收口促成']
const quickInterventions = [
  { label: '柔和但不让价', value: '语气柔和，但不要继续让价。' },
  { label: '降价换范围', value: '允许降价，但必须砍掉移动端和大屏。' },
  { label: '强化付款', value: '首付款必须 30%，否则不接。' },
  { label: '改成 MVP', value: '90 天只承诺 MVP，完整范围二期。' },
  { label: '卡验收', value: '拒绝主观验收，必须绑定清单和测试用例。' }
]

const scenarios = ref<NegotiationScenario[]>(structuredClone(negotiationScenarios))
const dialogueRounds = ref<DialogueRound[]>([])
const scenarioIndex = ref(0)
const selectedOption = ref(-1)
const replyDraft = ref('请从右侧选择一条 Agent 提供的话术，或直接输入乙方回应。')
const intervention = ref('')
const reportVisible = ref(false)
const talkBoard = ref<HTMLElement>()

const currentScenario = computed(() => scenarios.value[scenarioIndex.value])
const currentRound = computed(() => dialogueRounds.value.length)
const activeAngle = computed(() => Math.max(...currentScenario.value.weights))
const mainStatus = computed(() => {
  const current = dialogueRounds.value.at(-1)
  return current?.vendorReply ? '乙方已回应，等待甲方继续发难' : '等待乙方手动回应'
})

const riskClass = (risk: string) => {
  if (risk === '推荐' || risk === '稳健') return 'green'
  if (risk === '强硬') return 'red'
  return 'warn'
}

const scrollToLatest = async () => {
  await nextTick()
  if (talkBoard.value) talkBoard.value.scrollTop = talkBoard.value.scrollHeight
}

const buyerNext = () => {
  const nextIndex = dialogueRounds.value.length % scenarios.value.length
  scenarioIndex.value = nextIndex
  dialogueRounds.value.push({
    round: dialogueRounds.value.length + 1,
    scenario: structuredClone(scenarios.value[nextIndex])
  })
  selectedOption.value = -1
  replyDraft.value = '请选择右侧 Agent 提供的话术，或手动输入乙方回应。'
  scrollToLatest()
}

const selectOption = (option: TalkOption, index: number) => {
  selectedOption.value = index
  replyDraft.value = option.text
}

const applyQuickIntervention = (value: string) => {
  intervention.value = value
}

const rewriteOptions = () => {
  const requirement = intervention.value.trim()
  if (!requirement) {
    ElMessage.warning('请先输入或选择干预要求')
    return
  }

  currentScenario.value.options = currentScenario.value.options.map((option, index) => ({
    ...option,
    title:
      index === 0 && !option.title.includes('已修订') ? `${option.title}（已修订）` : option.title,
    text: option.text.includes('【乙方操作者要求】')
      ? option.text.replace(/【乙方操作者要求】[\s\S]*$/, `【乙方操作者要求】${requirement}`)
      : `${option.text}\n\n【乙方操作者要求】${requirement}`
  }))
  selectedOption.value = 0
  replyDraft.value = currentScenario.value.options[0].text
  intervention.value = ''
  ElMessage.success('候选话术已按干预要求改写')
}

const sendVendor = () => {
  const latest = dialogueRounds.value.at(-1)
  const text = replyDraft.value.trim()
  if (!latest) return
  if (!text || text.startsWith('请选择')) {
    ElMessage.warning('请先选择或编辑乙方回应')
    return
  }
  latest.vendorReply = text
  ElMessage.success('乙方回应已进入谈判记录')
  scrollToLatest()
}

const clearDraft = () => {
  replyDraft.value = ''
  selectedOption.value = -1
}

buyerNext()
</script>

<template>
  <div class="workbench-page">
    <header class="workbench-header">
      <div class="brand">
        <div class="logo">DW</div>
        <div class="brand-copy">
          <div class="brand-title">DealWarRoom｜乙方手动谈判预演台</div>
          <div class="brand-sub"
            >甲方阵营只做思考角度，正式发言由甲方代表总结；乙方话术由 Agent
            提供，用户手动选择并发言</div
          >
        </div>
      </div>
      <div class="top-meta">
        <span class="pill">华东制造业 MES</span>
        <span class="pill red">风险：高</span>
        <span class="pill warn">第 {{ currentRound }} 轮</span>
        <button type="button" @click="buyerNext">甲方继续发难</button>
        <button type="button" class="primary" @click="reportVisible = true">生成谈判预案</button>
      </div>
    </header>

    <main class="workbench-grid">
      <section class="panel left-think">
        <div class="panel-hd"><span>甲方思考角度</span><span class="pill red">内部推演</span></div>
        <div class="panel-bd">
          <div class="thought-summary">
            <h3>当前甲方综合意图</h3>
            <p>{{ currentScenario.intent }}</p>
          </div>
          <div
            v-for="(angle, index) in currentScenario.angles"
            :key="angleNames[index]"
            class="angle"
            :class="{ active: currentScenario.weights[index] === activeAngle }"
          >
            <div class="angle-top"
              ><div class="angle-icon">{{ angleMarks[index] }}</div
              ><h4>{{ angleNames[index] }}</h4></div
            >
            <p>{{ angle }}</p>
            <div class="weight"
              ><span :style="{ width: `${currentScenario.weights[index]}%` }"></span
            ></div>
          </div>
        </div>
      </section>

      <section class="panel main-talk">
        <div class="panel-hd"
          ><span>正式谈判对话区</span><span class="pill purple">{{ mainStatus }}</span></div
        >
        <div class="stage-body">
          <div class="scene-strip">
            <div
              v-for="(scene, index) in scenes"
              :key="scene"
              class="scene"
              :class="{ done: index === 0, on: index === 1 }"
            >
              {{ index + 1 }} {{ scene }}
            </div>
          </div>
          <div ref="talkBoard" class="talk-board">
            <div class="lane-title">
              <div class="buyer-head"><span class="head-dot">甲</span>甲方正式发言</div>
              <div class="vendor-head"
                ><span class="head-dot">乙</span>乙方正式发言（用户手动）</div
              >
            </div>
            <div
              v-for="item in dialogueRounds"
              :key="item.round"
              class="dialog-row"
              :class="{ 'current-row': item.round === currentRound }"
            >
              <div class="round-tag">第 {{ item.round }} 轮</div>
              <div class="slot">
                <div class="official-card buyer">
                  <div class="card-top">
                    <div class="identity"
                      ><span class="id-badge buyer">甲</span>甲方代表 · 汇总发言</div
                    >
                    <span class="time">{{ item.scenario.tags.join(' / ') }}</span>
                  </div>
                  <p>{{ item.scenario.buyer }}</p>
                  <div class="tags"
                    ><span v-for="tag in item.scenario.tags" :key="tag" class="tag-mini red">{{
                      tag
                    }}</span></div
                  >
                </div>
              </div>
              <div class="slot">
                <div v-if="item.vendorReply" class="official-card vendor">
                  <div class="card-top">
                    <div class="identity"
                      ><span class="id-badge vendor">乙</span>乙方正式回应 · 用户手动发言</div
                    >
                    <span class="time">已发出</span>
                  </div>
                  <p>{{ item.vendorReply }}</p>
                  <div class="tags"
                    ><span
                      v-for="tag in ['用户确认', '正式回应', '进入记录']"
                      :key="tag"
                      class="tag-mini blue"
                      >{{ tag }}</span
                    ></div
                  >
                </div>
                <div v-else class="official-card empty">等待乙方选择话术并手动发言</div>
              </div>
            </div>
          </div>
        </div>
      </section>

      <section class="panel right-options">
        <div class="panel-hd"
          ><span>乙方 Agent 话术库</span><span class="pill green">候选话术</span></div
        >
        <div class="panel-bd">
          <div class="option-intro">
            <h3>Agent 只提供话术，不自动替乙方发言</h3>
            <p>你需要选择、编辑并点击“作为乙方发言”，才会进入正式谈判记录。</p>
          </div>
          <button
            v-for="(option, index) in currentScenario.options"
            :key="option.title"
            type="button"
            class="option-card"
            :class="{ selected: selectedOption === index }"
            @click="selectOption(option, index)"
          >
            <span class="option-head"
              ><strong>{{ option.title }}</strong
              ><span class="pill" :class="riskClass(option.risk)">{{ option.risk }}</span></span
            >
            <span class="option-copy">{{ option.text }}</span>
            <span class="option-meta"
              ><span v-for="meta in option.meta" :key="meta" class="meta-pill">{{
                meta
              }}</span></span
            >
          </button>
          <div class="agent-advice">
            <h4>多角度提醒</h4>
            <ul
              ><li v-for="tip in currentScenario.tips" :key="tip">{{ tip }}</li></ul
            >
          </div>
        </div>
      </section>

      <section class="panel operator">
        <div class="panel-hd"
          ><span>乙方操作者发言台</span><span class="pill">你代表乙方发言</span></div
        >
        <div class="operator-body">
          <div class="draft-area">
            <label for="replyDraft">当前选择的话术草稿，可手动编辑</label>
            <textarea id="replyDraft" v-model="replyDraft"></textarea>
          </div>
          <div class="intervene-area">
            <label for="intervention">你的干预要求，会用于改写候选话术</label>
            <textarea
              id="intervention"
              v-model="intervention"
              placeholder="例如：甲方是战略客户，语气柔和；但报价不能低于 120 万，90 天只能做 MVP。"
            ></textarea>
            <div class="quick">
              <button
                v-for="item in quickInterventions"
                :key="item.label"
                type="button"
                @click="applyQuickIntervention(item.value)"
                >{{ item.label }}</button
              >
            </div>
          </div>
          <div class="action-area">
            <button type="button" class="primary" @click="rewriteOptions">按干预改写话术</button>
            <button type="button" class="green" @click="sendVendor">作为乙方发言</button>
            <button type="button" @click="buyerNext">甲方继续发难</button>
            <button type="button" class="danger" @click="clearDraft">清空草稿</button>
          </div>
        </div>
      </section>
    </main>

    <ElDialog v-model="reportVisible" title="谈判预案报告草稿" width="780px" align-center>
      <div class="report-copy">
        <p><strong>接单建议：</strong>有条件接受。</p>
        <p
          ><strong>核心机制：</strong
          >甲方多角度只作为内部压力源，最后由“甲方代表”总结成正式发言；乙方话术由 Agent
          生成候选，必须由用户选择或编辑后手动发出。</p
        >
        <p
          ><strong>主线策略：</strong
          >不单独降价，把甲方预算、周期、范围、付款、验收压力转化为范围拆分、分期交付、首付款提升和验收量化。</p
        >
      </div>
    </ElDialog>
  </div>
</template>

<style scoped lang="less">
.workbench-page {
  --bg: #f3f6fb;
  --card: #fff;
  --line: #e4eaf5;
  --text: #172033;
  --muted: #667085;
  --blue: #2f6bff;
  --blue-soft: #eef4ff;
  --blue-line: #bdd0ff;
  --red: #e5484d;
  --red-soft: #fff1f1;
  --red-line: #ffc9c9;
  --green: #16a34a;
  --green-soft: #ecfdf3;
  --orange-soft: #fff7e6;
  --purple: #7c3aed;
  --purple-soft: #f4efff;
  min-width: 1160px;
  height: calc(100vh - 86px);
  min-height: 760px;
  overflow: auto;
  background: var(--bg);
  color: var(--text);
  letter-spacing: 0;
}
* {
  box-sizing: border-box;
}
.workbench-header {
  height: 70px;
  background: #fff;
  border-bottom: 1px solid var(--line);
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 20px;
  padding: 0 22px;
}
.brand {
  display: flex;
  align-items: center;
  gap: 12px;
  min-width: 430px;
}
.logo {
  width: 38px;
  height: 38px;
  flex: 0 0 38px;
  border-radius: 8px;
  background: linear-gradient(135deg, #2f6bff, #7c3aed);
  color: #fff;
  font-weight: 900;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 10px 24px rgba(47, 107, 255, 0.28);
}
.brand-title {
  font-size: 18px;
  font-weight: 800;
}
.brand-sub {
  margin-top: 2px;
  color: var(--muted);
  font-size: 12px;
  white-space: nowrap;
}
.top-meta {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 8px;
  flex-wrap: wrap;
}
.pill {
  display: inline-flex;
  align-items: center;
  padding: 6px 10px;
  border-radius: 999px;
  background: var(--blue-soft);
  color: #2459d6;
  font-size: 12px;
  font-weight: 700;
  white-space: nowrap;
}
.pill.red {
  background: var(--red-soft);
  color: var(--red);
}
.pill.warn {
  background: var(--orange-soft);
  color: #b45309;
}
.pill.green {
  background: var(--green-soft);
  color: var(--green);
}
.pill.purple {
  background: var(--purple-soft);
  color: var(--purple);
}
button {
  border: 1px solid #d8deea;
  background: #fff;
  color: var(--text);
  border-radius: 8px;
  padding: 9px 12px;
  font: inherit;
  font-size: 13px;
  cursor: pointer;
  transition:
    transform 0.16s,
    box-shadow 0.16s,
    border-color 0.16s;
}
button:hover {
  transform: translateY(-1px);
  box-shadow: 0 8px 20px rgba(16, 24, 40, 0.08);
}
.primary {
  background: var(--blue);
  border-color: var(--blue);
  color: #fff;
}
.danger {
  background: var(--red);
  border-color: var(--red);
  color: #fff;
}
.green {
  background: var(--green);
  border-color: var(--green);
  color: #fff;
}
.workbench-grid {
  height: calc(100% - 70px);
  min-height: 690px;
  display: grid;
  grid-template-columns: 260px minmax(620px, 1fr) 340px;
  grid-template-rows: minmax(430px, 1fr) 222px;
  gap: 12px;
  padding: 12px;
}
.panel {
  min-height: 0;
  overflow: hidden;
  border: 1px solid var(--line);
  border-radius: 8px;
  background: var(--card);
  box-shadow: 0 12px 34px rgba(16, 24, 40, 0.06);
}
.panel-hd {
  height: 52px;
  padding: 0 16px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  border-bottom: 1px solid var(--line);
  font-weight: 800;
}
.panel-bd {
  height: calc(100% - 52px);
  overflow: auto;
  padding: 14px;
}
.left-think {
  grid-column: 1;
  grid-row: 1 / span 2;
}
.main-talk {
  grid-column: 2;
  grid-row: 1;
}
.right-options {
  grid-column: 3;
  grid-row: 1;
}
.operator {
  grid-column: 2 / span 2;
  grid-row: 2;
}
.thought-summary {
  margin-bottom: 12px;
  padding: 12px;
  border: 1px solid var(--red-line);
  border-radius: 8px;
  background: linear-gradient(180deg, #fff7f7, #fff);
}
.thought-summary h3 {
  margin: 0 0 8px;
  color: var(--red);
  font-size: 14px;
}
.thought-summary p {
  margin: 0;
  color: #7f1d1d;
  font-size: 12px;
  line-height: 1.55;
}
.angle {
  margin-bottom: 10px;
  padding: 12px;
  border: 1px solid var(--line);
  border-radius: 8px;
  background: #fbfcff;
  transition: 0.2s;
}
.angle.active {
  border-color: var(--red-line);
  background: #fff7f7;
  box-shadow: 0 8px 20px rgba(229, 72, 77, 0.06);
}
.angle-top {
  display: flex;
  align-items: center;
  gap: 9px;
  margin-bottom: 6px;
}
.angle-icon {
  width: 34px;
  height: 34px;
  border-radius: 8px;
  background: var(--red-soft);
  color: var(--red);
  font-weight: 900;
  display: flex;
  align-items: center;
  justify-content: center;
}
.angle:nth-child(odd) .angle-icon {
  background: var(--orange-soft);
  color: #b45309;
}
.angle h4 {
  margin: 0;
  font-size: 14px;
}
.angle p {
  margin: 0;
  color: var(--muted);
  font-size: 12px;
  line-height: 1.45;
}
.weight {
  height: 7px;
  margin-top: 8px;
  overflow: hidden;
  border-radius: 999px;
  background: #f1f3f8;
}
.weight span {
  display: block;
  height: 100%;
  border-radius: 999px;
  background: linear-gradient(90deg, var(--red), #f59e0b);
  transition: width 0.25s;
}
.stage-body {
  height: calc(100% - 52px);
  display: grid;
  grid-template-rows: 64px 1fr;
  min-height: 0;
}
.scene-strip {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 14px;
  border-bottom: 1px solid var(--line);
  background: #fbfcff;
}
.scene {
  flex: 1;
  padding: 9px 8px;
  border: 1px solid #e4e9f3;
  border-radius: 8px;
  background: #fff;
  color: var(--muted);
  font-size: 12px;
  text-align: center;
}
.scene.on {
  border-color: var(--blue);
  background: var(--blue-soft);
  color: var(--blue);
  font-weight: 800;
}
.scene.done {
  border-color: #bbf7d0;
  background: #f6fff8;
  color: var(--green);
}
.talk-board {
  height: 100%;
  overflow: auto;
  padding: 18px 20px 22px;
  background: linear-gradient(
      90deg,
      rgba(229, 72, 77, 0.045) 0 49.7%,
      rgba(47, 107, 255, 0.05) 49.7% 100%
    ),
    radial-gradient(circle at 50% 0%, rgba(47, 107, 255, 0.08), transparent 28%), #fbfcff;
}
.lane-title {
  position: sticky;
  top: 0;
  z-index: 3;
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
  margin-bottom: 14px;
}
.lane-title > div {
  height: 44px;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  border: 1px solid var(--line);
  border-radius: 8px;
  background: rgba(255, 255, 255, 0.94);
  box-shadow: 0 8px 18px rgba(16, 24, 40, 0.05);
  font-size: 14px;
  font-weight: 800;
}
.lane-title .buyer-head {
  color: var(--red);
  border-color: var(--red-line);
  background: rgba(255, 241, 241, 0.94);
}
.lane-title .vendor-head {
  color: var(--blue);
  border-color: var(--blue-line);
  background: rgba(238, 244, 255, 0.94);
}
.head-dot {
  width: 26px;
  height: 26px;
  border-radius: 8px;
  background: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
}
.dialog-row {
  position: relative;
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
  align-items: start;
  margin-bottom: 18px;
  animation: rise 0.24s ease;
}
.dialog-row::before {
  content: '';
  position: absolute;
  left: 50%;
  top: 0;
  bottom: -18px;
  width: 1px;
  background: #dbe3f0;
}
.round-tag {
  position: absolute;
  left: 50%;
  top: -8px;
  z-index: 2;
  transform: translateX(-50%);
  padding: 4px 9px;
  border: 1px solid var(--line);
  border-radius: 999px;
  background: #fff;
  color: var(--muted);
  font-size: 11px;
  font-weight: 800;
}
.slot {
  position: relative;
  z-index: 1;
  min-height: 128px;
}
.official-card {
  min-height: 128px;
  padding: 13px;
  border: 1px solid var(--line);
  border-radius: 8px;
  background: #fff;
  box-shadow: 0 8px 24px rgba(16, 24, 40, 0.05);
}
.official-card.empty {
  border-style: dashed;
  background: rgba(255, 255, 255, 0.58);
  color: #98a2b3;
  font-size: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
}
.official-card.buyer {
  border-color: var(--red-line);
  border-left: 6px solid var(--red);
  background: linear-gradient(180deg, #fff7f7, #fff);
}
.official-card.vendor {
  border-color: var(--blue-line);
  border-left: 6px solid var(--blue);
  background: linear-gradient(180deg, #f7faff, #fff);
}
.card-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 9px;
}
.identity {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 13px;
  font-weight: 800;
}
.id-badge {
  width: 30px;
  height: 30px;
  border-radius: 8px;
  color: #fff;
  font-weight: 900;
  display: flex;
  align-items: center;
  justify-content: center;
}
.id-badge.buyer {
  background: var(--red);
}
.id-badge.vendor {
  background: var(--blue);
}
.time {
  color: var(--muted);
  font-size: 11px;
  font-weight: 700;
}
.official-card p {
  margin: 0;
  white-space: pre-wrap;
  font-size: 13px;
  line-height: 1.62;
}
.tags {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-top: 10px;
}
.tag-mini,
.meta-pill {
  padding: 4px 7px;
  border: 1px solid #edf0f5;
  border-radius: 999px;
  background: #f8fafc;
  color: #475467;
  font-size: 11px;
  font-weight: 700;
}
.tag-mini.red {
  border-color: var(--red-line);
  background: var(--red-soft);
  color: var(--red);
}
.tag-mini.blue {
  border-color: var(--blue-line);
  background: var(--blue-soft);
  color: var(--blue);
}
.option-intro {
  margin-bottom: 12px;
  padding: 12px;
  border: 1px solid var(--blue-line);
  border-radius: 8px;
  background: linear-gradient(180deg, #f7faff, #fff);
}
.option-intro h3 {
  margin: 0 0 8px;
  color: var(--blue);
  font-size: 14px;
}
.option-intro p {
  margin: 0;
  color: var(--muted);
  font-size: 12px;
  line-height: 1.55;
}
.option-card {
  width: 100%;
  display: block;
  margin-bottom: 10px;
  padding: 12px;
  border-radius: 8px;
  text-align: left;
}
.option-card.selected {
  border-color: var(--blue);
  background: #f8fbff;
  box-shadow: 0 0 0 4px rgba(47, 107, 255, 0.08);
}
.option-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 8px;
}
.option-head strong {
  font-size: 14px;
}
.option-copy {
  display: block;
  color: #475467;
  white-space: pre-wrap;
  font-size: 12px;
  line-height: 1.55;
}
.option-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-top: 9px;
}
.agent-advice {
  margin-top: 12px;
  padding: 11px;
  border: 1px solid var(--line);
  border-radius: 8px;
  background: #fbfcff;
}
.agent-advice h4 {
  margin: 0 0 8px;
  font-size: 13px;
}
.agent-advice ul {
  margin: 0;
  padding-left: 18px;
  color: var(--muted);
  font-size: 12px;
  line-height: 1.7;
}
.operator-body {
  height: calc(100% - 52px);
  display: grid;
  grid-template-columns: minmax(390px, 1.15fr) minmax(320px, 0.85fr) 160px;
}
.draft-area,
.intervene-area,
.action-area {
  padding: 14px;
}
.draft-area,
.intervene-area {
  border-right: 1px solid var(--line);
}
.action-area {
  display: flex;
  flex-direction: column;
  justify-content: center;
  gap: 8px;
}
.action-area button {
  width: 100%;
}
.operator label {
  display: block;
  margin-bottom: 7px;
  color: var(--muted);
  font-size: 12px;
  font-weight: 800;
}
.operator textarea {
  width: 100%;
  resize: none;
  border: 1px solid #d8deea;
  border-radius: 8px;
  padding: 10px 11px;
  outline: none;
  font: inherit;
  font-size: 13px;
  line-height: 1.45;
  transition:
    border-color 0.16s,
    box-shadow 0.16s;
}
.operator textarea:focus {
  border-color: var(--blue);
  box-shadow: 0 0 0 4px rgba(47, 107, 255, 0.08);
}
#replyDraft {
  height: 120px;
}
#intervention {
  height: 72px;
}
.quick {
  display: flex;
  flex-wrap: wrap;
  gap: 7px;
  margin-top: 9px;
}
.quick button {
  padding: 6px 8px;
  font-size: 12px;
}
.report-copy {
  color: #344054;
  font-size: 14px;
  line-height: 1.75;
}
.report-copy p {
  margin: 0 0 12px;
}
.report-copy p:last-child {
  margin-bottom: 0;
}
@keyframes rise {
  from {
    opacity: 0;
    transform: translateY(10px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}
@media (max-width: 1500px) {
  .workbench-grid {
    grid-template-columns: 230px minmax(560px, 1fr) 310px;
  }
  .brand-sub {
    max-width: 620px;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .operator-body {
    grid-template-columns: minmax(340px, 1fr) minmax(290px, 0.8fr) 150px;
  }
}
@media (prefers-reduced-motion: reduce) {
  *,
  *::before,
  *::after {
    animation-duration: 0.01ms !important;
    transition-duration: 0.01ms !important;
  }
}
</style>
