<script setup lang="ts">
import { computed, nextTick, onMounted, ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import RecordNotebook from "../records/RecordNotebook.vue";
import { useUnsavedChanges } from "../../app/useUnsavedChanges";
import PresentationPanel from "./PresentationPanel.vue";
import FocusTask from "./FocusTask.vue";
import AdjustmentPanel from "./AdjustmentPanel.vue";
import { useClassroom } from "./useClassroom";
import ProjectorDialog from "./ProjectorDialog.vue";
import { useClassroomShortcuts } from "./useShortcuts";
import { pendingCounts } from "../records/pendingCounts";
import { useLessonTimer } from "./useLessonTimer";
import Button from "../../components/Button.vue";
import { classroomApi } from "../../api/services/classroom";

const id = String(useRoute().params.id);
const router = useRouter();
const noteDirty = ref(false);
const notebook = ref<InstanceType<typeof RecordNotebook> | null>(null);
const projectorOpen = ref(false);
const helpVisible = ref(false);
async function openAdjustment() {
  try { await classroomApi.adjustmentClick(id); }
  catch (cause) { console.error("无法记录调整次数", cause); }
}
const toolTab = ref<"notes" | "slides" | "adjust">("notes");
const toolTabs = [
  { id: "notes", label: "课堂速记" },
  { id: "slides", label: "PPT 课件" },
  { id: "adjust", label: "智能调整" },
] as const;
function switchTool(tab: typeof toolTabs[number]["id"]) {
  toolTab.value = tab;
  if (tab === "adjust") void openAdjustment();
}
useUnsavedChanges(noteDirty, async () => notebook.value ? notebook.value.handleExit() : false);
const {
  lesson,
  students,
  mode,
  loading,
  busy,
  error,
  sequence,
  index,
  current,
  currentState,
  load,
  begin,
  move,
  activate,
  selectTask,
  selectAdjustmentStep,
  completeTask,
  toggleSplit,
  showHint,
  refreshDisplay,
  restorePractice,
  finish,
  skipTask,
} = useClassroom(id);
const timer = useLessonTimer(id, {
  inProgress: computed(() => lesson.value?.status === "in_progress"),
  plannedMin: computed(() => lesson.value?.planned_duration_min ?? 0),
  currentActivity: computed(() => current.value?.activity),
});
const numerals = ["一", "二", "三", "四", "五", "六", "七", "八", "九", "十"];
function numberLabel(index: number) { return numerals[index] || String(index + 1); }
async function openTask(taskId: string) {
  await selectTask(taskId);
  mode.value = "focus";
}
async function endClass() {
  if (noteDirty.value && (!notebook.value || !await notebook.value.handleExit())) return;
  await nextTick();
  if (await finish()) await router.push(`/lessons/${id}/review`);
}

const shortcutEnabled = computed(
  () =>
    mode.value === "focus" &&
    lesson.value?.status === "in_progress" &&
    !loading.value,
);
useClassroomShortcuts(shortcutEnabled, {
  prev: () => move(-1),
  next: () => move(1),
  toggleTask: () => {
    const st = currentState.value;
    if (st === "pending") void activate();
    else if (st === "active") void completeTask();
    else void move(1);
  },
  quickCount: (key) => {
    if (toolTab.value === "notes" && notebook.value?.isRecordingCounts()) pendingCounts.value[key] += 1;
  },
  toggleSplit: () => {
    if (!current.value) return;
    const split =
      lesson.value?.execution.split_task_ids?.includes(current.value.task.id) ??
      false;
    void toggleSplit(current.value.task.id, !split);
  },
  help: () => {
    helpVisible.value = true;
  },
});
onMounted(load);
</script>
<template>
  <div class="classroom-page">
    <header class="header">
      <div class="header-left">
        <router-link to="/classroom" class="mark" aria-label="返回课堂教案"><svg viewBox="0 0 24 24"><path d="M4 5.5c3-1.3 5.3-.9 8 1v12c-2.7-1.9-5-2.3-8-1zM20 5.5c-3-1.3-5.3-.9-8 1v12c2.7-1.9 5-2.3 8-1z"/></svg></router-link>
        <span>特教课堂</span><span class="divider"></span><span class="path">课堂教学　/　<strong>{{ lesson?.title }}</strong></span>
      </div>
      <div class="header-actions">
        <button v-if="lesson?.plan && lesson.status === 'in_progress'" class="button" @click="mode = mode === 'outline' ? 'focus' : 'outline'">{{ mode === 'outline' ? '返回课堂' : '回顾全课大纲' }}</button>
        <router-link v-if="lesson" class="button" :to="`/lessons/${id}/print`">打印教案</router-link>
        <button v-if="lesson?.status === 'in_progress'" class="button" :disabled="busy" @click="endClass">结束课堂</button>
      </div>
    </header>
    <p v-if="error" role="alert" class="inline-error">{{ error }}</p>
    <p v-if="loading" class="page-message">正在读取课堂…</p>
    <div v-else-if="!lesson?.plan" class="page-message"><h2>这堂课还没有保存教案</h2><router-link :to="`/lessons/${id}/prepare`">去完成备课</router-link></div>
    <div v-else class="layout">
      <aside class="sidebar">
        <h2>本节课</h2>
        <nav aria-label="课堂活动与任务">
          <div v-for="(activity, activityIndex) in lesson.plan.activities" :key="activity.id" class="activity">
            <button type="button" class="nav-activity" :disabled="busy || lesson.status !== 'in_progress'" @click="openTask(activity.tasks[0].id)">
              <span class="navigation-label">活动{{ numberLabel(activityIndex) }}</span>
              <span class="navigation-title">{{ activity.title }}</span>
            </button>
            <button v-for="(task, taskIndex) in activity.tasks" :key="task.id" type="button" class="nav-task"
              :class="{ active: current?.task.id === task.id }" :disabled="busy || lesson.status !== 'in_progress'"
              :aria-current="current?.task.id === task.id ? 'true' : undefined" @click="openTask(task.id)">
              <span class="navigation-label">任务{{ numberLabel(taskIndex) }}</span>
              <span class="navigation-title">{{ task.title }}</span>
            </button>
          </div>
        </nav>
      </aside>
      <main class="main">
        <div v-if="lesson.status === 'in_progress'" class="timer" aria-label="课堂计时">
          <span>已用 {{ timer.elapsedText.value }} / 计划 {{ lesson.planned_duration_min }} 分钟</span>
          <div class="timer-track" aria-hidden="true"><div class="timer-fill" :style="{ width: `${Math.round(timer.elapsedPct.value * 100)}%` }"></div></div>
          <span v-if="current?.activity">{{ current.activity.title }} · {{ timer.activityOver.value ? '已超时' : `剩余 ${timer.activityRemainText.value}` }}</span>
        </div>
        <FocusTask v-if="current" v-show="mode === 'focus'" v-bind="current" :plan="lesson.plan" :index="index" :total="sequence.length"
          :status="currentState" :busy="busy || lesson.status !== 'in_progress'"
          :split="lesson.execution.split_task_ids?.includes(current.task.id) || false"
          :adjustments="lesson.execution.display_adjustments || []" :adjustment-step-id="lesson.execution.display_step_id || current.step.id"
          :hint-index="lesson.execution.display_hint_index || 0" @hint="showHint" @split="toggleSplit(current.task.id, $event)"
          @previous="move(-1)" @next="move(1)" @activate="activate" @complete="completeTask" @skip="skipTask" />
        <div v-show="mode === 'outline'" class="main-inner">
          <div class="outline-head"><h1>全课大纲</h1><button v-if="lesson.status === 'in_progress'" class="button" @click="mode = 'focus'">返回课堂</button></div>
          <div class="outline-list">
            <section v-for="(activity, activityIndex) in lesson.plan.activities" :key="activity.id" class="outline-activity">
              <h2>活动{{ numberLabel(activityIndex) }}　{{ activity.title }}</h2>
              <button v-for="(task, taskIndex) in activity.tasks" :key="task.id" class="outline-task" :disabled="busy || lesson.status !== 'in_progress'" @click="openTask(task.id)">任务{{ numberLabel(taskIndex) }}　{{ task.title }}</button>
            </section>
          </div>
          <div class="outline-actions">
            <Button v-if="['draft', 'ready'].includes(lesson.status)" variant="primary" :loading="busy" :disabled="!sequence.length" @click="begin">{{ lesson.status === 'draft' ? '确认教案并开课' : '开始课堂' }}</Button>
            <Button v-if="lesson.status === 'completed'" :to="`/lessons/${id}/report`" variant="primary">查看课堂报告</Button>
            <Button v-if="['draft', 'ready'].includes(lesson.status)" :to="`/lessons/${id}/prepare`" variant="secondary">返回调整教案</Button>
          </div>
        </div>
      </main>
      <aside class="tools">
        <div class="tool-tabs" role="tablist">
          <button v-for="tab in toolTabs" :key="tab.id" type="button" role="tab" class="tab" :aria-selected="toolTab === tab.id" :class="{ active: toolTab === tab.id }" @click="switchTool(tab.id)">{{ tab.label }}</button>
        </div>
        <div v-if="current" class="tool-panel">
          <div v-show="toolTab === 'notes'"><RecordNotebook ref="notebook" classroom-mode :lesson="lesson" :students="students" :activity-id="current.activity.id" :task-id="current.task.id" @saved="lesson.record_version = Math.max(lesson.record_version, $event)" @dirty="noteDirty = $event" /></div>
          <div v-show="toolTab === 'slides'"><PresentationPanel :lesson-id="id" /><button class="button projector-button" @click="projectorOpen = true">投屏大屏</button></div>
          <div v-show="toolTab === 'adjust'"><AdjustmentPanel :lesson="lesson" :current-task-id="current.task.id" :current-step-id="lesson.execution.display_step_id || (current.task.steps.length === 1 ? current.step.id : undefined)" :disabled="busy" @select-step="selectAdjustmentStep" @adopted="load()" @used="refreshDisplay" @restore-practice="restorePractice" /></div>
        </div>
      </aside>
    </div>
    <ProjectorDialog v-model="projectorOpen" :lesson-id="id" :default-duration-min="current?.activity.duration_min ?? lesson?.planned_duration_min ?? 25" />
    <el-dialog v-model="helpVisible" title="课堂快捷键" width="420px">
      <table><tr><td>← / →</td><td>切换教学内容</td></tr><tr><td>Enter</td><td>开始或结束任务</td></tr><tr><td>1 / 2 / 3</td><td>记录完成情况</td></tr><tr><td>S</td><td>逐步查看</td></tr></table>
    </el-dialog>
  </div>
</template>

<style>
@scope (.classroom-page) {

:scope{font:16px/1.5 "Microsoft YaHei",system-ui,sans-serif;color:#25282b;background:#f3f4f3;--ink:#25282b;--muted:#626b72;--line:#e1e4e5;--main:#304b63;--pale:#e9edef}*{box-sizing:border-box}body{margin:0}button,textarea,select,input{font:inherit;color:inherit}button{cursor:pointer}button:focus-visible,textarea:focus-visible,input:focus-visible,select:focus-visible{outline:2px solid var(--main);outline-offset:2px}svg{width:16px;height:16px;fill:none;stroke:currentColor;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round;flex:none}.header{height:72px;background:#fff;border-bottom:1px solid var(--line);padding:0 32px;display:flex;align-items:center;justify-content:space-between;gap:16px}.header-left,.header-actions,.row,.button,.actions{display:flex;align-items:center;gap:8px}.header-left{gap:16px;font-weight:700}.mark{width:32px;height:32px;border:1px solid var(--main);border-radius:8px;color:var(--main);display:grid;place-items:center}.divider{height:24px;border-left:1px solid var(--line)}.path{font-weight:400;color:var(--muted)}.path strong{color:var(--ink);font-weight:600}.button{justify-content:center;min-height:40px;padding:8px 16px;background:white;border:1px solid #d9dddf;border-radius:8px;font-weight:600;white-space:nowrap}.button:hover{background:#f3f4f3}.button.primary{background:var(--main);border-color:var(--main);color:white}.button:disabled{opacity:.45;cursor:default}.layout{display:grid;grid-template-columns:216px minmax(0,1fr) 392px;min-height:calc(100vh - 72px)}.sidebar{background:#fafafa;border-right:1px solid var(--line);padding:24px 16px}.sidebar h2{margin:0 0 16px 8px;font-size:18px;line-height:24px}.activity{margin:0 0 16px}.nav-activity,.nav-task{width:100%;border:0;text-align:left;border-radius:8px;background:transparent;padding:8px;line-height:24px}.nav-activity{font-weight:700}.nav-task{padding-left:24px;color:var(--muted)}.nav-activity:hover,.nav-task:hover{background:#f0f1f1}.nav-task.active{background:#e9edef;color:var(--main);font-weight:700}.main{background:#fff;padding:32px 40px 64px;min-width:0}.main-inner{max-width:840px;margin:0 auto}.overview{display:flex;gap:8px;align-items:center;color:var(--muted);margin-bottom:24px}.overview strong{color:var(--ink)}.activity-title{font-size:18px;line-height:32px;color:var(--main);margin:0 0 8px}.title-line{display:flex;align-items:center;justify-content:space-between;gap:16px;padding-bottom:24px;border-bottom:1px solid var(--line)}h1{font-size:28px;line-height:40px;margin:0}.status{color:var(--main);background:#edf0f1;border-radius:8px;padding:8px}.info-section{padding:24px 0;border-bottom:1px solid var(--line)}.info-section h2,.steps-section h2{font-size:18px;line-height:32px;margin:0 0 8px}.info-section p,.step p{margin:0;line-height:32px}.two-info{display:grid;grid-template-columns:1fr 1fr;gap:32px}.steps-section{padding-top:24px}.steps-heading{display:flex;align-items:center;justify-content:space-between;gap:16px}.split{display:flex;align-items:center;gap:8px;color:var(--muted)}.split input{accent-color:var(--main);width:16px;height:16px}.steps{list-style:none;margin:0;padding:0}.step{display:grid;grid-template-columns:32px minmax(0,1fr);gap:16px;padding:24px 0;border-bottom:1px solid var(--line)}.number{width:32px;height:32px;border-radius:8px;background:#eceeee;text-align:center;line-height:32px;font-weight:700;color:var(--main)}.detail{margin-top:8px!important;color:var(--muted)}.footer{display:flex;align-items:center;justify-content:space-between;gap:16px;padding-top:24px;flex-wrap:wrap}.actions{flex-wrap:wrap}.tools{border-left:1px solid var(--line);background:#fafafa;min-width:0}.tool-tabs{display:flex;gap:8px;padding:0 16px;border-bottom:1px solid var(--line);overflow-x:auto}.tab{background:transparent;border:0;border-bottom:2px solid transparent;padding:16px 8px;color:var(--muted);white-space:nowrap;font-weight:600}.tab.active{border-bottom-color:var(--main);color:var(--main)}.tool-panel{padding:24px;max-height:calc(100vh - 128px);overflow:auto}.tool-panel h2{font-size:18px;line-height:32px;margin:0 0 16px}.tool-panel h3{font-size:16px;margin:24px 0 16px}.modes{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:24px}.mode{background:transparent;border:1px solid #d9dddf;border-radius:8px;padding:8px}.mode.active{background:#e9edef;border-color:#c1c7cb;color:var(--main);font-weight:700}label{display:block;font-weight:600;margin:16px 0 8px}textarea,select,input[type=text],input[type=number],input[type=file]{width:100%;border:1px solid #d7dbdd;border-radius:8px;background:white;padding:8px;min-height:40px}textarea{min-height:128px;resize:vertical;line-height:24px;padding:16px}textarea::placeholder{color:#7b8287}.count-grid{display:grid;grid-template-columns:1fr 1fr;gap:8px 16px}.count-grid label{margin:0}.count-grid input{margin-top:8px}.counter-actions{display:flex;flex-wrap:wrap;gap:8px}.small-button{border:1px solid #d9dddf;background:#fff;border-radius:8px;padding:8px}.tool-footer{margin-top:16px;display:flex;justify-content:flex-end;gap:8px}.history{border-top:1px solid var(--line);margin-top:32px;padding-top:8px}.muted{color:var(--muted)}.chat{display:flex;flex-direction:column;min-height:320px}.chat-empty{display:grid;place-items:center;flex:1;color:var(--muted)}.chat textarea{min-height:104px}.sent{white-space:pre-wrap;background:#edf0f1;padding:16px;border-radius:8px}.hidden{display:none!important}.toast{position:fixed;bottom:24px;left:50%;transform:translateX(-50%);background:#25282b;color:#fff;padding:8px 16px;border-radius:8px;box-shadow:0 8px 24px #0002}::selection{background:#dce4e8}@media(max-width:1200px){.layout{grid-template-columns:200px minmax(0,1fr)}.tools{grid-column:2;border-left:0;border-top:1px solid var(--line)}.tool-panel{max-height:none}.main{padding:32px}}@media(max-width:700px){.header{padding:16px;height:auto}.path,.divider,.header-actions{display:none}.layout{display:block}.sidebar{border-right:0;border-bottom:1px solid var(--line);padding:16px}.activity{margin-bottom:8px}.main{padding:24px}.two-info{grid-template-columns:1fr;gap:24px}.tools{border-top:1px solid var(--line)}.title-line{align-items:flex-start}h1{font-size:24px;line-height:32px}}

.sidebar nav{position:relative;margin-left:8px;padding-left:16px;border-left:1px solid #a9b1b6}
.sidebar .activity{position:relative;margin-bottom:8px}
.sidebar .nav-activity,.sidebar .nav-task{position:relative;font-size:14px;line-height:24px;padding:8px;white-space:normal}
.sidebar .nav-activity::before,.sidebar .nav-task::before{content:"";position:absolute;top:20px;height:1px;background:#a9b1b6}
.sidebar .nav-activity::before{left:-16px;width:16px}
.sidebar .nav-activity::after{content:"";position:absolute;left:-19px;top:17px;width:7px;height:7px;border-radius:50%;background:#a9b1b6}
.sidebar .nav-task{margin-left:16px;width:calc(100% - 16px)}
.sidebar .nav-task::before{left:-32px;width:32px}
.two-info{grid-template-columns:1fr;gap:0}
.two-info>div+div{border-top:1px solid var(--line);margin-top:24px;padding-top:24px}

.activity-title{text-align:center;font-size:24px;line-height:40px;margin:0 0 24px;color:#25282b}
.title-line{justify-content:space-between;align-items:flex-end}
.task-heading{display:flex;flex-direction:column;gap:8px}
.task-label{font-size:16px;font-weight:600;color:#626b72}
.sidebar nav{border-left:1px solid #c1c7cb;padding-left:16px}
.sidebar .activity{margin-bottom:16px}
.sidebar .nav-activity::before,.sidebar .nav-task::before{background:#c1c7cb}
.sidebar .nav-activity::after{background:#fff;border:1px solid #8c989e;width:7px;height:7px;left:-20px;top:16px}
.sidebar .nav-task{margin-left:16px;width:calc(100% - 16px);padding-left:8px}
.sidebar .nav-task::before{left:-32px;width:24px}
details.info-section{padding:0}
details.info-section summary{cursor:pointer;list-style:none;display:flex;align-items:center;justify-content:space-between;padding:24px 0;font-size:18px;font-weight:700;line-height:32px}
details.info-section summary::-webkit-details-marker{display:none}
details.info-section summary::after{content:"";width:8px;height:8px;border-right:2px solid #626b72;border-bottom:2px solid #626b72;transform:rotate(45deg);margin-right:8px;margin-top:-8px}
details.info-section[open] summary::after{transform:rotate(225deg);margin-top:8px}
details.info-section p{padding:0 0 24px}

/* 颜色和字体沿用现有课堂页，层级线与文字各自对齐。 */
:scope{font-family:"Source Han Sans SC","PingFang SC","Microsoft YaHei",system-ui,sans-serif;color:#42474b;background:#f8f8f4;--ink:#42474b;--muted:#626b72;--line:#e6e8e8;--main:#304b63;--pale:#e6e8e8}
.header{background:#f8f8f4;border-color:#e6e8e8}
.sidebar{background:#f8f8f4;border-color:#e6e8e8}
.sidebar nav{border:0;padding:0;margin:0 0 0 8px;position:relative}
.sidebar nav::before{content:"";position:absolute;left:0;top:20px;bottom:20px;width:1px;background:#c1c7cb}
.sidebar .activity{position:relative;margin:0 0 16px;padding:0}
.sidebar .nav-activity,.sidebar .nav-task{display:block;position:relative;font-size:14px;line-height:24px;min-height:40px;text-align:left}
.sidebar .nav-activity{margin:0 0 0 16px;width:calc(100% - 16px);padding:8px;font-weight:700}
.sidebar .nav-task{margin:0 0 0 32px;width:calc(100% - 32px);padding:8px;font-weight:400}
.sidebar .nav-activity::before{content:"";position:absolute;left:-16px;top:20px;width:12px;height:1px;background:#c1c7cb}
.sidebar .nav-activity::after{content:"";position:absolute;left:-19px;top:17px;width:7px;height:7px;border:1px solid #8c989e;border-radius:50%;background:#f8f8f4}
.sidebar .nav-task::before{content:"";position:absolute;left:-32px;top:20px;width:28px;height:1px;background:#c1c7cb}
.sidebar .nav-task.active{background:#e6e8e8;color:#304b63;font-weight:700}
.sidebar .nav-activity:hover,.sidebar .nav-task:hover{background:#f3f4f3}
.main{background:#f8f8f4}
.main-inner{background:#f3f4f3;border:1px solid #e6e8e8;border-radius:16px;padding:32px}
.activity-title{font-family:"Source Han Serif SC","Noto Serif SC","Songti SC","SimSun",serif;color:#42474b}
.title-line,.info-section,.step{border-color:#e0e3e3}
.number,.status,.sent{background:#e6e8e8;color:#304b63}
.tools{background:#f3f4f3;border-color:#e6e8e8}
.tool-tabs{background:#f8f8f4;border-color:#e6e8e8}
.mode.active{background:#e6e8e8;color:#304b63;border-color:#c1c7cb}
.button.primary{background:#304b63;border-color:#304b63}
.button.primary:hover{background:#304b63}
@media(max-width:700px){.main-inner{padding:24px}}

.timer{display:flex;align-items:center;gap:16px;padding:16px 24px;background:#fff;border-bottom:1px solid #e6e8e8;color:#626b72}
.timer-track{height:8px;flex:1;min-width:80px;background:#e6e8e8;border-radius:8px;overflow:hidden}
.timer-fill{height:100%;width:0;background:#304b63;border-radius:8px}
.outline-list{list-style:none;margin:0;padding:0}.outline-activity{padding:24px 0;border-bottom:1px solid #e0e3e3}.outline-activity h2{font-size:18px;line-height:32px;margin:0 0 8px}.outline-task{display:block;width:100%;text-align:left;background:transparent;border:0;border-radius:8px;padding:8px;color:#304b63}.outline-task:hover{background:#e6e8e8}.outline-head{display:flex;align-items:center;justify-content:space-between;gap:16px;border-bottom:1px solid #e0e3e3;padding-bottom:24px}.adjustment-actions{display:grid;gap:8px}.adjustment-actions .button{justify-content:flex-start;white-space:normal;text-align:left}
@media(max-width:700px){.timer{flex-wrap:wrap}.timer-track{order:3;flex-basis:100%}.outline-head{align-items:flex-start}}
@media(max-width:700px){.header-actions{display:flex}.header-actions [data-preview]{display:none}}
.main>.timer{max-width:840px;margin:0 auto 24px;border:1px solid #e6e8e8;border-radius:12px;padding:16px;background:#fff}
.adjust-chat{border-top:1px solid #e6e8e8;margin-top:24px;padding-top:8px}
.adjust-chat textarea{min-height:104px}
.chat-message{background:#e6e8e8;padding:16px;border-radius:8px;white-space:pre-wrap;overflow-wrap:anywhere}

}

body:has(.classroom-page)::after { display: none; }
.classroom-page h1, .classroom-page h2, .classroom-page h3 { font-family: inherit; color: inherit; font-weight: bold; letter-spacing: normal; }
.classroom-page h1 { font-size: 28px; line-height: 40px; margin: 0; }
.classroom-page .activity-title { font-family: "Source Han Serif SC", "Noto Serif SC", "Songti SC", "SimSun", serif; font-size: 24px; line-height: 40px; margin: 0 0 24px; color: #42474b; }
.classroom-page section { background: transparent; border: 0; border-radius: 0; box-shadow: none; padding: 0; margin: 0; }
.classroom-page section.info-section { padding: 24px 0; border-bottom: 1px solid #e0e3e3; }
.classroom-page section.steps-section { padding-top: 24px; }
.classroom-page .info-section h2, .classroom-page .steps-section h2 { font-size: 18px; line-height: 32px; margin: 0 0 8px; }
.classroom-page .info-section p, .classroom-page .step p { margin: 0; line-height: 32px; }
.classroom-page .title-line { border-bottom: 1px solid #e0e3e3; }
.classroom-page .step { border-bottom: 1px solid #e0e3e3; }
.classroom-page { font-synthesis: auto; font-variant-numeric: normal; min-height: 100vh; font: 16px/1.5 "Source Han Sans SC", "PingFang SC", "Microsoft YaHei", system-ui, sans-serif; color: #42474b; background: #f8f8f4; }
.classroom-page .layout { grid-template-columns: 272px minmax(0, 1fr) 392px; }
.classroom-page .sidebar { padding: 24px 16px; }
.classroom-page .sidebar h2 { margin: 0 0 24px 8px; font-size: 18px; }
.classroom-page .sidebar nav { margin: 0; padding: 0; border: 0; }
.classroom-page .sidebar nav::before,
.classroom-page .sidebar .nav-activity::before,
.classroom-page .sidebar .nav-activity::after,
.classroom-page .sidebar .nav-task::before { content: none; }
.classroom-page .sidebar .activity { margin: 0; padding: 0 0 16px; }
.classroom-page .sidebar .activity + .activity { padding-top: 16px; border-top: 1px solid #e6e8e8; }
.classroom-page .sidebar .nav-activity,
.classroom-page .sidebar .nav-task { display: grid; grid-template-columns: 56px minmax(0, 1fr); align-items: start; gap: 8px; width: 100%; min-height: 40px; margin: 0; padding: 8px; font-size: 14px; line-height: 24px; border-radius: 8px; text-align: left; }
.classroom-page .sidebar .nav-activity { color: #42474b; font-weight: 700; }
.classroom-page .sidebar .nav-task { margin-top: 8px; padding-left: 16px; color: #626b72; font-weight: 400; }
.classroom-page .sidebar .navigation-label { white-space: nowrap; }
.classroom-page .sidebar .navigation-title { overflow-wrap: anywhere; }
.classroom-page .sidebar .nav-task.active { background: #e6e8e8; color: #304b63; font-weight: 700; }
.classroom-page .sidebar .nav-activity:hover,
.classroom-page .sidebar .nav-task:hover { background: #e9edef; }
@media (max-width: 1200px) { .classroom-page .layout { grid-template-columns: 240px minmax(0, 1fr); } }
@media (max-width: 700px) { .classroom-page .layout { display: block; } }
.classroom-page .button { text-decoration: none; }
.classroom-page .page-message { padding: 32px; }
.classroom-page .outline-actions { display: flex; gap: 8px; margin-top: 24px; }
.classroom-page .outline-list section.outline-activity { display: block; padding: 24px 0; margin: 0; border: 0; border-bottom: 1px solid #e0e3e3; }
.classroom-page .outline-list .outline-activity h2 { margin: 0 0 8px; font-size: 18px; line-height: 32px; overflow-wrap: anywhere; }
.classroom-page .outline-list .outline-task { display: block; width: 100%; margin: 0; padding: 8px; text-align: left; white-space: normal; overflow-wrap: anywhere; }
.classroom-page .projector-button { margin-top: 16px; }
.classroom-page .tools .notes-panel, .classroom-page .tools .presentation-panel, .classroom-page .tools .agent-panel { background: transparent; padding: 0; margin: 0; border: 0; box-shadow: none; }
.classroom-page .tools .section-heading { display: block; margin: 0; }
.classroom-page .tools .section-heading > svg, .classroom-page .tools .section-heading .eyebrow, .classroom-page .tools .record-composer > .subtle { display: none; }
.classroom-page .tools .segmented-control { display: flex; gap: 8px; flex-wrap: wrap; margin-bottom: 24px; padding: 0; background: transparent; }
.classroom-page .tools .segmented-control button { background: transparent; border: 1px solid #d9dddf; border-radius: 8px; padding: 8px; color: #42474b; }
.classroom-page .tools .segmented-control button.active { background: #e6e8e8; border-color: #c1c7cb; color: #304b63; font-weight: 700; }
.classroom-page .tools .segmented-control svg { display: none; }
.classroom-page .tools .el-select, .classroom-page .tools .el-input, .classroom-page .tools .el-textarea { width: 100%; }
.classroom-page .tools .record-history { border-top: 1px solid #e6e8e8; margin-top: 32px; padding-top: 16px; }
.classroom-page .tools .adjust-actions { display: grid; gap: 8px; }
.classroom-page .tools .adjust-actions .btn { justify-content: flex-start; text-align: left; white-space: normal; }
.classroom-page .tools .observed-at-field .subtle, .classroom-page .tools .draft-label { display: none; }
.classroom-page .tools .observed-at-field label > input { display: block; width: 100%; min-height: 40px; margin-top: 8px; padding: 8px; border: 1px solid #d7dbdd; border-radius: 8px; background: white; }
.classroom-page .tools .note-composer, .classroom-page .tools .observation-form { display: block; }
.classroom-page .tools .note-composer > label, .classroom-page .tools .observation-form label { display: block; margin: 16px 0 8px; }
.classroom-page .tools .el-textarea__inner { min-height: 128px !important; padding: 16px; line-height: 24px; }
.classroom-page .tools .note-composer > .btn, .classroom-page .tools .observation-form .button-group { margin-top: 16px; }
.classroom-page .tools .counts-fields { display: grid; grid-template-columns: 1fr 1fr; gap: 8px 16px; }
.classroom-page .tools .counts-fields label { margin: 0; }
.classroom-page .tools .counts-fields .el-input-number { width: 100%; margin-top: 8px; }
.classroom-page .tools .counts-fields input { margin-top: 8px; }

</style>
