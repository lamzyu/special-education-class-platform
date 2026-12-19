<script setup lang="ts">
import { computed, onMounted, ref } from "vue";
import { onBeforeRouteUpdate, useRoute } from "vue-router";
import { ElMessage, ElMessageBox } from "element-plus";
import { studentMaterialsApi, type MaterialSet } from "../../api/services/studentMaterials";
import { askDraftChoice, useUnsavedChanges } from "../../app/useUnsavedChanges";
import Button from "../../components/Button.vue";
import BlocksRenderer from "../../components/BlocksRenderer.vue";
import BlocksEditor from "../preparation/BlocksEditor.vue";
import StudentMaterialTable from "./StudentMaterialTable.vue";
import StudentMaterialTimeline from "./StudentMaterialTimeline.vue";

const route = useRoute();
const item = ref<MaterialSet | null>(null);
const items = ref<MaterialSet[]>([]);
const baseline = ref("");
const busy = ref(false);
const error = ref("");
const editing = ref(false);
const deletingId = ref("");
const dirty = computed(() => item.value !== null && JSON.stringify(item.value.materials) !== baseline.value);
const print = () => window.print();

async function load() {
  error.value = "";
  try {
    if (route.params.material_id) {
      item.value = await studentMaterialsApi.get(String(route.params.material_id));
      baseline.value = JSON.stringify(item.value.materials);
    } else {
      items.value = await studentMaterialsApi.list();
    }
  } catch (cause) {
    error.value = (cause as Error).message;
  }
}

async function deleteMaterial(entry: MaterialSet) {
  if (deletingId.value) return;
  try {
    await ElMessageBox.confirm(`确定删除“${entry.lesson_title}”的学生材料吗？`, "删除学生材料", {
      confirmButtonText: "删除", cancelButtonText: "取消", type: "warning",
    });
  } catch {
    return;
  }
  deletingId.value = entry.id;
  error.value = "";
  try {
    await studentMaterialsApi.delete(entry.id);
    items.value = items.value.filter((item) => item.id !== entry.id);
    ElMessage.success("学生材料已删除");
  } catch (cause) {
    error.value = (cause as Error).message;
  } finally {
    deletingId.value = "";
  }
}

async function save(): Promise<boolean> {
  if (!item.value || busy.value) return false;
  busy.value = true;
  error.value = "";
  try {
    item.value = await studentMaterialsApi.save(item.value.id, item.value.revision, item.value.materials);
    baseline.value = JSON.stringify(item.value.materials);
    editing.value = false;
    ElMessage.success("学生材料已保存");
    return true;
  } catch (cause) {
    error.value = (cause as Error).message;
    return false;
  } finally {
    busy.value = false;
  }
}

async function leaveEditing(): Promise<boolean> {
  if (busy.value) return false;
  if (dirty.value) {
    const choice = await askDraftChoice("学生材料");
    if (choice === "cancel") return false;
    if (choice === "save") return save();
    if (item.value) item.value.materials = JSON.parse(baseline.value) as MaterialSet["materials"];
  }
  error.value = "";
  editing.value = false;
  return true;
}

useUnsavedChanges(computed(() => dirty.value || busy.value), leaveEditing);
onBeforeRouteUpdate(async (to, from) => {
  if (to.params.material_id === from.params.material_id) return true;
  return leaveEditing();
});
onMounted(load);
</script>

<template>
  <div class="page-title">
    <div>
      <router-link to="/student-materials">← 学生材料</router-link>
      <h1>{{ item?.lesson_title || '学生材料' }}</h1>
    </div>
  </div>
  <p v-if="error" class="inline-error" role="alert">{{ error }}</p>
  <template v-if="item">
    <template v-if="editing">
      <fieldset class="material-editor" :disabled="busy">
        <section v-for="(material, index) in item.materials" :key="index">
          <el-input v-model="material.title" aria-label="材料标题" />
          <BlocksEditor v-model="material.blocks" label="材料内容" :hide-images="material.section === 'visual_schedule'" />
        </section>
      </fieldset>
      <div class="material-actions">
        <Button variant="primary" :loading="busy" :disabled="!dirty" @click="save">保存修改</Button>
        <Button variant="secondary" :disabled="busy" @click="leaveEditing">返回预览</Button>
      </div>
    </template>
    <template v-else>
      <section v-for="(material, index) in item.materials" :key="index" class="material-preview">
        <h2>{{ material.title }}</h2>
        <StudentMaterialTimeline v-if="material.section === 'visual_schedule' || (!material.section && material.title.trim() === '视觉日程')" :material="material" />
        <StudentMaterialTable v-else-if="material.section === 'steps' || (!material.section && material.title.trim() === '步骤单')" :material="material" kind="steps" />
        <StudentMaterialTable v-else-if="material.section === 'checklist' || (!material.section && material.title.trim() === '检查清单')" :material="material" kind="checklist" />
        <BlocksRenderer v-else :blocks="material.blocks" />
      </section>
      <div class="material-actions">
        <Button variant="primary" @click="editing = true">编辑</Button>
        <Button variant="secondary" @click="print">打印学生材料</Button>
      </div>
    </template>
  </template>
  <template v-else>
    <el-empty v-if="!items.length && !error" description="暂无学生材料" />
    <div v-for="entry in items" :key="entry.id" class="material-list-row">
      <router-link class="material-list-link" :to="`/student-materials/${entry.id}`">
        <span>{{ entry.lesson_title }}</span>
        <span class="material-list-meta">{{ entry.lesson_id ? '关联教案' : '独立材料' }}</span>
      </router-link>
      <Button variant="quiet" size="sm" :loading="deletingId === entry.id" :disabled="!!deletingId" @click="deleteMaterial(entry)">删除</Button>
    </div>
  </template>
</template>

<style scoped>
.material-editor { border: 0; padding: 0; margin: 0; min-width: 0; }
.material-preview h2 { margin: 0 0 16px; }
.material-preview :deep(.teaching-text) { white-space: pre-wrap; }
.material-preview :deep(img) { max-width: 100%; height: auto; }
.material-actions { display: flex; flex-wrap: wrap; gap: 8px; }
.material-list-row { display: flex; align-items: center; gap: 16px; border-bottom: 1px solid #dedfda; }
.material-list-link { display: flex; flex: 1; min-width: 0; flex-direction: column; gap: 8px; padding: 24px 8px; color: #25282b; }
.material-list-link:hover { color: #304b63; background: #edf0f2; }
.material-list-meta { color: #626b72; font-size: 14px; }
.material-list-row :deep(.btn) { flex-shrink: 0; }
@media print { .material-actions { display: none; } }
</style>
