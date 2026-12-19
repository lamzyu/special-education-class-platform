<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import type { Lesson } from "../../api/services/lessons";
import { useAiJob } from "../ai/useAiJob";
import JobStatus from "../ai/JobStatus.vue";
import { readDraft, writeDraft } from "../../app/drafts";
import Button from "../../components/Button.vue";

const props = defineProps<{ lesson: Lesson; currentTaskId?: string; currentStepId?: string; disabled: boolean }>();
const emit = defineEmits<{ adopted: []; used: []; restorePractice: []; selectStep: [id: string] }>();
const { job, error, running, available, serviceMessage, hasPending, discardPending, start, retry, resume, restore, poll, apply } =
  useAiJob(props.lesson.id, "adjust");
const task = computed(() => props.lesson.plan?.activities.flatMap((a) => a.tasks).find((t) => t.id === props.currentTaskId));
const dismissedKey = 'dismissed-variation:' + props.lesson.id;
const dismissed = ref(readDraft<string>(dismissedKey));
const preview = computed(() => {
  const item = job.value;
  const target = item?.variation_target;
  if (!item || !target || item.status !== "succeeded" || item.applied_resource ||
      item.id === dismissed.value || props.lesson.status !== "in_progress" ||
      target.display_revision !== props.lesson.execution.display_revision ||
      target.task_id !== props.currentTaskId || target.step_id !== props.currentStepId) return "";
  return item.result?.kind === "adjustment" ? item.result.data.instructions?.[0] : "";
});
const canRestore = computed(() => props.lesson.execution.display_adjustments?.some(
  a => a.task_id === props.currentTaskId && a.step_id === props.currentStepId && a.previous_display,
));
function cancelPreview() {
  if (!job.value) return;
  dismissed.value = job.value.id;
  writeDraft(dismissedKey, dismissed.value);
}
async function usePractice() {
  if (!preview.value) return;
  error.value = "";
  try {
    if (await apply()) emit("used");
  } catch (cause) {
    error.value = (cause as Error).message;
  }
}
const lastShown = ref("");
const waitingFor = ref("");
const requested = ref(false);
watch(() => job.value, (value) => {
  if (value?.variation_target) return;
  if (value && ["queued", "running"].includes(value.status)) waitingFor.value = value.id;
  if (value?.status === "succeeded" && value.applied_resource && (value.id === waitingFor.value || requested.value) && value.id !== lastShown.value) {
    requested.value = false;
    lastShown.value = value.id;
    emit("adopted");
  }
});
function discardAdjustment() {
  discardPending();
  requested.value = false;
  waitingFor.value = "";
}
function adjust(kind: "simplify" | "split" | "demonstration" | "variation") {
  if (!props.currentTaskId || !props.currentStepId) return;
  requested.value = kind !== "variation";
  return start({
    action: kind === "variation" ? "practice_variation" : kind === "demonstration" ? "add_demonstration" : "simplify_instruction",
    instruction_mode: kind === "split" ? "split" : "simplify",
    target_task_ids: [props.currentTaskId],
    step_ids: [props.currentStepId],
    replacement_material_id: null,
    teacher_request: "",
  });
}
onMounted(restore);
</script>

<template>
  <section class="agent-panel">
    <h2>调整当前任务</h2>
    <label v-if="task && task.steps.length > 1" for="adjust-step">选择要调整的步骤</label>
    <el-select v-if="task && task.steps.length > 1" id="adjust-step" :model-value="currentStepId || ''"
      placeholder="选择步骤" :disabled="disabled || running" @update:model-value="emit('selectStep', String($event))">
      <el-option v-for="step in task.steps" :key="step.id" :value="step.id" :label="`${step.order}. ${step.instruction}`" />
    </el-select>
    
    <p v-if="!available" class="subtle">{{ serviceMessage }}</p>
    <div class="adjust-actions">
      <Button variant="secondary" :loading="running" :disabled="disabled || running || !available || !currentStepId" @click="adjust('simplify')">简化指令、降低难度</Button>
      <Button variant="secondary" :loading="running" :disabled="disabled || running || !available || !currentStepId" @click="adjust('split')">更细地拆分</Button>
      <Button variant="secondary" :loading="running" :disabled="disabled || running || !available || !currentStepId" @click="adjust('demonstration')">增加教师示范</Button>
      <Button v-if="!preview" variant="secondary" :loading="running" :disabled="disabled || running || !available || !currentStepId" @click="adjust('variation')">换一种练习</Button>
      <Button v-if="canRestore" variant="secondary" :disabled="disabled || running" @click="emit('restorePractice')">恢复</Button>
    </div>
    <div v-if="preview" class="practice-preview" aria-live="polite">
      <p>{{ preview }}</p>
      <div class="practice-actions">
        <Button :disabled="disabled || running" @click="usePractice">使用</Button>
        <Button variant="secondary" :disabled="disabled || running || !available" @click="adjust('variation')">重新生成</Button>
        <Button variant="ghost" :disabled="running" @click="cancelPreview">取消</Button>
      </div>
    </div>
    <JobStatus :job="job?.variation_target && job.status === 'succeeded' ? null : job" :running="running" :error="error" :pending="hasPending" @retry="retry" @resume="resume" @poll="poll">
      <template #pending-actions>
        <Button size="sm" variant="ghost" :disabled="running" @click="discardAdjustment">放弃上次提交</Button>
      </template>
    </JobStatus>
  </section>
</template>

<style scoped>
.adjust-actions { display: flex; flex-wrap: wrap; gap: 10px; }
.practice-preview { margin-top: 16px; }
.practice-preview p { margin: 0 0 16px; line-height: 1.75; overflow-wrap: anywhere; }
.practice-actions { display: flex; flex-wrap: wrap; gap: 8px; }
</style>
