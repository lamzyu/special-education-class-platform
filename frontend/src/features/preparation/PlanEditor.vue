<script setup lang="ts">
import { computed } from "vue";
import type { Lesson, LessonPlan } from "../../api/services/lessons";
import type { Student } from "../../api/services/students";
import { newActivity, newTask, newStep, normalizeOrder, pruneTaskReferences, syncTargets } from "./planDraft";
import Button from "../../components/Button.vue";
const plan = defineModel<LessonPlan>({ required: true });
const props = defineProps<{ lesson: Lesson; students: Student[] }>();
const emit = defineEmits<{ deletePlan: [] }>();
const people = computed(() => props.students.filter(s => props.lesson.student_ids.includes(s.id)));
function participantsChanged(index: number) {
  const activity = plan.value.activities[index];
  activity.group_id = null;
  for (const task of activity.tasks) { task.participant_ids = [...activity.participant_ids]; syncTargets(task, people.value); }
}
function addActivity() { plan.value.activities.push(newActivity(props.lesson, people.value)); normalizeOrder(plan.value.activities); }
function removeActivity(index: number) { plan.value.activities.splice(index, 1); normalizeOrder(plan.value.activities); pruneTaskReferences(plan.value); }
function removeTask(ai: number, ti: number) {
  if (plan.value.activities.reduce((n, a) => n + a.tasks.length, 0) === 1) { emit("deletePlan"); return; }
  plan.value.activities[ai].tasks.splice(ti, 1); pruneTaskReferences(plan.value);
}
function updateStep(ai: number, ti: number, si: number, text: string) {
  const step = plan.value.activities[ai].tasks[ti].steps[si];
  const linked = step.display_blocks.length === 1 && step.display_blocks[0].type === "text" && step.display_blocks[0].text === step.instruction;
  step.instruction = text;
  if (linked) step.display_blocks = [{ type: "text", text }];
}
</script>
<template>
  <div class="plan-layout"><nav class="plan-nav" aria-label="教案内容"><a href="#plan-goals">一、课程目标</a><a href="#plan-preparation">二、教学准备</a><a href="#plan-process">三、教学过程</a><a href="#plan-evaluation">四、学习效果评价</a></nav><div class="plan-editor">
    <div id="plan-goals" class="plan-section"><h2>一、课程目标</h2><label>课程目标（必填）<el-input v-model="plan.goals" type="textarea" :rows="5" /></label></div>
    <div id="plan-preparation" class="plan-section"><h2>二、教学准备</h2>
      <label>所需教学材料（选填）<el-input v-model="plan.teaching_materials" type="textarea" :rows="4" /></label>
      <label>学生情况（选填）<el-select v-model="plan.student_profile_ids" multiple placeholder="选择学生档案" aria-label="选择学生档案"><el-option v-for="s in people" :key="s.id" :label="s.name" :value="s.id" /></el-select><el-input v-model="plan.student_context" type="textarea" :rows="4" placeholder="填写与本课相关的学生情况" /></label>
    </div>
    <div id="plan-process" class="plan-section"><h2>三、教学过程</h2>
      <label>教学重点（选填）<el-input v-model="plan.teaching_focus" type="textarea" :rows="4" /></label>
      <label>教学思路（选填）<el-input v-model="plan.teaching_approach" type="textarea" :rows="4" /></label>
      <h3>教学活动</h3>
      <article v-for="(activity, ai) in plan.activities" :key="activity.id" class="activity">
        <h3>活动 {{ ai + 1 }} · {{ activity.title }}</h3>
        <div class="activity-fields"><label>活动名称<el-input v-model="activity.title" /></label><label>时长（分钟）<el-input-number v-model="activity.duration_min" :min="1" :precision="0" /></label><label>参与学生<el-select v-model="activity.participant_ids" multiple @change="participantsChanged(ai)"><el-option v-for="s in people" :key="s.id" :value="s.id" :label="s.name" /></el-select></label></div>
        <div v-for="(task, ti) in activity.tasks" :key="task.id" class="task">
          <div class="task-title"><strong>任务 {{ ti + 1 }}</strong><el-input v-model="task.title" aria-label="任务名称" /><Button size="sm" variant="ghost" :disabled="activity.tasks.length === 1 && plan.activities.some(a => a !== activity && a.tasks.length > 0)" @click="removeTask(ai, ti)">删除任务</Button></div>
          <h4>学生步骤</h4>
          <div v-for="(step, si) in task.steps" :key="step.id" class="step"><span>{{ si + 1 }}</span><el-input :model-value="step.instruction" type="textarea" :rows="2" aria-label="学生步骤" @update:model-value="updateStep(ai, ti, si, $event)" /><Button size="sm" variant="ghost" :disabled="task.steps.length === 1" @click="task.steps.splice(si, 1); normalizeOrder(task.steps)">删除</Button></div>
          <Button size="sm" variant="ghost" @click="task.steps.push(newStep(task.steps.length + 1))">＋ 添加步骤</Button>
        </div>
        <Button size="sm" variant="secondary" @click="activity.tasks.push(newTask(activity.participant_ids, people))">添加任务</Button>
        <Button size="sm" variant="ghost" :disabled="plan.activities.length === 1" @click="removeActivity(ai)">删除活动</Button>
      </article>
      <Button variant="secondary" @click="addActivity">添加活动</Button>
    </div>
    <div id="plan-evaluation" class="plan-section"><h2>四、学习效果评价</h2><label>主要评价内容（选填）<el-input v-model="plan.assessment_content" type="textarea" :rows="4" /></label><label>评价标准（选填）<el-input v-model="plan.assessment_criteria" type="textarea" :rows="4" /></label></div>
  </div>
  </div>
</template>
<style scoped>
.plan-layout{display:grid;grid-template-columns:170px minmax(0,1fr);gap:24px}.plan-nav{position:sticky;top:24px;align-self:start;display:grid;gap:18px;padding:20px 8px}.plan-nav a{font-size:16px;color:inherit;text-decoration:none}.plan-editor{display:grid;gap:22px}.plan-section{padding:28px;border:1px solid var(--line, #dedfda);border-radius:12px;background:#fff}.plan-section h2{text-align:center;font-size:24px;margin:0 0 24px}.plan-section label{display:grid;gap:10px;margin:20px 0;font-size:18px;font-weight:600}.activity{margin:16px 0;padding:20px;background:var(--el-fill-color-light);border-radius:10px}.activity-fields{display:grid;grid-template-columns:1fr 160px 1fr;gap:14px}.activity-fields label{font-size:16px}.task{margin:18px 0 18px 28px;padding:18px;background:var(--el-bg-color);border:1px solid var(--el-border-color-light);border-radius:8px}.task-title{display:flex;align-items:center;gap:12px}.task-title strong{white-space:nowrap}.step{display:flex;gap:10px;align-items:flex-start;margin:10px 0 10px 20px}.step span{font-weight:700;padding:8px}@media(max-width:760px){.plan-layout{grid-template-columns:1fr}.plan-nav{display:none}.activity-fields{grid-template-columns:1fr}.task{margin-left:8px}.plan-section{padding:18px}}
</style>
