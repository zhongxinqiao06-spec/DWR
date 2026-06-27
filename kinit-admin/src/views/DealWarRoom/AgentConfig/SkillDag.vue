<script setup lang="ts">
import { ref } from 'vue'
import { ElTabPane, ElTabs } from 'element-plus'
import DealCrudPage from '../components/DealCrudPage.vue'

defineOptions({ name: 'DealSkillDag' })

const activeTab = ref('skill-dags')
</script>

<template>
  <ElTabs v-model="activeTab">
    <ElTabPane label="Skill DAG" name="skill-dags">
      <DealCrudPage resource="skill-dags" />
    </ElTabPane>
    <ElTabPane label="Skill 定义" name="skills">
      <DealCrudPage resource="skills" />
    </ElTabPane>
  </ElTabs>
</template>
