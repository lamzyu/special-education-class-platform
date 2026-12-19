<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import { ElMessage } from "element-plus";
import { lessonsApi, type Lesson } from "../../api/services/lessons";
import Button from "../../components/Button.vue";
import ButtonGroup from "../../components/ButtonGroup.vue";
import AppIcon from "../../components/AppIcon.vue";
import { studentsApi, type Student } from "../../api/services/students";
import {
  reportsApi,
  type ClassroomReport,
  type ReportContent,
  type TeacherReportInput,
} from "../../api/services/reports";
import { classroomApi } from "../../api/services/classroom";
import RecordNotebook from "../records/RecordNotebook.vue";
import StatisticsTable from "./StatisticsTable.vue";
import { askDraftChoice, useUnsavedChanges } from "../../app/useUnsavedChanges";
import ReportEditor from "./ReportEditor.vue";
import { clearDraft, readDraft, writeDraft } from "../../app/drafts";
import { ApiError } from "../../api/client";
const route = useRoute();
const router = useRouter();
const id = String(route.params.id);
function reportQuery(reportId?: string) {
  return router.replace({ query: { ...route.query, report_id: reportId } });
}
const lesson = ref<Lesson>();
const students = ref<Student[]>([]);
const saved = ref<ClassroomReport>();
const content = ref<ReportContent>();
const baseline = ref("");
const error = ref("");
const busy = ref(false);
const editing = ref(false);
const generatedPreview = ref<ReportContent | null>(null);
const historyPlan = ref("");
const noteDirty = ref(false);
const notebook = ref<InstanceType<typeof RecordNotebook> | null>(null);
useUnsavedChanges(computed(() => dirty.value || noteDirty.value || !!recovery.value || !!pending.value), async () => {
  if (busy.value) return false;
  if (dirty.value || recovery.value || pending.value) {
    const choice = await askDraftChoice("报告");
    if (choice === "cancel") return false;
    if (choice === "save") {
      if (recovery.value) recoverDraft();
      await save();
      if (dirty.value || pending.value || error.value) return false;
    } else {
      loadingDraft = true;
      pending.value = undefined;
      recovery.value = null;
      clearDraft(scope);
      if (saved.value) setContent(saved.value.content);
      else baseline.value = JSON.stringify(content.value);
      loadingDraft = false;
    }
  }
  return !noteDirty.value || (notebook.value ? await notebook.value.handleExit() : false);
});
type PendingReport = { signature: string; body: TeacherReportInput };
const pending = ref<PendingReport>();
const scope = `report-editor:${id}`;
type ReportDraft = {
  reportId?: string;
  revision?: number;
  planVersion: number;
  recordVersion: number;
  content: ReportContent;
  pending?: PendingReport;
};
const recovery = ref<ReportDraft | null>(null);
let loadingDraft = true;
function persist() {
  if (loadingDraft || !content.value || !lesson.value || recovery.value) return;
  if (dirty.value || pending.value)
    writeDraft(scope, {
      reportId: saved.value?.id,
      revision: saved.value?.revision,
      planVersion: lesson.value.plan_version,
      recordVersion: lesson.value.record_version,
      content: content.value,
      pending: pending.value,
    });
  else clearDraft(scope);
}
watch([content, pending], persist, { deep: true });
function recoverDraft() {
  if (!recovery.value) return;
  content.value = recovery.value.content;
  pending.value = saved.value?.revision === recovery.value.revision
    ? recovery.value.pending
    : undefined;
  recovery.value = null;
  persist();
}
const dirty = computed(
  () => !!content.value && JSON.stringify(content.value) !== baseline.value,
);
const stale = computed(
  () =>
    !!saved.value &&
    !!lesson.value &&
    (saved.value.source_plan_version !== lesson.value.plan_version ||
      saved.value.source_record_version !== lesson.value.record_version),
);
const readonly = computed(
  () => lesson.value?.status !== "completed",
);
function setContent(value: ReportContent) {
  content.value = JSON.parse(JSON.stringify(value));
  baseline.value = JSON.stringify(content.value);
}
function newReport() {
  clearDraft(scope);
  recovery.value = null;
  void reportQuery();
  saved.value = undefined;
  pending.value = undefined;
  setContent({
    overview: "",
    student_performance: "",
    classroom_support: "",
    next_steps: "",
    activity_summaries: [],
    student_summaries: [],
    group_summaries: [],
    adjustment_summaries: [],
    recommendations: [],
    missing_information: [],
  });
}
async function run(work: () => Promise<void>) {
  if (busy.value) return;
  busy.value = true;
  error.value = "";
  try {
    await work();
  } catch (e) {
    error.value = (e as Error).message;
    if (
      e instanceof ApiError &&
      e.status >= 400 &&
      e.status < 500 &&
      ![408, 429].includes(e.status)
    ) {
      pending.value = undefined;
      persist();
    }
  } finally {
    busy.value = false;
  }
}
async function prepareReportPreview() {
  if (!dirty.value && !pending.value) return true;
  const choice = await askDraftChoice("报告");
  if (choice === "cancel") return false;
  if (choice === "save") {
    await save();
    return !dirty.value && !pending.value && !error.value;
  }
  pending.value = undefined;
  clearDraft(scope);
  if (saved.value) setContent(saved.value.content);
  else newReport();
  return true;
}
async function showGeneratedPreview() {
  if (!generatedPreview.value || !(await prepareReportPreview())) return;
  content.value = generatedPreview.value;
  generatedPreview.value = null;
  clearDraft(`report-preview:${id}`);
  editing.value = false;
}
async function load() {
  await run(async () => {
    loadingDraft = true;
    pending.value = undefined;
    const draft = readDraft<ReportDraft>(scope);
    const [data, people, summaries] = await Promise.all([
      lessonsApi.get(id),
      studentsApi.list(),
      reportsApi.list(id),
    ]);
    lesson.value = data;
    students.value = data.student_snapshots?.length
      ? data.student_snapshots
      : people.items;
    const requestedReportId = typeof route.query.report_id === "string"
      ? route.query.report_id
      : "";
    if (requestedReportId) {
      saved.value = await reportsApi.get(requestedReportId);
      setContent(saved.value.content);
    } else if (draft?.reportId) {
      const selected = summaries.find((r) => r.id === draft.reportId);
      if (selected) {
        saved.value = await reportsApi.get(selected.id);
        setContent(saved.value.content);
      } else newReport();
    } else if (!draft) {
      const fallback = summaries[0];
      if (fallback) {
        saved.value = await reportsApi.get(fallback.id);
        setContent(saved.value.content);
      } else newReport();
    } else newReport();
    loadingDraft = false;
    if (draft) {
      recovery.value = draft;
      if (
        draft.reportId === saved.value?.id &&
        draft.revision === saved.value?.revision
      )
        recoverDraft();
      else writeDraft(scope, draft);
    }
    generatedPreview.value = readDraft<ReportContent>(`report-preview:${id}`);
    if (generatedPreview.value && !recovery.value && !dirty.value) {
      content.value = generatedPreview.value;
      generatedPreview.value = null;
      clearDraft(`report-preview:${id}`);
    }
    editing.value = false;
    const plans = await classroomApi.plans(id);
    historyPlan.value = plans.length
      ? `已保留 ${plans.length} 个教案版本，当前为 v${data.plan_version}`
      : "";
  });
}
async function reload() {
  clearDraft(scope);
  recovery.value = null;
  await load();
}
async function save() {
  await run(async () => {
    if (saved.value)
      saved.value = await reportsApi.update(saved.value.id, {
        expected_revision: saved.value.revision,
        content: content.value!,
      });
    else {
      const fields = {
        expected_plan_version: lesson.value!.plan_version,
        expected_record_version: lesson.value!.record_version,
        content: content.value!,
      };
      const signature = JSON.stringify(fields);
      if (!pending.value)
        pending.value = {
          signature,
          body: {
            ...JSON.parse(signature),
            client_request_id: crypto.randomUUID(),
          },
        };
      persist();
      saved.value = await reportsApi.create(id, pending.value.body);
      pending.value = undefined;
    }
    setContent(saved.value.content);
    editing.value = false;
    clearDraft(scope);
    await reportQuery(saved.value.id);
    ElMessage.success("课堂报告已保存");
  });
}
async function reportAction(action: "confirm" | "reopen") {
  await run(async () => {
    saved.value = await reportsApi.action(saved.value!.id, {
      action,
      expected_revision: saved.value!.revision,
    });
    setContent(saved.value.content);
    ElMessage.success(
      action === "confirm" ? "报告已确认归档" : "报告已重新打开为草稿",
    );
  });
}
async function recordsChanged(version: number) {
  lesson.value!.record_version = Math.max(
    lesson.value!.record_version,
    version,
  );
}
onMounted(load);
</script>
<template>
  <div class="page-title">
    <div>
      <router-link to="/reports" class="back-link"
        >← 返回报告档案室</router-link
      >
      <span class="stage-tag stage-lavender">课后 · 报告</span>
      <h1>{{ lesson?.title || "课后回顾" }}</h1>
    </div>
    <ButtonGroup>
      <Button variant="ghost" :disabled="busy" @click="reload">{{
        dirty ? "放弃未保存修改并重新读取" : "重新读取"
      }}</Button>
      <router-link
        :to="`/lessons/${id}/classroom`"
        custom
        v-slot="{ navigate }"
      >
        <Button variant="secondary" @click="navigate">回到课堂</Button>
      </router-link>
    </ButtonGroup>
  </div>
  <p v-if="error" class="inline-error" role="alert">{{ error }}</p>
  <div v-if="recovery" class="preview-notice">
    本机留有未保存的报告内容。恢复后保存，会更新当前报告。
    <ButtonGroup>
      <Button size="sm" variant="ghost" :disabled="busy" @click="recoverDraft"
        >恢复为新草稿</Button
      >
      <Button size="sm" variant="quiet" :disabled="busy" @click="reload"
        >放弃本机草稿</Button
      >
    </ButtonGroup>
  </div>
  <template v-if="lesson && content">
    <p v-if="lesson.status !== 'completed'" class="subtle">
      本课尚未结束，可先查看和补充速记，结课后再保存报告。
    </p>
    <div class="report-stack">
      <section class="report-blueprint">
        <p class="eyebrow">课堂报告</p>
        <h2>{{ saved ? "已保存课堂报告" : "填写本课报告" }}</h2>
        <div class="report-meta">
          <span class="status-pill">{{
            saved?.status === "confirmed"
              ? "已确认归档"
              : saved?.authoring_mode === "agent"
                ? "智能生成草稿"
                : "教师填写草稿"
          }}</span
          >
        </div>

        
        <Button v-if="generatedPreview" variant="secondary" size="sm" @click="showGeneratedPreview">查看生成结果</Button>
        <ReportEditor v-if="editing" v-model="content" :lesson="lesson" :students="students"
          :disabled="readonly || busy || !!recovery || !!pending" />
        <div v-else class="report-content">
          <section><h3>本课目标与实际开展</h3><p>{{ content.overview || "暂无内容" }}</p></section>
          <section><h3>学生表现</h3><p>{{ content.student_performance || "暂无内容" }}</p></section>
          <section><h3>课堂支持与调整</h3><p>{{ content.classroom_support || "暂无内容" }}</p></section>
          <section><h3>下一课怎么教</h3><p>{{ content.next_steps || "暂无内容" }}</p></section>
        </div>
        <template v-if="saved">
          <details class="report-saved-statistics"><summary>本报告保存时的统计</summary>
          <StatisticsTable
            :rows="saved.statistics"
            :lesson="lesson"
            :students="students"
          />
          </details>
          <div class="report-actions">
            <Button :to="`/reports/${saved.id}/print`" variant="ghost" size="sm"
              >打印这份报告 <AppIcon name="arrow" :size="16" /></Button
            ><Button
              v-if="saved.status === 'confirmed'"
              :to="{ path: '/lessons', query: { from_report: saved.id } }"
              variant="secondary"
              size="sm"
              >依据这份报告开始下一课</Button
            >
          </div></template
        >
        <div class="report-actions">
          <Button v-if="!editing && !readonly" variant="secondary" :disabled="busy || !!recovery" @click="editing = true">编辑</Button>
          <Button
            v-if="!readonly && (editing || dirty)"
            variant="primary"
            :loading="busy"
            :disabled="
              !!recovery ||
              (!!saved && !dirty)
            "
            @click="save"
            >{{ saved?.status === "confirmed" ? "保存更正" : "保存报告草稿" }}</Button
          >
          <Button
            v-if="saved?.status === 'draft'"
            variant="secondary"
            :disabled="busy || dirty"
            @click="reportAction('confirm')"
            >确认并归档</Button
          >
        </div>
        <p v-if="dirty" class="draft-label">有尚未保存的报告内容</p>
      </section>
      <div class="report-records">
        <RecordNotebook
          ref="notebook"
          :lesson="lesson"
          :students="students"
          report-mode
          @saved="recordsChanged"
          @dirty="noteDirty = $event"
        />
      </div>
      <hr class="report-divider" aria-hidden="true" />

    </div>
  </template>
  <p v-else-if="!error" class="subtle">正在读取课堂回顾…</p>
</template>

<style scoped>
.report-stack { max-width: 1080px; margin: 0 auto; display: flex; flex-direction: column; gap: 24px; }
.report-divider { width: 100%; height: 0; margin: -12px 0; border: 0; border-top: 1px solid #e6e8e8; }
.report-records, .report-blueprint, .report-stack :deep(> .agent-panel) { min-width: 0; border: 1px solid #e6e8e8; border-radius: 20px; padding: clamp(22px, 3vw, 36px); }
.report-records { background: #f3f4f3; border-color: #e6e8e8; }
.report-records :deep(.notes-panel) { padding: 0; border: 0; background: transparent; box-shadow: none; }
.report-blueprint { background: #f3f4f3; }
.report-stack :deep(> .agent-panel) { margin: 0; background: #f3f4f3; border-color: #e6e8e8; }
.report-tools { display: flex; flex-wrap: wrap; gap: 10px; margin-top: 24px; }
.report-tool { min-width: 0; }
.report-tool[open] { width: 100%; }
.report-tool summary { display: inline-flex; align-items: center; gap: 8px; padding: 9px 14px; border: 1px solid #e6e8e8; border-radius: 10px; background: #ffffff; color: #304b63; cursor: pointer; font-size: 14px; }
.report-tool summary::after { content: '⌄'; font-size: 16px; }
.report-tool[open] summary::after { content: '⌃'; }
.report-tool-body { margin-top: 12px; padding: 20px; border-radius: 12px; background: rgba(255, 255, 255, .7); }
.report-saved-statistics { margin: 18px 0; }
.report-saved-statistics summary { cursor: pointer; color: #304b63; font-weight: 600; }
.report-content section { margin-top: 24px; }
.report-content h3 { margin: 0 0 8px; color: #304b63; font-size: 16px; }
.report-content p { margin: 0; line-height: 1.8; white-space: pre-wrap; }
</style>
