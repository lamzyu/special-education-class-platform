<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import type { Lesson } from "../../api/services/lessons";
import type { Student } from "../../api/services/students";
import type { ReportContent } from "../../api/services/reports";
import { useAiJob } from "../ai/useAiJob";
import { readDraft, writeDraft } from "../../app/drafts";
import Button from "../../components/Button.vue";
const props = defineProps<{ lesson: Lesson; students: Student[]; disabled: boolean; beforePreview: () => Promise<boolean> }>();
const emit = defineEmits<{ preview: [content: ReportContent] }>();
const { job, error, running, available, hasPending, retry, start, restore, poll } = useAiJob(props.lesson.id, "report");
const scope = `report-request:${props.lesson.id}`;
const input = ref(readDraft<{ actual_activities: string; student_performance: string }>(scope) || { actual_activities: "", student_performance: "" });
watch(input, value => writeDraft(scope, value), { deep: true });
let awaitingResult = false;
const deliveredId = ref<string | null>(null);
const result = computed(() => job.value?.result?.kind === "report" ? job.value.result.data : null);
watch(result, value => {
  if (value && awaitingResult) {
    awaitingResult = false;
    void restoreResult();
  }
});
async function generate() {
  awaitingResult = true;
  await start({ teacher_request: "", actual_activities: input.value.actual_activities, student_performance: input.value.student_performance });
}
async function restoreResult() {
  if (!result.value || !(await props.beforePreview())) return;
  emit("preview", JSON.parse(JSON.stringify(result.value.content)));
  deliveredId.value = job.value?.id ?? null;
}
onMounted(async () => {
  await restore();
  if (job.value && ["queued", "running"].includes(job.value.status)) awaitingResult = true;
});
</script>
<template>
  <section class="agent-panel">
    <h2>生成本课报告</h2>
    <div class="teacher-report-form">
      <label for="actual-activities">实际开展</label>
      <el-input id="actual-activities" v-model="input.actual_activities" type="textarea" :rows="3" placeholder="这节课实际开展了哪些活动？" />
      <label for="student-performance">学生表现</label>
      <el-input id="student-performance" v-model="input.student_performance" type="textarea" :rows="3" placeholder="学生参与得怎么样？可以简要记录个别学生的表现。" />
    </div>
    <Button variant="primary" :loading="running" :disabled="disabled || !available || lesson.status !== 'completed'" @click="generate">生成报告</Button>
    <Button v-if="result && deliveredId !== job?.id" variant="ghost" :disabled="disabled || running" @click="restoreResult">查看上次生成结果</Button>
    <p v-if="error" class="inline-error" role="alert">{{ error }}</p>
    <p v-if="job?.error" class="inline-error" role="alert">{{ job.error.message }}</p>
    <p v-if="job?.status === 'needs_input'" class="inline-error" role="alert">报告服务需要更新，请联系管理员。</p>
    <Button v-if="hasPending || job?.status === 'failed'" size="sm" variant="ghost" :disabled="running" @click="retry">重试</Button>
    <Button v-if="error" size="sm" variant="ghost" :disabled="running" @click="poll">重新查询</Button>
  </section>
</template>
