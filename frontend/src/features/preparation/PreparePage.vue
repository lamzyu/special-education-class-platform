<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, watch } from "vue";
import { onBeforeRouteLeave, onBeforeRouteUpdate, useRoute, useRouter } from "vue-router";
import { classroomApi } from "../../api/services/classroom";
import { ElMessage, ElMessageBox } from "element-plus";
import {
  lessonsApi,
  type Lesson,
  type LessonInput,
  type LessonPlan,
} from "../../api/services/lessons";
import { studentsApi, type Student } from "../../api/services/students";
import LessonConditions from "../lessons/LessonConditions.vue";
import SourceReports from "../reports/SourceReports.vue";
import { newPlan } from "./planDraft";
import PlanEditor from "./PlanEditor.vue";
import CloneLessonDialog from "../lessons/CloneLessonDialog.vue";
import PlanPreview from "./PlanPreview.vue";
import { studentMaterialsApi, type MaterialSet } from "../../api/services/studentMaterials";
import { useAiJob } from "../ai/useAiJob";
import JobStatus from "../ai/JobStatus.vue";
import TrainingPreferences from "./TrainingPreferences.vue";
import { knowledgeAreas } from "./trainingMethods";
import PreparationChat from "./PreparationChat.vue";
import PreparationBriefEditor from "./PreparationBriefEditor.vue";
import { usePreparationSession, type PreparationStage } from "./usePreparationSession";
import { nodePrepareInfo } from "../knowledge-graph/nodeMethodMap";
import AppIcon from "../../components/AppIcon.vue";
import { clearDraft, readDraft, writeDraft } from "../../app/drafts";
import Button from "../../components/Button.vue";
import ButtonGroup from "../../components/ButtonGroup.vue";

const route = useRoute();
const router = useRouter();
const id = String(route.params.id);
const stage = ref<PreparationStage>(route.query.mode === "existing" ? "existing" : "choose");
const candidatePlan = ref<LessonPlan>();
const candidateBaseline = ref("");
const candidateEditing = ref(false);
const previewSource = ref<"saved" | "candidate">("saved");
const previewReturn = ref<"manual" | "agent" | "agent-details" | "choose">("choose");
const lesson = ref<Lesson>();
const students = ref<Student[]>([]);
const conditions = ref<LessonInput>();
const editPlan = ref<LessonPlan>();
const teacherRequest = ref("");
const courseGoals = ref("");
const arrangement = ref("");
const requirements = ref("");
const areas = ref<string[]>([]);
const textbook = ref("");
const methods = ref<string[]>([]);
const supports = ref<string[]>([]);
const busy = ref(false);
const studentMaterials = ref<MaterialSet | null>(null);
const planBaseline = ref("null");
const editorMode = ref<"preview" | "edit">("preview");
const scope = `preparation:${id}`;
type PlanDraft = {
  version: number;
  conditions: LessonInput;
  plan?: LessonPlan;
  mode: "preview" | "edit";
};
const recovery = ref<PlanDraft | null>(null);
const pageError = ref("");
let loadingDraft = false;
const preferences = readDraft<{
  request: string;
  areas?: string[];
  textbook?: string;
  methods: string[];
  supports: string[];
}>(`preferences:${id}`);
teacherRequest.value = preferences?.request || "";
areas.value = preferences?.areas?.slice(0, 1).map((area) => area === "motor" ? "life_community" : area) || [];
textbook.value = preferences?.textbook || "";
methods.value = preferences?.methods || [];
supports.value = preferences?.supports || [];
// 图谱"用于备课"跳转：合并 method/node query 参数（去重，防止刷新重复拼接）
const routeQuery = useRoute().query;
const qMethod = routeQuery.method;
if (typeof qMethod === "string") {
  for (const m of qMethod.split(",")) {
    if (m && !methods.value.includes(m)) methods.value.push(m);
  }
}
const qNode = routeQuery.node;
if (typeof qNode === "string") {
  const info = nodePrepareInfo(qNode);
  if (info.note && !teacherRequest.value.includes(info.note)) {
    teacherRequest.value = teacherRequest.value
      ? `${teacherRequest.value}\n${info.note}`
      : info.note;
  }
}
watch(
  [teacherRequest, methods, supports, areas, textbook],
  () =>
    writeDraft(`preferences:${id}`, {
      request: teacherRequest.value,
      areas: areas.value,
      textbook: textbook.value,
      methods: methods.value,
      supports: supports.value,
    }),
  { deep: true },
);
const dirty = computed(
  () => JSON.stringify(editPlan.value || null) !== planBaseline.value,
);
const selectedArea = computed(() => knowledgeAreas.find((area) => area.id === areas.value[0]));

function startManual() {
  if (!editPlan.value) editPlan.value = newPlan(lesson.value!, students.value);
  editorMode.value = "edit";
  stage.value = "manual";
}
function showSavedPreview() { previewSource.value = "saved"; previewReturn.value = stage.value === "manual" ? "manual" : "choose"; editorMode.value = "preview"; stage.value = "preview"; }
function showCandidate() {
  if (job.value?.result?.kind !== "plan") return;
  candidatePlan.value = JSON.parse(JSON.stringify(job.value.result.data));
  candidateBaseline.value = JSON.stringify(candidatePlan.value);
  candidateEditing.value = false;
  previewSource.value = "candidate";
  previewReturn.value = selectedArea.value ? "agent-details" : "agent";
  stage.value = "preview";
}
const editable = computed(
  () => !!lesson.value && ["draft", "ready"].includes(lesson.value.status),
);
const conditionBaseline = ref("");
const conditionsDirty = computed(
  () =>
    !!conditions.value &&
    JSON.stringify(conditions.value) !== conditionBaseline.value,
);
watch(
  [conditions, editPlan, editorMode],
  () => {
    if (loadingDraft || !lesson.value || !conditions.value || recovery.value)
      return;
    if (dirty.value || conditionsDirty.value)
      writeDraft(scope, {
        version: lesson.value.plan_version,
        conditions: conditions.value,
        plan: editPlan.value,
        mode: editorMode.value,
      });
    else clearDraft(scope);
  },
  { deep: true, flush: "sync" },
);
function recoverDraft() {
  const value = recovery.value;
  if (!value) return;
  loadingDraft = true;
  conditions.value = value.conditions;
  editPlan.value = value.plan;
  editorMode.value = value.mode;
  recovery.value = null;
  loadingDraft = false;
  writeDraft(scope, { ...value, version: lesson.value!.plan_version });
}
async function reload() {
  clearDraft(scope);
  recovery.value = null;
  await action(load);
}
const {
  job,
  error,
  running,
  preparationAvailable,
  preparationMessage,
  bindPreparationSession,
  hasPending,
  retry,
  start,
  resume,
  restore,
  apply,
  poll,
} = useAiJob(id);
const { preparation, preparationBusy, preparationError, openingErrorCode, failedArea, pendingSubmission, chatText, briefDraftConflict,
  inputDraftConflict, briefDraft, preparationLocked, inputsDirty, briefDirty, briefConfirmed, hasPreparationDraft, selectArea,
  interact, retrySubmission, retryInteraction, showBrief, confirmBrief, completeBrief, generateFromBrief, restartPreparation,
  saveBeforeLeaving, discardPreparationDraft, invalidateSelection, leaveArea, recoverInputDraft, discardInputDraft, recoverBriefDraft, discardBriefDraft } = usePreparationSession({
  id, stage, areas, teacherRequest, courseGoals, arrangement, requirements, methods, supports, textbook, preferences,
  qMethod, qNode, bindPreparationSession, start,
});
type ExitChoice = "save" | "discard" | "cancel";
const exitDialogVisible = ref(false);
let resolveExit: ((value: ExitChoice) => void) | null = null;
const otherDrafts = computed(() => dirty.value || conditionsDirty.value || !!recovery.value);
const candidateDirty = computed(() => !!candidatePlan.value && !!candidateBaseline.value &&
  JSON.stringify(candidatePlan.value) !== candidateBaseline.value);
function chooseExit(choice: ExitChoice) {
  exitDialogVisible.value = false;
  const resolve = resolveExit;
  resolveExit = null;
  resolve?.(choice);
}
function askExit(): Promise<ExitChoice> {
  if (resolveExit) return Promise.resolve("cancel");
  exitDialogVisible.value = true;
  return new Promise((resolve) => { resolveExit = resolve; });
}
let handlingExit = false;
async function prepareExit(): Promise<boolean> {
  if (handlingExit) return false;
  if (!hasPreparationDraft.value) return true;
  if (preparationLocked.value || pendingSubmission.value) {
    ElMessage.warning("请等待当前请求完成或处理尚未确认的请求后再退出。");
    return false;
  }
  handlingExit = true;
  try {
    const choice = await askExit();
    if (choice === "cancel") return false;
    if (choice === "save") {
      try {
        await saveBeforeLeaving();
      } catch (e) {
        ElMessage.error((e as Error).message || "保存失败，请重试。");
        return false;
      }
    } else {
      try {
        discardPreparationDraft();
        clearDraft(scope);
        recovery.value = null;
        if (otherDrafts.value) await load();
      } catch (e) {
        ElMessage.error((e as Error).message || "无法清理本机草稿，请重试。");
        return false;
      }
    }
    return true;
  } finally {
    handlingExit = false;
  }
}
async function returnToAreas() {
  if (!await prepareExit()) return;
  await leaveArea();
}
const beforeUnload = (event: BeforeUnloadEvent) => {
  if (otherDrafts.value || hasPreparationDraft.value || candidateDirty.value) {
    event.preventDefault();
    event.returnValue = "";
  }
};
onMounted(() => window.addEventListener("beforeunload", beforeUnload));
onUnmounted(() => {
  window.removeEventListener("beforeunload", beforeUnload);
  chooseExit("cancel");
});
async function confirmRouteExit(): Promise<boolean> {
  if (!await confirmCandidateExit()) return false;
  const hadPreparationDraft = hasPreparationDraft.value;
  if (hadPreparationDraft && !await prepareExit()) return false;
  if (!hadPreparationDraft && !await confirmPlanDraftExit()) return false;
  invalidateSelection();
  return true;
}
onBeforeRouteLeave(confirmRouteExit);
onBeforeRouteUpdate((to, from) => to.path === from.path ? true : confirmRouteExit());

async function load() {
  const data = await lessonsApi.get(id);
  loadingDraft = true;
  pageError.value = "";
  lesson.value = data;
  studentMaterials.value = await studentMaterialsApi.forLesson(id);
  if (route.query.mode !== "choose" && data.plan && stage.value === "choose") stage.value = "existing";
  conditions.value = {
    title: data.title,
    student_ids: [...data.student_ids],
    planned_duration_min: data.planned_duration_min,
    available_materials: data.available_materials.map((m) => ({ ...m })),
    previous_report_ids: [...data.previous_report_ids],
  };
  editPlan.value = data.plan
    ? JSON.parse(JSON.stringify(data.plan))
    : undefined;
  planBaseline.value = JSON.stringify(editPlan.value || null);
  conditionBaseline.value = JSON.stringify(conditions.value);
  recovery.value = editable.value ? readDraft<PlanDraft>(scope) : null;
  loadingDraft = false;
  if (recovery.value?.version === data.plan_version) recoverDraft();
}
async function action(work: () => Promise<void>) {
  if (busy.value) return;
  busy.value = true;
  pageError.value = "";
  try {
    await work();
  } catch (e) {
    pageError.value = (e as Error).message;
    ElMessage.error((e as Error).message);
  } finally {
    busy.value = false;
  }
}
async function saveConditions() {
  if (!lesson.value || !conditions.value) return;
  await action(async () => {
    const saveBoth = dirty.value && !!editPlan.value;
    await lessonsApi.update(id, {
      ...conditions.value,
      expected_plan_version: lesson.value!.plan_version,
      ...(saveBoth ? { plan: editPlan.value } : {}),
    });
    clearDraft(scope);
    await load();
    ElMessage.success(saveBoth ? "备课条件和教案已保存" : "备课条件已保存");
  });
}
async function adopt() {
  await action(async () => {
    if (!candidatePlan.value) throw new Error("没有可采用的候选教案");
    const candidate = JSON.parse(JSON.stringify(candidatePlan.value)) as LessonPlan;
    const applied = await apply(candidate);
    if (!applied) throw new Error("候选教案尚未采用，请重试");
    candidateBaseline.value = "";
    clearDraft(scope);
    await load();
    previewSource.value = "saved";
    stage.value = "preview";
    ElMessage.success("教案已采用并保存");
  });
}
async function confirmPlan() {
  if (!lesson.value || !editPlan.value || lesson.value.status !== "draft" || recovery.value) return;
  if (dirty.value || conditionsDirty.value) {
    await savePlan();
    if (dirty.value || conditionsDirty.value || pageError.value) return;
  }
  await action(async () => {
    lesson.value = await classroomApi.action(id, {
      action: "confirm_plan", expected_plan_version: lesson.value!.plan_version,
    });
    editorMode.value = "preview";
    ElMessage.success("教案已确认");
  });
}

async function enterClassroom() {
  if (lesson.value?.status !== "ready" || otherDrafts.value) return;
  await action(async () => {
    lesson.value = await classroomApi.action(id, {
      action: "start", expected_plan_version: lesson.value!.plan_version,
    });
    if (lesson.value!.status !== "in_progress") throw new Error("当前课程不能进入课堂");
    await router.push(`/lessons/${id}/classroom`);
  });
}
async function returnFromPreview() {
  if (!await confirmCandidateExit()) return;
  if (previewSource.value !== "candidate" && !await confirmPlanDraftExit()) return;
  stage.value = stage.value === "existing" ? "choose" : previewReturn.value;
}
async function returnFromManual() {
  if (await confirmPlanDraftExit()) stage.value = "choose";
}
async function regeneratePlan() {
  if (await confirmPlanDraftExit()) stage.value = "agent";
}
async function confirmPlanDraftExit(): Promise<boolean> {
  if (!otherDrafts.value) return true;
  const choice = await askExit();
  if (choice === "cancel") return false;
  if (choice === "save") {
    if (recovery.value) recoverDraft();
    await savePlan();
    return !pageError.value && !dirty.value && !conditionsDirty.value;
  }
  clearDraft(scope);
  recovery.value = null;
  await load();
  return true;
}
async function confirmCandidateExit(): Promise<boolean> {
  if (previewSource.value !== "candidate" || !candidateDirty.value) return true;
  const choice = await askExit();
  if (choice === "cancel") return false;
  if (choice === "discard") {
    candidatePlan.value = undefined;
    candidateBaseline.value = "";
    return true;
  }
  await adopt();
  return !pageError.value && !candidateDirty.value;
}
async function editSavedPlan() {
  editorMode.value = "edit";
}
async function deleteLastTask(candidate = false) {
  try {
    await ElMessageBox.confirm("删除掉最后一份任务后教案将被删除，是否继续删除任务？", "删除教案", {
      confirmButtonText: "继续删除", cancelButtonText: "取消", type: "warning",
    });
  } catch { return; }
  if (candidate) {
    candidatePlan.value = undefined;
    stage.value = "agent-details";
    return;
  }
  if (lesson.value?.plan) {
    await lessonsApi.deletePlan(id, lesson.value.plan_version);
    clearDraft(scope);
    await load();
  } else {
    editPlan.value = undefined;
    clearDraft(scope);
  }
  stage.value = "choose";
}
async function generateMaterials() {
  if (!lesson.value || lesson.value.status !== "ready") return;
  if (studentMaterials.value && studentMaterials.value.source_plan_version !== lesson.value.plan_version) {
    try {
      await ElMessageBox.confirm("教案内容已发生改变，是否重新生成学生材料？", "学生材料", {
        confirmButtonText: "是", cancelButtonText: "否",
      });
    } catch { return; }
  }
  await router.push(`/lessons/${id}/student-materials?generate=1`);
}
async function savePlan() {
  if (!lesson.value || !editPlan.value) return;
  if (conditionsDirty.value) {
    await saveConditions();
    return;
  }
  await action(async () => {
    await lessonsApi.savePlan(id, lesson.value!.plan_version, editPlan.value!);
    clearDraft(scope);
    await load();
    if (stage.value === "existing" || stage.value === "preview") editorMode.value = "preview";
    ElMessage.success("教案草稿已保存");
  });
}
async function initialize() {
  await action(async () => {
    students.value = (await studentsApi.list()).items;
    await load();
    await restore();
  });
}
onMounted(initialize);
</script>
<template>
  <el-dialog v-model="exitDialogVisible" title="保存修改" width="min(520px, 92vw)"
    :close-on-click-modal="false" @close="chooseExit('cancel')">
    <p>是否保存本次修改后退出？</p>
    <template #footer>
      <Button variant="ghost" @click="chooseExit('cancel')">取消</Button>
      <Button variant="secondary" @click="chooseExit('discard')">不保存并退出</Button>
      <Button variant="primary" @click="chooseExit('save')">保存并退出</Button>
    </template>
  </el-dialog>
  <template v-if="lesson">
    <p v-if="pageError" class="inline-error" role="alert">{{ pageError }}</p>
    <div v-if="recovery" class="preview-notice">本机有未保存的教案修改，请先选择。
      <ButtonGroup><Button size="sm" variant="ghost" :disabled="busy" @click="recoverDraft">恢复草稿</Button><Button size="sm" variant="quiet" :disabled="busy" @click="reload">放弃本机草稿</Button></ButtonGroup>
    </div>
    <div class="page-title"><div><router-link to="/lessons" class="back-link">← 返回课前规划</router-link><span class="stage-tag stage-sage">课前 · 备课</span><h1>{{ lesson.title }}</h1></div>
      <ButtonGroup><CloneLessonDialog :lesson="lesson" :disabled="busy || dirty || conditionsDirty" /><Button variant="ghost" :disabled="busy" @click="reload">重新读取</Button></ButtonGroup>
    </div>
    <div v-if="stage === 'choose'" class="workflow-strip" aria-label="备课步骤">
      <span>01 设置课堂条件</span><i /><span class="current">02 选择知识板块与教学方式</span><i /><span>03 生成与编辑教案</span>
    </div>
    <div class="preparation-flow">
      <section v-if="stage === 'choose'">
        <p class="eyebrow">生成教案</p><h2>选择编写方式</h2>
        <div class="preparation-choice-grid">
          <button type="button" class="preparation-choice" @click="stage = 'agent'"><strong>Agent 生成</strong><span>选择教学内容和方式，生成候选教案</span><b>开始生成 →</b></button>
          <button type="button" class="preparation-choice" @click="startManual"><strong>手动编写</strong><span>自己添加教学活动，可选择让 Agent 扩展</span><b>开始编写 →</b></button>
        </div>
        <Button v-if="editPlan" variant="ghost" @click="stage = 'existing'">查看已保存教案</Button>
      </section>
      <template v-else-if="stage === 'agent'">
        <Button variant="ghost" size="sm" :disabled="preparationBusy" @click="stage = 'choose'">← 返回编写方式</Button>
        <section class="area-selection">
          <p class="eyebrow">Agent 生成</p>
          <h2>这堂课，想教什么？</h2>
          
          <p v-if="preparationBusy" class="subtle" aria-live="polite">正在进入备课…</p>
          <div v-if="preparationError && failedArea" class="inline-error" role="alert">
            <p>{{ preparationError }}（错误代码：{{ openingErrorCode }}）</p>
            <Button size="sm" variant="secondary" :disabled="preparationBusy" @click="selectArea(failedArea)">重新尝试</Button>
          </div>
          <div class="area-list" aria-label="知识板块">
            <button v-for="area in knowledgeAreas" :key="area.id" type="button" class="area-choice" :class="{ 'is-selected': areas[0] === area.id }" :aria-pressed="areas[0] === area.id" :disabled="preparationBusy || ((running || hasPending || preparationLocked) && !!areas.length && areas[0] !== area.id)" @click="selectArea(area.id)">
              <span class="area-choice-copy"><strong>{{ area.title }}</strong></span>
              <span class="area-choice-arrow" aria-hidden="true">→</span>
            </button>
          </div>
          <p v-if="running || hasPending || preparationLocked" class="subtle">请先在当前备课中完成正在处理的任务。</p>
          <div v-if="job && !job.preparation_session_id">
            <h3>历史生成任务</h3>
            <JobStatus :job="job" :running="running" :error="error" :pending="hasPending" hide-classroom-link
              @retry="retry" @resume="resume" @poll="poll" />
            <Button v-if="job.result?.kind === 'plan' && !job.applied_resource" variant="secondary" @click="showCandidate">查看历史候选教案</Button>
          </div>
        </section>
      </template>
      <template v-else-if="stage === 'agent-details' && selectedArea">
        <Button variant="ghost" size="sm" :disabled="preparationLocked || !!pendingSubmission" @click="returnToAreas">← 返回知识板块</Button>
        <section>
          <p class="eyebrow">Agent 生成 · {{ selectedArea.title }}</p>
          <h2>{{ selectedArea.title }}备课</h2>
          
          <p v-if="preparationError" class="inline-error" role="alert">{{ preparationError }}</p>
          <p v-if="inputDraftConflict" class="preview-notice">本机备课草稿与保存的内容不同。
            <Button size="sm" variant="secondary" @click="recoverInputDraft">恢复本机草稿</Button>
            <Button size="sm" variant="ghost" @click="discardInputDraft">使用已保存内容</Button>
          </p>
          <Button v-if="!preparation && !preparationBusy" variant="secondary" @click="selectArea(selectedArea.id)">重新读取备课</Button>
          <p v-if="preparationBusy && !preparation" class="subtle">正在读取备课内容…</p>
          <template v-if="preparation">
          <fieldset :disabled="briefConfirmed" style="border: 0; padding: 0; margin: 0">
          <h3>教学方式（可多选）</h3><TrainingPreferences v-model="methods" />
          <h3>希望提供的支持</h3><el-checkbox-group v-model="supports"><el-checkbox value="视觉步骤提示">视觉步骤提示</el-checkbox><el-checkbox value="短句指令">短句指令</el-checkbox><el-checkbox value="示范支持">示范支持</el-checkbox></el-checkbox-group>
          <h3>培智教材参考（可选）</h3><el-input v-model="textbook" placeholder="教材名称、年级、单元或课题" />
          <h3>课程目标（必填）</h3><el-input v-model="courseGoals" type="textarea" :rows="4" placeholder="填写希望学生学会什么" />
          <h3>课堂大致安排（选填）</h3><el-input v-model="arrangement" type="textarea" :rows="4" placeholder="填写计划开展的活动" />
          <h3>课堂要求（选填）</h3><el-input v-model="requirements" type="textarea" :rows="4" placeholder="填写其他教学要求" />
          </fieldset>
          <div class="agent-actions">
            <Button v-if="!briefConfirmed" variant="primary" :loading="preparationBusy" :disabled="preparationLocked || !!pendingSubmission || inputDraftConflict || running || !preparationAvailable(selectedArea.id)" @click="interact('summarize')">整理教学内容</Button>
            <Button v-if="!briefConfirmed" variant="secondary" :disabled="preparationLocked || !!pendingSubmission || inputDraftConflict || running" @click="stage = 'agent-chat'">与 Agent 对话</Button>
            <Button v-if="briefConfirmed" variant="secondary" :disabled="preparationLocked || running" @click="restartPreparation">开始新一轮备课</Button>
            <Button v-if="preparation.brief" variant="ghost" @click="showBrief">查看教学摘要</Button>
          </div>
          <p class="subtle">{{ preparationMessage(selectedArea.id) }}</p>
          <Button v-if="pendingSubmission && !preparationLocked" size="sm" variant="ghost" @click="retrySubmission">重试提交</Button>
          <p v-if="preparation.context_changed" class="inline-error">课程或学生资料已变化，请重新整理教学内容。</p>
          <p v-if="preparation.interactions.at(-1)?.status === 'failed'" class="inline-error">
            {{ preparation.interactions.at(-1)?.error?.message || '本次请求未完成' }}
            <Button size="sm" variant="ghost" :disabled="preparationLocked" @click="retryInteraction(preparation.interactions.at(-1)!.id)">重试</Button>
          </p>
          <p v-if="preparation.brief && !briefConfirmed" class="subtle">请先查看并确认最新教学摘要。</p>
          <div v-if="briefConfirmed" class="agent-actions">
            <Button variant="primary" :loading="running" :disabled="busy || !!recovery || dirty || conditionsDirty || preparationLocked || !preparationAvailable(selectedArea.id) || lesson.status !== 'draft'" @click="generateFromBrief">生成候选教案</Button>
          </div>
          <JobStatus :job="job" :running="running" :error="error" :pending="hasPending" hide-classroom-link @retry="retry" @resume="resume" @poll="poll" />
          <Button v-if="job?.result?.kind === 'plan' && !job.applied_resource" variant="primary" @click="showCandidate">查看并编辑候选教案 →</Button>
          </template>
        </section>
      </template>
      <template v-else-if="stage === 'agent-chat' && selectedArea && preparation">
        <Button variant="ghost" size="sm" @click="stage = 'agent-details'">← 返回备课</Button>
        <p class="eyebrow">{{ selectedArea.title }} · 备课对话</p>
        <PreparationChat v-model="chatText" :key="preparation.id" :session="preparation" :busy="preparationLocked || !!pendingSubmission || running" :error="preparationError"
          @send="interact('chat', $event)" @summarize="interact('summarize')"
          @retry="retryInteraction" @back="stage = 'agent-details'" />
        <Button v-if="pendingSubmission && !preparationLocked" size="sm" variant="ghost" @click="retrySubmission">重试提交</Button>
      </template>
      <template v-else-if="stage === 'agent-brief' && preparation && briefDraft">
        <Button variant="ghost" size="sm" @click="stage = 'agent-details'">← 返回备课</Button>
        <p v-if="briefDraftConflict" class="preview-notice">本机摘要草稿与最新摘要不同。
          <Button size="sm" variant="secondary" @click="recoverBriefDraft">恢复本机摘要</Button>
          <Button size="sm" variant="ghost" @click="discardBriefDraft">使用最新摘要</Button>
        </p>
        <Button v-if="pendingSubmission && !preparationLocked" size="sm" variant="ghost" @click="retrySubmission">重试提交</Button>
        <p v-if="preparation.interactions.at(-1)?.status === 'failed'" class="inline-error">
          {{ preparation.interactions.at(-1)?.error?.message || '本次请求未完成' }}
          <Button size="sm" variant="ghost" :disabled="preparationLocked" @click="retryInteraction(preparation.interactions.at(-1)!.id)">重试</Button>
        </p>
        <PreparationBriefEditor v-model="briefDraft" :busy="preparationLocked || !!pendingSubmission || running || briefConfirmed"
          :confirmed="briefConfirmed" :changed-context="preparation.context_changed" :unsaved-inputs="inputsDirty || inputDraftConflict" :draft-conflict="briefDraftConflict" :error="preparationError"
          @confirm="confirmBrief" @complete="completeBrief" @regenerate="interact('summarize')" @back="stage = 'agent-details'" />
      </template>
      <template v-else-if="stage === 'manual'">
        <Button variant="ghost" size="sm" :disabled="preparationBusy" @click="returnFromManual">← 返回编写方式</Button>
        <section><h2 style="text-align:center">编写教案</h2>
          <PlanEditor v-if="editPlan" v-model="editPlan" :lesson="lesson" :students="students" @delete-plan="deleteLastTask()" />
          <p v-if="dirty" class="subtle">有尚未保存的修改。</p>
          <Button variant="secondary" :loading="busy" :disabled="!!recovery || !dirty || !editable" @click="savePlan">保存手写教案</Button>
          <Button v-if="lesson.plan && lesson.status === 'draft'" variant="secondary" @click="regeneratePlan">重新生成整份教案</Button>
        </section>
      </template>
      <template v-else-if="stage === 'existing' || stage === 'preview'">
        <Button variant="ghost" size="sm" @click="returnFromPreview">← 返回</Button>
        <section v-if="previewSource === 'candidate' && stage === 'preview' && candidatePlan">
          <p class="eyebrow">候选教案</p><h2>预览并修改教案</h2>
          <ButtonGroup><Button variant="secondary" @click="candidateEditing = false">预览</Button><Button variant="secondary" @click="candidateEditing = true">编辑</Button></ButtonGroup>
          <PlanEditor v-if="candidateEditing" v-model="candidatePlan" :lesson="lesson" :students="students" @delete-plan="deleteLastTask(true)" /><PlanPreview v-else :plan="candidatePlan" :students="students" />
          <Button variant="primary" :loading="busy" :disabled="!!recovery || dirty || conditionsDirty || lesson.status !== 'draft'" @click="adopt">采用并保存教案</Button>
        </section>
        <section v-else>
          <p class="eyebrow">{{ stage === 'existing' ? '已有教案' : '教案预览' }}</p><h2>{{ stage === 'existing' ? '已保存的教案' : '预览并修改教案' }}</h2>
          <p class="subtle">确认教案后，可以生成学生材料或进入课堂。</p>
          <template v-if="editPlan">
            <ButtonGroup><Button v-if="editable" variant="secondary" :disabled="editorMode === 'edit' && dirty" @click="editorMode === 'edit' ? editorMode = 'preview' : editSavedPlan()">{{ editorMode === 'edit' ? '完成编辑' : '编辑' }}</Button><Button :to="`/lessons/${id}/print`" variant="ghost" size="sm">打印教案</Button></ButtonGroup>
            <PlanEditor v-if="editorMode === 'edit' && editable" v-model="editPlan" :lesson="lesson" :students="students" @delete-plan="deleteLastTask()" /><PlanPreview v-else :plan="editPlan" :students="lesson.student_snapshots?.length && !dirty ? lesson.student_snapshots : students" />
            <p v-if="dirty" class="subtle">有尚未保存的教案修改。</p>
            <Button v-if="editable" variant="secondary" :loading="busy" :disabled="!!recovery || !dirty" @click="savePlan">保存教案修改</Button>
            <Button v-if="lesson.status === 'draft'" variant="primary" :loading="busy" :disabled="!!recovery || running" @click="confirmPlan">确认教案</Button>
            <Button v-if="lesson.status === 'draft'" variant="secondary" :disabled="running" @click="regeneratePlan">重新生成整份教案</Button>
            <Button v-if="lesson.status === 'ready'" variant="primary" :loading="busy" :disabled="otherDrafts || running" @click="enterClassroom">进入课堂 →</Button>
            <Button v-if="lesson.status === 'in_progress'" :to="`/lessons/${id}/classroom`" variant="primary">返回课堂 →</Button>
            <div v-if="lesson.status === 'ready' || studentMaterials">
              <Button v-if="lesson.status === 'ready'" variant="secondary" :disabled="busy || running || otherDrafts || editorMode === 'edit'" @click="generateMaterials">生成学生材料 <span v-if="studentMaterials && studentMaterials.source_plan_version !== lesson.plan_version" title="教案内容已发生改变，是否重新生成学生材料？"><AppIcon name="bell" :size="16" /></span></Button>
              <Button v-if="studentMaterials" variant="ghost" :to="`/student-materials/${studentMaterials.id}`">查看学生材料</Button>
            </div>
          </template>
          <div v-else><el-empty description="这门课还没有保存教案" /><Button variant="secondary" @click="stage = 'choose'">选择生成方式</Button></div>
        </section>
      </template>
    </div>
  </template>
  <el-empty v-else :description="pageError || '正在读取课程…'"><Button v-if="pageError" variant="secondary" :loading="busy" @click="initialize">重新读取课程</Button></el-empty>
</template>

<style scoped>
.preparation-flow { max-width: 1020px; margin: 0 auto; }
.preparation-flow > .button-link { margin-bottom: 16px; }
.preparation-flow section { margin-top: 18px; }
.preparation-flow h3 { margin-top: 28px; }
.preparation-choice-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 18px; }
.preparation-choice { display:flex; flex-direction:column; align-items:flex-start; gap:12px; padding:28px; text-align:left; border:1px solid var(--line); border-radius:14px; background:#ffffff; color:var(--ink); }
.preparation-choice strong { font-size:20px; } .preparation-choice span { color:var(--muted); } .preparation-choice b { color:var(--green); }
.area-list { display: grid; gap: 12px; margin-top: 24px; }
.area-choice { display: flex; align-items: center; justify-content: space-between; gap: 20px; width: 100%; padding: 20px 24px; border: 1px solid var(--line); border-radius: 14px; background: #ffffff; color: var(--ink); text-align: left; cursor: pointer; transition: border-color .2s, background-color .2s; }
.area-choice:hover, .area-choice.is-selected { border-color: #8c949a; background: #f3f4f3; }
.area-choice:focus-visible { outline: 3px solid #8c949a; outline-offset: 2px; }
.area-choice:disabled { cursor: not-allowed; opacity: .65; }
.area-choice-copy { display: flex; flex-direction: column; gap: 6px; }
.area-choice-copy strong { font-size: 16px; }
.area-choice-copy small { color: var(--muted); font-size: 14px; }
.area-choice-arrow { color: var(--green); font-size: 20px; }
.agent-actions { display: flex; flex-wrap: wrap; gap: 12px; margin-top: 20px; }
.agent-chat-placeholder { padding: 28px; border: 1px solid var(--line); border-radius: 14px; background: #ffffff; }
@media (max-width:760px) { .preparation-choice-grid { grid-template-columns:1fr; } }
</style>
