<script setup lang="ts">
import type { LessonPlan } from "../../api/services/lessons";
import type { Student } from "../../api/services/students";
defineProps<{ plan: LessonPlan; students: Student[]; editable?: boolean }>();
</script>
<template><div class="plan-preview"><h2>{{ plan.title }}</h2>
<div class="plan-block" v-if="plan.goals"><h3>一、课程目标</h3><p>{{ plan.goals }}</p></div>
<div class="plan-block" v-if="plan.teaching_materials || plan.student_context || plan.student_profile_ids?.length"><h3>二、教学准备</h3><p v-if="plan.teaching_materials"><strong>所需教学材料：</strong>{{ plan.teaching_materials }}</p><p v-if="plan.student_profile_ids?.length"><strong>学生档案：</strong>{{ plan.student_profile_ids.map(id => students.find(s => s.id === id)?.name || id).join('、') }}</p><p v-if="plan.student_context"><strong>学生情况：</strong>{{ plan.student_context }}</p></div>
<div class="plan-block"><h3>三、教学过程</h3><p v-if="plan.teaching_focus"><strong>教学重点：</strong>{{ plan.teaching_focus }}</p><p v-if="plan.teaching_approach"><strong>教学思路：</strong>{{ plan.teaching_approach }}</p><article v-for="(activity, ai) in plan.activities" :key="activity.id"><h4>活动 {{ ai + 1 }}：{{ activity.title }}（{{ activity.duration_min }} 分钟）</h4><div v-for="(task, ti) in activity.tasks" :key="task.id" class="task"><h4>任务 {{ ti + 1 }}：{{ task.title }}</h4><p v-if="task.objective">{{ task.objective }}</p><ol><li v-for="step in task.steps" :key="step.id">{{ step.instruction }}</li></ol></div></article></div>
<div class="plan-block" v-if="plan.assessment_content || plan.assessment_criteria"><h3>四、学习效果评价</h3><p v-if="plan.assessment_content"><strong>主要评价内容：</strong>{{ plan.assessment_content }}</p><p v-if="plan.assessment_criteria"><strong>评价标准：</strong>{{ plan.assessment_criteria }}</p></div>
<details v-if="plan.references?.length" class="plan-sources"><summary>参考来源</summary><ul><li v-for="source in plan.references" :key="source.knowledge_id"><a v-if="source.source_url" :href="source.source_url" target="_blank" rel="noopener noreferrer">{{ source.source_title }}：{{ source.source_locator || source.title }}</a><span v-else>{{ source.source_title }}：{{ source.source_locator || source.title }}</span></li></ul></details>
</div></template>
<style scoped>
.plan-preview > h2 { margin: 12px 0 30px; text-align: center; }
.plan-preview > .plan-block {
  margin: 22px 0;
  padding: 30px 36px;
  border: 1px solid var(--line, #dedfda);
  border-radius: 12px;
  background: #fff;
}
.plan-preview > .plan-block > h3 { margin: 0 0 24px; text-align: center; }
.plan-preview p { white-space: pre-wrap; line-height: 1.8; }
.plan-sources { margin: 24px 0; }
.plan-sources summary { cursor: pointer; font-weight: 600; }
.plan-sources li { margin-top: 8px; overflow-wrap: anywhere; }
.plan-preview article { padding: 18px 20px; margin: 16px 0; background: var(--el-fill-color-light); border-radius: 8px; }
.plan-preview .task { margin-left: 20px; }
@media (max-width: 760px) {
  .plan-preview > .plan-block { padding: 22px 18px; }
  .plan-preview .task { margin-left: 10px; }
}
@media print {
  .plan-preview > .plan-block { break-inside: avoid; padding: 18px; border-color: #c9c9c9; }
  .plan-preview article { break-inside: avoid; }
}
</style>
