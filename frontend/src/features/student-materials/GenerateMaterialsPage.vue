<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, watch } from "vue";
import { onBeforeRouteLeave, useRoute, useRouter } from "vue-router";
import { ElMessage, ElMessageBox } from "element-plus";
import type { StudentMaterialCandidate } from "../../api/services/jobs";
import { lessonsApi, type Lesson } from "../../api/services/lessons";
import Button from "../../components/Button.vue";
import { useAiJob } from "../ai/useAiJob";
import BlocksEditor from "../preparation/BlocksEditor.vue";

const route = useRoute();
const router = useRouter();
const lessonId = String(route.params.id);
const lesson = ref<Lesson | null>(null);
const candidates = ref<StudentMaterialCandidate[]>([]);
const baseline = ref("");
const { job, error, running, start, restore, retry, applyMaterials } = useAiJob(lessonId, "student_materials");
const dirty = computed(() => !!baseline.value && JSON.stringify(candidates.value) !== baseline.value);
const beforeUnload = (event: BeforeUnloadEvent) => {
  if (dirty.value) { event.preventDefault(); event.returnValue = ""; }
};
watch(() => job.value?.status, () => {
  if (job.value?.status !== "succeeded" || job.value.result?.kind !== "student_materials" || job.value.applied_resource) return;
  candidates.value = JSON.parse(JSON.stringify(job.value.result.data));
  baseline.value = JSON.stringify(candidates.value);
});
async function save(): Promise<string | null> {
  try {
    const saved = await applyMaterials(candidates.value.map((_, index) => ({
      index, title: candidates.value[index].title, blocks: candidates.value[index].blocks,
    })));
    if (!saved) return null;
    baseline.value = "";
    return saved.id;
  } catch (cause) { ElMessage.error((cause as Error).message); return null; }
}
async function saveAndOpen() {
  const id = await save();
  if (id) await router.replace(`/student-materials/${id}`);
}
onBeforeRouteLeave(async () => {
  if (!dirty.value) return true;
  try {
    await ElMessageBox.confirm("学生材料有修改，是否保存？", "保存学生材料", {
      confirmButtonText: "保存", cancelButtonText: "不保存", distinguishCancelAndClose: true,
    });
    return !!(await save());
  } catch (choice) { return choice === "cancel"; }
});
onMounted(async () => {
  window.addEventListener("beforeunload", beforeUnload);
  try {
    lesson.value = await lessonsApi.get(lessonId);
    await restore();
    if (route.query.generate === "1") await start({ expected_plan_version: lesson.value.plan_version });
  } catch (cause) { ElMessage.error((cause as Error).message); }
});
onUnmounted(() => window.removeEventListener("beforeunload", beforeUnload));
</script>

<template>
  <div class="page-title"><div><router-link :to="`/lessons/${lessonId}/prepare?mode=existing`">← 返回教案</router-link><h1>学生材料</h1></div></div>
  <p v-if="running">正在生成学生材料…</p>
  <p v-if="error" class="inline-error">{{ error }}</p>
  <template v-if="job?.status === 'failed'"><p class="inline-error">{{ job.error?.message }}</p><Button variant="secondary" @click="retry">重试</Button></template>
  <template v-if="candidates.length">
    <div>
      <section v-for="(candidate, index) in candidates" :key="index">
        <h2>{{ candidate.section === "visual_schedule" ? "视觉日程" : candidate.section === "steps" ? "步骤单" : "检查清单" }}</h2>
        <el-input v-model="candidate.title" aria-label="材料标题" />
        <BlocksEditor v-model="candidate.blocks" label="材料内容" :hide-images="candidate.section === 'visual_schedule'" />
      </section>
    </div>
    <Button variant="primary" :disabled="running" @click="saveAndOpen">保存学生材料</Button>
  </template>
</template>
