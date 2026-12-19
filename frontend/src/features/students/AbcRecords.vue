<script setup lang="ts">
import { computed, onMounted, reactive, ref } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import { useRouter } from "vue-router";
import { confirmRecordExit } from "./recordDraft";
import Button from "../../components/Button.vue";
import { profileApi, type AbcRecord, type Student } from "../../api/services/students";

const props = defineProps<{ student: Student; recordId: string | null }>();
const router = useRouter();
const items = ref<AbcRecord[]>([]);
const loading = ref(true);
const selectedRecord = computed(() => items.value.find((item) => item.id === props.recordId));
const busy = ref(false);
const expanded = ref(false);
const editingId = ref<string | null>(null);
const form = reactive({ title: "", observed_at: "", antecedent: "", behavior: "", consequence: "", note: "" });
const baseline = ref("");
const dirty = computed(() => expanded.value && JSON.stringify(form) !== baseline.value);

async function load() {
  try { items.value = await profileApi.abcRecords(props.student.id); }
  catch (e) { ElMessage.error((e as Error).message); }
  finally { loading.value = false; }
}
function openForm(item?: AbcRecord) {
  editingId.value = item?.id ?? null;
  const d = item ? new Date(item.observed_at) : null;
  const local = d ? new Date(d.getTime() - d.getTimezoneOffset() * 60000).toISOString().slice(0, 16) : "";
  Object.assign(form, { title: item?.title ?? "", observed_at: local, antecedent: item?.antecedent ?? "", behavior: item?.behavior ?? "", consequence: item?.consequence ?? "", note: item?.note ?? "" });
  baseline.value = JSON.stringify(form);
  expanded.value = true;
}
function closeForm() { expanded.value = false; editingId.value = null; }
async function leave() { return confirmRecordExit(dirty.value, submit); }
async function cancelForm() { if (await leave()) closeForm(); }
async function submit(): Promise<boolean> {
  if (busy.value) return false;
  if (!form.observed_at) { ElMessage.warning("请选择发生时间"); return false; }
  if (!form.antecedent.trim() || !form.behavior.trim() || !form.consequence.trim()) { ElMessage.warning("请填写前因、行为和后果"); return false; }
  busy.value = true;
  try {
    const body = { ...form, observed_at: new Date(form.observed_at).toISOString() };
    if (editingId.value) await profileApi.updateAbcRecord(props.student.id, editingId.value, body);
    else await profileApi.addAbcRecord(props.student.id, body);
    closeForm();
    await load();
    return true;
  } catch (e) { ElMessage.error((e as Error).message); return false; }
  finally { busy.value = false; }
}
async function removeRecord() {
  if (!props.recordId || busy.value) return;
  try {
    await ElMessageBox.confirm("确定删除这条记录吗？", "删除记录", {
      confirmButtonText: "删除", cancelButtonText: "取消", type: "warning",
    });
  } catch { return; }
  busy.value = true;
  try {
    await profileApi.deleteAbcRecord(props.student.id, props.recordId);
    await router.push(`/students/${props.student.id}?tab=abc`);
  } catch (e) { ElMessage.error((e as Error).message); }
  finally { busy.value = false; }
}
defineExpose({ leave });
onMounted(load);
</script>
<template>
  <section class="abc-page">
    <div v-if="!recordId" class="heading"><h2>ABC记录</h2><div class="heading-title"><Button v-if="!expanded" size="sm" icon="plus" @click="openForm()">添加记录</Button><span class="info-wrap"><button type="button" class="info" aria-label="ABC记录方法说明" aria-describedby="abc-help">i</button><span id="abc-help" role="tooltip" class="info-popover">ABC记录是一种按事情发生顺序整理日常观察的方法。A是前因，记录行为发生前的情境；B是行为，记录学生当时的具体表现；C是后果，记录行为发生后周围发生的事情和他人的回应。通过持续记录，教师可以了解学生在不同情境中的表现，为调整教学和环境提供参考。</span></span></div>
    </div>
    <div v-if="recordId && selectedRecord" class="detail-heading">
      <h2>{{ selectedRecord.title || "ABC记录" }}</h2>
      <div v-if="!expanded" class="actions">
        <Button size="sm" variant="quiet" icon="edit" @click="openForm(selectedRecord)">编辑</Button>
        <Button size="sm" variant="quiet" :loading="busy" @click="removeRecord">删除</Button>
      </div>
    </div>
    <div v-if="expanded" class="editor">
      <h3>{{ editingId ? '编辑记录' : '添加记录' }}</h3>
      <el-form label-position="top">
        <el-form-item label="标题（选填）"><el-input v-model="form.title" /></el-form-item>
        <el-form-item label="发生时间"><el-date-picker v-model="form.observed_at" type="datetime" format="YYYY-MM-DD HH:mm" value-format="YYYY-MM-DDTHH:mm" placeholder="2026-12-08 09:00" :clearable="false" /></el-form-item>
        <el-form-item label="前因"><el-input v-model="form.antecedent" type="textarea" :rows="2" /></el-form-item>
        <el-form-item label="行为"><el-input v-model="form.behavior" type="textarea" :rows="2" /></el-form-item>
        <el-form-item label="后果"><el-input v-model="form.consequence" type="textarea" :rows="2" /></el-form-item>
        <el-form-item label="备注（选填）"><el-input v-model="form.note" type="textarea" :rows="2" /></el-form-item>
        <div class="actions"><Button variant="primary" :loading="busy" @click="submit">保存记录</Button><Button variant="quiet" @click="cancelForm">取消</Button></div>
      </el-form>
    </div>
    <template v-if="!recordId">
      <p v-if="!loading && !items.length" class="empty">暂无记录</p>
      <div v-else class="entry-list">
        <router-link
          v-for="item in items"
          :key="item.id"
          :to="`/students/${student.id}/abc/${item.id}`"
          class="entry-card"
        >
          <span class="entry-title">{{ item.title || "未命名记录" }}</span>
        </router-link>
      </div>
    </template>
    <template v-else-if="selectedRecord && !expanded">
      <article class="detail">
        <time>{{ new Date(selectedRecord.observed_at).toLocaleString("zh-CN") }}</time>
        <dl>
          <div><dt>前因</dt><dd>{{ selectedRecord.antecedent }}</dd></div>
          <div><dt>行为</dt><dd>{{ selectedRecord.behavior }}</dd></div>
          <div><dt>后果</dt><dd>{{ selectedRecord.consequence }}</dd></div>
          <div v-if="selectedRecord.note"><dt>备注</dt><dd>{{ selectedRecord.note }}</dd></div>
        </dl>
      </article>
    </template>
    <p v-else-if="!loading && !selectedRecord" class="empty">记录不存在</p>
  </section>
</template>
<style scoped>
.abc-page { width: 100%; padding-top: 32px; font-size: 16px; color: #262626; }
.heading, .heading-title, .entry-heading, .actions { display: flex; align-items: center; gap: 16px; }
.heading, .entry-heading { justify-content: space-between; } h2 { margin: 0; font-size: 20px; } h3 { font-size: 18px; margin: 0 0 24px; }
.info-wrap { position: relative; display: inline-flex; }.info { width: 24px; height: 24px; border: 1px solid #737373; border-radius: 50%; background: white; color: #525252; cursor: help; font-size: 16px; }
.info-popover { display: none; position: absolute; top: 32px; right: 0; width: min(360px, 75vw); padding: 16px; background: white; color: #333; border: 1px solid #ddd; box-shadow: 0 8px 24px #0002; z-index: 3; line-height: 1.6; }
.info-wrap:hover .info-popover, .info:focus-visible + .info-popover { display: block; }
.editor { padding: 32px 0; border-bottom: 1px solid #e5e5e5; } .date-input { box-sizing: border-box; width: 100%; height: 40px; padding: 8px; border: 1px solid #d4d4d4; border-radius: 4px; font: inherit; color: inherit; }
.abc-page :deep(.el-form-item) { margin-bottom: 24px; } .abc-page :deep(.el-form-item__label) { font-size: 16px; } .abc-page :deep(.el-textarea__inner) { box-shadow: none; border: 1px solid #d4d4d4; }
.entry-list { display: grid; gap: 16px; margin-top: 24px; }
.entry-card { display: grid; grid-template-columns: minmax(0, 1fr); align-items: center; gap: 24px; min-height: 80px; padding: 16px 24px; border: 1px solid #dedfda; border-radius: 8px; background: #efefeb; color: #262626; text-decoration: none; transition: background-color 160ms ease, border-color 160ms ease; }
.entry-card:hover { background: #e5e8e8; border-color: #b9c2c7; }
.entry-card:focus-visible { outline: 2px solid #304b63; outline-offset: 2px; }
.detail time { color: #555; }
.entry-title { font-size: 16px; color: #262626; overflow-wrap: anywhere; }
.detail-heading { display: flex; align-items: center; justify-content: space-between; gap: 16px; }
.detail { padding: 24px 0; }
dl { display: grid; gap: 24px; margin: 32px 0 0; }
dl div { display: grid; grid-template-columns: 64px minmax(0, 1fr); gap: 16px; }
dt { color: #666; }
dd { margin: 0; white-space: pre-wrap; overflow-wrap: anywhere; line-height: 1.7; }
.empty { padding: 32px 0; color: #666; }
@media (max-width: 680px) {
  dl div { grid-template-columns: 48px minmax(0, 1fr); }
}
</style>
