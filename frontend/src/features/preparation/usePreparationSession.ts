import { computed, onScopeDispose, ref, watch, type Ref } from "vue";
import { clearDraft, readDraft, tryClearDraft, tryWriteDraft, writeDraft } from "../../app/drafts";
import { ApiError } from "../../api/client";
import type { JobParams } from "../../api/services/jobs";
import { preparationApi, type PreparationBrief, type PreparationDomain, type PreparationInputs,
  type PreparationInteractionInput, type PreparationSession } from "../../api/services/preparation";
import { nodePrepareInfo } from "../knowledge-graph/nodeMethodMap";

export type PreparationStage = "choose" | "existing" | "agent" | "agent-details" | "agent-chat" | "agent-brief" | "manual" | "preview";
type Preferences = { request: string; areas?: string[]; textbook?: string; methods: string[]; supports: string[] };
type Options = {
  id: string;
  stage: Ref<PreparationStage>;
  areas: Ref<string[]>;
  teacherRequest: Ref<string>;
  courseGoals: Ref<string>;
  arrangement: Ref<string>;
  requirements: Ref<string>;
  methods: Ref<string[]>;
  supports: Ref<string[]>;
  textbook: Ref<string>;
  preferences: Preferences | null;
  qMethod: unknown;
  qNode: unknown;
  bindPreparationSession: (id: string | null) => Promise<void>;
  start: (params: JobParams) => Promise<void>;
};

export function usePreparationSession(options: Options) {
const { id, stage, areas, teacherRequest, courseGoals, arrangement, requirements, methods, supports, textbook, preferences,
  qMethod, qNode, bindPreparationSession, start } = options;
const preparation = ref<PreparationSession | null>(null);
const preparationBusy = ref(false);
const preparationError = ref("");
const pendingSubmission = ref<PreparationInteractionInput | null>(null);
const chatText = ref("");
const openingErrorCode = ref("");
const failedArea = ref<string | null>(null);
let legacyPreferences = preferences;
const inputDraftConflict = ref(false);
let restoringPreparation = false;
const briefDraft = ref<PreparationBrief | null>(null);
const briefDraftConflict = ref(false);
let restoringBrief = false;
let preparationPoll: ReturnType<typeof setTimeout> | undefined;
let selectionRevision = 0;
const preparationPending = computed(() => preparation.value?.interactions.some((item) => item.status === "pending") || false);
const preparationLocked = computed(() => preparationBusy.value || preparationPending.value);
const currentInputs = computed<PreparationInputs>(() => ({
  description: teacherRequest.value, goals: courseGoals.value, arrangement: arrangement.value, requirements: requirements.value,
  methods: [...methods.value], supports: [...supports.value], textbook: textbook.value,
}));
const inputsDirty = computed(() => !!preparation.value &&
  JSON.stringify(currentInputs.value) !== JSON.stringify(preparation.value.inputs));
const briefDirty = computed(() => !!briefDraft.value && !!preparation.value?.brief &&
  JSON.stringify(briefDraft.value) !== JSON.stringify(preparation.value.brief));
const briefConfirmed = computed(() => !!preparation.value?.confirmed_revision &&
  preparation.value.confirmed_revision === preparation.value.brief_revision);
const hasPreparationDraft = computed(() => inputsDirty.value || inputDraftConflict.value ||
  briefDirty.value || briefDraftConflict.value || !!chatText.value.trim());
watch(chatText, (value) => {
  if (!preparation.value || restoringPreparation) return;
  const key = `preparation-chat:${preparation.value.id}`;
  if (value) writeDraft(key, value); else clearDraft(key);
}, { flush: "sync" });
type InputDraft = { base: PreparationInputs; inputs: PreparationInputs };
type BriefDraft = { base: PreparationBrief; brief: PreparationBrief };
watch([teacherRequest, courseGoals, arrangement, requirements, methods, supports, textbook], () => {
  if (!preparation.value || restoringPreparation) return;
  const key = `preparation-inputs:${preparation.value.id}`;
  if (inputsDirty.value) writeDraft(key, { base: preparation.value.inputs, inputs: currentInputs.value });
  else clearDraft(key);
}, { deep: true, flush: "sync" });
watch(briefDraft, () => {
  if (!preparation.value?.brief || !briefDraft.value || restoringBrief || briefDraftConflict.value) return;
  const key = `preparation-brief:${preparation.value.id}`;
  if (briefDirty.value) writeDraft(key, { base: preparation.value.brief, brief: briefDraft.value });
  else clearDraft(key);
}, { deep: true, flush: "sync" });
function loadBrief(session: PreparationSession) {
  const confirmed = session.confirmed_revision === session.brief_revision && !!session.confirmed_revision;
  const local = confirmed ? null : readDraft<BriefDraft>(`preparation-brief:${session.id}`);
  const saved = local ?? (!confirmed && session.draft?.brief && session.brief
    ? { base: session.brief, brief: session.draft.brief } : null);
  briefDraftConflict.value = !!saved && JSON.stringify(saved.base) !== JSON.stringify(session.brief);
  restoringBrief = true;
  briefDraft.value = saved && !briefDraftConflict.value
    ? saved.brief
    : session.brief ? JSON.parse(JSON.stringify(session.brief)) : null;
  restoringBrief = false;
}
function recoverBriefDraft() {
  if (!preparation.value) return;
  const saved = readDraft<BriefDraft>(`preparation-brief:${preparation.value.id}`);
  if (!saved) return;
  briefDraftConflict.value = false;
  briefDraft.value = saved.brief;
}
function discardBriefDraft() {
  if (!preparation.value) return;
  clearDraft(`preparation-brief:${preparation.value.id}`);
  briefDraftConflict.value = false;
  loadBrief(preparation.value);
}
function applyInputs(inputs: PreparationInputs) {
  restoringPreparation = true;
  teacherRequest.value = inputs.description;
  courseGoals.value = inputs.goals || "";
  arrangement.value = inputs.arrangement || "";
  requirements.value = inputs.requirements || "";
  methods.value = [...(inputs.methods || [])];
  supports.value = [...(inputs.supports || [])];
  textbook.value = inputs.textbook;
  restoringPreparation = false;
}
function setPreparation(value: PreparationSession) {
  if (preparation.value && preparation.value.id !== value.id) return;
  preparation.value = value;
  if (pendingSubmission.value && value.interactions.some((item) => item.request_id === pendingSubmission.value?.request_id)) {
    if (pendingSubmission.value.stage === "chat" && chatText.value.trim() === pendingSubmission.value.message.trim()) chatText.value = "";
    clearDraft(`preparation-request:${value.id}`);
    pendingSubmission.value = null;
  }
  clearTimeout(preparationPoll);
  if (value.interactions.some((item) => item.status === "pending")) {
    preparationPoll = setTimeout(() => void refreshPreparation(value.id), 2500);
  }
}
async function refreshPreparation(sessionId: string) {
  try {
    const data = await preparationApi.get(sessionId);
    if (preparation.value?.id === sessionId) {
      const pending = pendingSubmission.value;
      const result = data.interactions.find(item => item.request_id === pending?.request_id);
      if (pending?.brief && result?.status === "succeeded" && data.brief &&
          JSON.stringify(briefDraft.value) === JSON.stringify(pending.brief)) {
        clearDraft(`preparation-brief:${sessionId}`);
        setPreparation(data);
        loadBrief(data);
        stage.value = "agent-brief";
      } else {
        setPreparation(data);
      }
    }
  } catch (e) {
    if (preparation.value?.id === sessionId) {
      preparationError.value = (e as Error).message;
      preparationPoll = setTimeout(() => void refreshPreparation(sessionId), 5000);
    }
  }
}
async function selectArea(areaId: string) {
  const token = ++selectionRevision;
  clearTimeout(preparationPoll);
  preparation.value = null;
  preparationError.value = "";
  openingErrorCode.value = "";
  failedArea.value = null;
  preparationBusy.value = true;
  areas.value = [areaId];
  try {
    const session = await preparationApi.open(id, areaId as PreparationDomain);
    if (token !== selectionRevision) return;
    preparation.value = session;
    const confirmed = session.confirmed_revision === session.brief_revision && !!session.confirmed_revision;
    pendingSubmission.value = confirmed ? null : readDraft<PreparationInteractionInput>(`preparation-request:${session.id}`);
    restoringPreparation = true;
    chatText.value = confirmed ? "" : readDraft<string>(`preparation-chat:${session.id}`) || session.draft?.chat || "";
    restoringPreparation = false;
    let saved = confirmed ? null : readDraft<InputDraft>(`preparation-inputs:${session.id}`);
    const legacyArea = legacyPreferences?.areas?.[0] === "motor" ? "life_community" : legacyPreferences?.areas?.[0];
    if (!confirmed && !saved && session.revision === 1 && legacyArea === areaId && legacyPreferences) {
      const legacyInputs = { goals: "", arrangement: "", requirements: "", description: legacyPreferences.request || "", methods: legacyPreferences.methods || [],
        supports: legacyPreferences.supports || [], textbook: legacyPreferences.textbook || "" };
      if (JSON.stringify(legacyInputs) !== JSON.stringify(session.inputs)) {
        saved = { base: session.inputs, inputs: legacyInputs };
        writeDraft(`preparation-inputs:${session.id}`, saved);
      }
    }
    inputDraftConflict.value = !!saved && JSON.stringify(saved.base) !== JSON.stringify(session.inputs);
    applyInputs(saved && !inputDraftConflict.value ? saved.inputs : session.inputs);
    if (!confirmed && typeof qMethod === "string") {
      for (const method of qMethod.split(",")) {
        if (method && !methods.value.includes(method)) methods.value.push(method);
      }
    }
    if (!confirmed && typeof qNode === "string") {
      const note = nodePrepareInfo(qNode).note;
      if (note && !teacherRequest.value.includes(note)) {
        teacherRequest.value = teacherRequest.value ? `${teacherRequest.value}\n${note}` : note;
      }
    }
    loadBrief(session);
    setPreparation(session);
    await bindPreparationSession(session.id);
    if (token !== selectionRevision) return;
    stage.value = "agent-details";
  } catch (e) {
    if (token === selectionRevision) {
      preparation.value = null;
      failedArea.value = areaId;
      const err = e instanceof ApiError ? e : null;
      openingErrorCode.value = err?.code || (e instanceof TypeError ? "NETWORK_ERROR" : "PREPARATION_OPEN_FAILED");
      preparationError.value = err?.status === 401 ? "登录状态已过期，请重新登录。"
        : err?.status === 403 ? "没有权限访问这门课。"
        : e instanceof TypeError ? "无法连接服务，请检查网络后重试。"
        : err?.message || "进入备课失败，请重试。";
    }
  } finally {
    if (token === selectionRevision) preparationBusy.value = false;
  }
}
async function savePreparationInputs() {
  const session = preparation.value;
  if (!session) throw new Error("请先打开备课会话");
  if (inputsDirty.value) {
    const submitted = JSON.parse(JSON.stringify(currentInputs.value)) as PreparationInputs;
    const updated = await preparationApi.update(session.id, session.revision, submitted);
    setPreparation(updated);
    if (JSON.stringify(currentInputs.value) !== JSON.stringify(submitted)) {
      writeDraft(`preparation-inputs:${session.id}`, { base: updated.inputs, inputs: currentInputs.value });
      throw new Error("保存期间备课内容发生了变化，请再次保存。");
    }
    clearDraft(`preparation-inputs:${session.id}`);
    inputDraftConflict.value = false;
    loadBrief(updated);
  }
}
async function interact(stageName: "chat" | "summarize", message = "", brief?: PreparationBrief) {
  if (!preparation.value || preparationLocked.value || pendingSubmission.value || inputDraftConflict.value) return;
  preparationBusy.value = true;
  preparationError.value = "";
  try {
    await savePreparationInputs();
    const session = preparation.value!;
    const request: PreparationInteractionInput = { request_id: crypto.randomUUID(), expected_revision: session.revision, stage: stageName, message, ...(brief ? { brief } : {}) };
    pendingSubmission.value = request;
    writeDraft(`preparation-request:${session.id}`, request);
    const updated = await preparationApi.interact(session.id, request);
    if (preparation.value?.id !== session.id) return;
    setPreparation(updated);
    const result = updated.interactions.find((item) => item.request_id === request.request_id);
    if (result?.status === "failed") preparationError.value = result.error?.message || "本次请求未完成，请重试。";
    if (stageName === "summarize" && updated.brief &&
        result?.status === "succeeded") {
      if (brief && JSON.stringify(briefDraft.value) === JSON.stringify(brief)) clearDraft(`preparation-brief:${session.id}`);
      loadBrief(updated);
      stage.value = "agent-brief";
    }
  } catch (e) {
    preparationError.value = (e as Error).message;
    if (preparation.value) await refreshPreparation(preparation.value.id);
  } finally {
    preparationBusy.value = false;
  }
}
async function retrySubmission() {
  const session = preparation.value;
  const pending = pendingSubmission.value;
  if (!session || !pending || preparationLocked.value) return;
  preparationBusy.value = true;
  preparationError.value = "";
  try {
    const updated = await preparationApi.interact(session.id, pending);
    setPreparation(updated);
    if (pending.stage === "summarize" && updated.brief &&
        updated.interactions.find((item) => item.request_id === pending.request_id)?.status === "succeeded") {
      if (pending.brief && JSON.stringify(briefDraft.value) === JSON.stringify(pending.brief)) clearDraft(`preparation-brief:${session.id}`);
      loadBrief(updated);
      stage.value = "agent-brief";
    }
  } catch (e) {
    preparationError.value = (e as Error).message;
    await refreshPreparation(session.id);
  } finally {
    preparationBusy.value = false;
  }
}
async function retryInteraction(interactionId: string) {
  const session = preparation.value;
  if (!session || preparationLocked.value) return;
  preparationBusy.value = true;
  preparationError.value = "";
  try {
    const updated = await preparationApi.retry(session.id, interactionId, session.revision);
    setPreparation(updated);
    if (updated.brief && updated.interactions.find((item) => item.id === interactionId)?.stage === "summarize" &&
        updated.interactions.find((item) => item.id === interactionId)?.status === "succeeded") {
      loadBrief(updated);
      stage.value = "agent-brief";
    }
  } catch (e) {
    preparationError.value = (e as Error).message;
    await refreshPreparation(session.id);
  } finally {
    preparationBusy.value = false;
  }
}
function showBrief() {
  if (!preparation.value?.brief) return;
  if (!briefDirty.value && !briefDraftConflict.value) loadBrief(preparation.value);
  stage.value = "agent-brief";
}
async function confirmBrief() {
  const session = preparation.value;
  if (!session || !briefDraft.value || preparationLocked.value || pendingSubmission.value || briefDraftConflict.value || inputDraftConflict.value || inputsDirty.value) return;
  preparationBusy.value = true;
  preparationError.value = "";
  try {
    const updated = await preparationApi.confirm(session.id, session.revision, briefDraft.value);
    setPreparation(updated);
    clearDraft(`preparation-brief:${session.id}`);
    loadBrief(updated);
    stage.value = "agent-details";
  } catch (e) {
    preparationError.value = (e as Error).message;
    await refreshPreparation(session.id);
  } finally {
    preparationBusy.value = false;
  }
}
async function generateFromBrief() {
  const session = preparation.value;
  if (!session || !briefConfirmed.value) return;
  await start({ teacher_request: "", preparation_ref: { session_id: session.id, brief_revision: session.brief_revision } });
}
async function restartPreparation() {
  const session = preparation.value;
  if (!session || preparationLocked.value) return;
  preparationBusy.value = true;
  try {
    await preparationApi.restart(session.id);
    preparation.value = null;
    legacyPreferences = null;
    await selectArea(session.domain);
  } catch (e) {
    preparationError.value = (e as Error).message;
  } finally {
    preparationBusy.value = false;
  }
}
async function completeBrief() {
  if (!preparation.value || !briefDraft.value || preparation.value.context_changed || inputsDirty.value || briefDraftConflict.value) return;
  await interact("summarize", "", { ...briefDraft.value });
}
async function saveBeforeLeaving() {
  const session = preparation.value;
  if (!session) return;
  if (inputDraftConflict.value) throw new Error("请先处理本机备课草稿冲突，再保存退出。");
  if (chatText.value && !tryWriteDraft(`preparation-chat:${session.id}`, chatText.value))
    throw new Error("无法在浏览器保存未发送的对话，请检查浏览器存储后重试。");
  if (briefDirty.value && briefDraft.value && session.brief && !briefDraftConflict.value &&
      !tryWriteDraft(`preparation-brief:${session.id}`, { base: session.brief, brief: briefDraft.value }))
    throw new Error("无法在浏览器保存未确认的摘要，请检查浏览器存储后重试。");
  if (briefDraftConflict.value) {
    const saved = readDraft<BriefDraft>(`preparation-brief:${session.id}`);
    if (!saved || !tryWriteDraft(`preparation-brief:${session.id}`, saved))
      throw new Error("无法在浏览器保留摘要草稿，请先处理冲突。");
  }
  const chatBefore = chatText.value;
  const briefBefore = JSON.stringify(briefDraft.value);
  preparationBusy.value = true;
  try {
    await savePreparationInputs();
    if (chatBefore !== chatText.value || (briefBefore !== JSON.stringify(briefDraft.value) && briefDirty.value))
      throw new Error("保存期间草稿发生了变化，请检查后再次保存。");
    const updated = await preparationApi.saveDraft(session.id, preparation.value!.revision, {
      chat: chatText.value,
      brief: briefDirty.value ? briefDraft.value : null,
    });
    setPreparation(updated);
    clearDraft(`preparation-chat:${session.id}`);
    clearDraft(`preparation-brief:${session.id}`);
  } finally {
    preparationBusy.value = false;
  }
}
function discardPreparationDraft() {
  const session = preparation.value;
  if (!session) return;
  if (!tryWriteDraft(`preferences:${id}`, { request: session.inputs.description, areas: [session.domain],
      textbook: session.inputs.textbook, methods: session.inputs.methods, supports: session.inputs.supports }))
    throw new Error("无法更新本机备课记录，请检查浏览器存储后重试。");
  for (const scope of [`preparation-inputs:${session.id}`, `preparation-brief:${session.id}`,
    `preparation-chat:${session.id}`]) {
    if (!tryClearDraft(scope)) throw new Error("无法清理本机草稿，请检查浏览器存储后重试。");
  }
  restoringPreparation = true;
  chatText.value = "";
  restoringPreparation = false;
  applyInputs(session.inputs);
  legacyPreferences = null;
  inputDraftConflict.value = false;
  briefDraftConflict.value = false;
  loadBrief(session);
}
function invalidateSelection() {
  selectionRevision++;
  clearTimeout(preparationPoll);
}
async function leaveArea() {
  invalidateSelection();
  preparationBusy.value = true;
  stage.value = "agent";
  preparation.value = null;
  chatText.value = "";
  pendingSubmission.value = null;
  try {
    await bindPreparationSession(null);
  } finally {
    preparationBusy.value = false;
  }
}
function recoverInputDraft() {
  if (!preparation.value) return;
  const draft = readDraft<InputDraft>(`preparation-inputs:${preparation.value.id}`);
  if (!draft) return;
  applyInputs(draft.inputs);
  inputDraftConflict.value = false;
}
function discardInputDraft() {
  if (!preparation.value) return;
  clearDraft(`preparation-inputs:${preparation.value.id}`);
  inputDraftConflict.value = false;
}
onScopeDispose(() => clearTimeout(preparationPoll));
return { preparation, preparationBusy, preparationError, openingErrorCode, failedArea, pendingSubmission, chatText, briefDraftConflict,
  inputDraftConflict, briefDraft, preparationLocked, inputsDirty, briefDirty, briefConfirmed, hasPreparationDraft,
  selectArea, interact, retrySubmission, retryInteraction, showBrief, confirmBrief, completeBrief,
  generateFromBrief, restartPreparation, saveBeforeLeaving, discardPreparationDraft, invalidateSelection, leaveArea, recoverInputDraft, discardInputDraft, recoverBriefDraft, discardBriefDraft };
}
