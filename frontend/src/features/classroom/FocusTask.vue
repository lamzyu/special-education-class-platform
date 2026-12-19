<script setup lang="ts">
import type { LessonPlan, Lesson } from "../../api/services/lessons";
import { ElMessageBox } from "element-plus";

type Activity = LessonPlan["activities"][number];
type Task = Activity["tasks"][number];
const props = defineProps<{
  plan: LessonPlan;
  activity: Activity;
  task: Task;
  step: Task["steps"][number];
  index: number;
  total: number;
  status: string;
  busy: boolean;
  split: boolean;
  adjustments: NonNullable<Lesson["execution"]["display_adjustments"]>;
  adjustmentStepId: string;
  hintIndex: number;
}>();
const emit = defineEmits<{
  previous: [];
  next: [];
  activate: [];
  complete: [];
  split: [enabled: boolean];
  hint: [index: number];
  skip: [];
}>();
async function confirmSkip() {
  try {
    await ElMessageBox.confirm("跳过当前任务后，将直接进入下一项。是否继续？", "跳过任务", {
      confirmButtonText: "跳过", cancelButtonText: "再想想", type: "warning",
    });
    emit("skip");
  } catch {
    // 用户取消时保留当前任务。
  }
}
const numerals = ["一", "二", "三", "四", "五", "六", "七", "八", "九", "十"];
const taskNumber = () => numerals[props.activity.tasks.findIndex((item) => item.id === props.task.id)] || String(props.activity.tasks.findIndex((item) => item.id === props.task.id) + 1);
const labels: Record<string, string> = {
  pending: "尚未开始", active: "正在教学", done: "任务已结束", skipped: "已跳过",
};
</script>

<template>
  <div class="main-inner">
    <h2 class="activity-title">活动{{ activity.order <= 10 ? ['一','二','三','四','五','六','七','八','九','十'][activity.order - 1] : activity.order }}　{{ activity.title }}</h2>
    <div class="title-line"><div class="task-heading"><span class="task-label">任务{{ taskNumber() }}</span><h1>{{ task.title }}</h1></div><span class="status">{{ labels[status] }}</span></div>
    <details class="info-section"><summary>课程目标</summary><p>{{ plan.goals || "未填写" }}</p></details>
    <details class="info-section"><summary>教学重点</summary><p>{{ plan.teaching_focus || "未填写" }}</p></details>
    <section v-if="plan.teaching_materials || plan.student_context" class="info-section"><h2>教学准备</h2><p v-if="plan.teaching_materials">{{ plan.teaching_materials }}</p><p v-if="plan.student_context">{{ plan.student_context }}</p></section>
    <section class="info-section"><h2>教学思路</h2><p>{{ plan.teaching_approach || "未填写" }}</p></section>
    <section class="steps-section">
      <div class="steps-heading"><h2>学生步骤</h2><label class="split"><input type="checkbox" :checked="split" :disabled="busy" @change="emit('split', ($event.target as HTMLInputElement).checked)">逐步查看</label></div>
      <ol class="steps">
        <template v-for="(item, itemIndex) in task.steps" :key="item.id">
          <li v-if="!split || item.id === step.id" class="step"><span class="number">{{ itemIndex + 1 }}</span><div>
            <template v-for="adjustment in adjustments.filter(a => a.task_id === task.id && a.step_id === item.id)" :key="adjustment.step_id">
              <p v-if="adjustment.instructions?.length">{{ adjustment.instructions[item.id === adjustmentStepId ? hintIndex : 0] || adjustment.instructions[0] }}</p>
              <p v-if="adjustment.demonstration" class="detail">教师示范：{{ adjustment.demonstration }}</p>
              <div v-if="adjustment.instructions && adjustment.instructions.length > 1 && item.id === adjustmentStepId" class="actions">
                <button class="button" :disabled="busy || hintIndex <= 0" @click="emit('hint', hintIndex - 1)">上一条提示</button><span>{{ hintIndex + 1 }} / {{ adjustment.instructions.length }}</span><button class="button" :disabled="busy || hintIndex >= adjustment.instructions.length - 1" @click="emit('hint', hintIndex + 1)">下一条提示</button>
              </div>
            </template>
            <p v-if="!adjustments.some(a => a.task_id === task.id && a.step_id === item.id && a.instructions?.length)">{{ item.instruction }}</p>
          </div></li>
        </template>
      </ol>
    </section>
    <div class="footer"><div class="actions"><button class="button" :disabled="busy || index === 0" @click="emit('previous')">{{ split && step.order > 1 ? '上一步' : '上一任务' }}</button><button class="button" :disabled="busy || index === total - 1" @click="emit('next')">{{ split && step.order < task.steps.length ? '下一步' : '下一任务' }}</button></div>
      <div class="actions"><button v-if="status === 'pending'" class="button" :disabled="busy" @click="confirmSkip">跳过此任务</button><button v-if="status === 'pending'" class="button primary" :disabled="busy" @click="emit('activate')">开始当前任务</button><button v-if="status === 'active'" class="button primary" :disabled="busy" @click="emit('complete')">结束当前任务并继续</button></div></div>
  </div>
</template>
