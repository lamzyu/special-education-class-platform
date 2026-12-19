<script setup lang="ts">
import { computed, onMounted, reactive, ref } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import { useRouter } from "vue-router";
import { confirmRecordExit } from "./recordDraft";
import Button from "../../components/Button.vue";
import { assetsApi } from "../../api/services/assets";
import { profileApi, type GrowthEntry, type Student } from "../../api/services/students";

const props = defineProps<{ student: Student; growthId: string | null }>();
const router = useRouter();
const items = ref<GrowthEntry[]>([]);
const selectedRecord = computed(() => items.value.find((item) => item.id === props.growthId));
const loading = ref(true);
const expanded = ref(false);
const busy = ref(false);
const form = reactive({
  kind: "milestone" as GrowthEntry["kind"],
  occurred_at: new Date().toLocaleDateString("sv-SE"),
  title: "",
  description: "",
  asset: null as File | null,
  assetId: null as string | null,
});
const uploadedAssetId = ref<string | null>(null);
const baseline = ref("");
const dirty = computed(() => expanded.value && (JSON.stringify({
  kind: form.kind, occurred_at: form.occurred_at, title: form.title,
  description: form.description, assetId: form.assetId,
}) !== baseline.value || form.asset !== null));

function openForm(item?: GrowthEntry) {
  Object.assign(form, {
    kind: item?.kind ?? "milestone",
    occurred_at: item?.occurred_at ?? new Date().toLocaleDateString("sv-SE"),
    title: item?.title ?? "", description: item?.description ?? "",
    asset: null, assetId: item?.asset_id ?? null,
  });
  uploadedAssetId.value = null;
  baseline.value = JSON.stringify({
    kind: form.kind, occurred_at: form.occurred_at, title: form.title,
    description: form.description, assetId: form.assetId,
  });
  expanded.value = true;
}
const kindLabels: Record<GrowthEntry["kind"], string> = {
  work: "学生作品",
  photo: "活动照片",
  milestone: "进步记录",
  note: "进步记录",
};
const kindOptions = computed<{ value: GrowthEntry["kind"]; label: string }[]>(() => [
  { value: "work", label: "学生作品" },
  { value: "photo", label: "活动照片" },
  { value: selectedRecord.value?.kind === "note" ? "note" : "milestone", label: "进步记录" },
]);

async function load() {
  try {
    items.value = await profileApi.growthEntries(props.student.id);
  } catch (e) {
    ElMessage.error((e as Error).message);
  } finally {
    loading.value = false;
  }
}

function closeForm() {
  expanded.value = false;
  form.title = "";
  form.description = "";
  form.asset = null;
  uploadedAssetId.value = null;
}

async function leave() { return confirmRecordExit(dirty.value, submit); }
async function cancelForm() { if (await leave()) closeForm(); }

function pickAsset(event: Event) {
  const input = event.target as HTMLInputElement;
  form.asset = input.files?.[0] ?? null;
  uploadedAssetId.value = null;
}

async function submit(): Promise<boolean> {
  if (busy.value) return false;
  if (!form.title.trim()) {
    ElMessage.warning("请填写标题");
    return false;
  }
  busy.value = true;
  try {
    let assetId = form.assetId;
    if (form.asset) {
      uploadedAssetId.value ??= (await assetsApi.upload(form.asset, form.title, "portfolio")).id;
      assetId = uploadedAssetId.value;
    }
    const body = {
      kind: form.kind,
      occurred_at: form.occurred_at,
      title: form.title,
      description: form.description,
      asset_id: assetId,
    };
    if (props.growthId) await profileApi.updateGrowthEntry(props.student.id, props.growthId, body);
    else await profileApi.addGrowthEntry(props.student.id, body);
    closeForm();
    await load();
    ElMessage.success("记录已保存");
    return true;
  } catch (e) {
    ElMessage.error((e as Error).message);
    return false;
  } finally {
    busy.value = false;
  }
}

async function removeRecord() {
  if (!props.growthId || busy.value) return;
  try {
    await ElMessageBox.confirm("确定删除这条记录吗？", "删除记录", {
      confirmButtonText: "删除", cancelButtonText: "取消", type: "warning",
    });
  } catch { return; }
  busy.value = true;
  try {
    await profileApi.deleteGrowthEntry(props.student.id, props.growthId);
    await router.push(`/students/${props.student.id}?tab=growth`);
  } catch (e) {
    ElMessage.error((e as Error).message);
  } finally {
    busy.value = false;
  }
}

defineExpose({ leave });
onMounted(load);
</script>
<template>
  <section class="growth-page">
    <div class="heading">
      <h2>{{ selectedRecord?.title || "成长记录" }}</h2>
      <Button v-if="!growthId && !expanded" size="sm" icon="plus" @click="openForm()">添加记录</Button>
      <div v-else-if="growthId && selectedRecord && !expanded" class="actions">
        <Button size="sm" variant="quiet" icon="edit" @click="openForm(selectedRecord)">编辑</Button>
        <Button size="sm" variant="quiet" :loading="busy" @click="removeRecord">删除</Button>
      </div>
    </div>
    <div v-if="expanded" class="growth-form">
      <el-form label-position="top">
        <el-form-item label="类型">
          <el-radio-group v-model="form.kind">
            <el-radio v-for="option in kindOptions" :key="option.value" :value="option.value">
              {{ option.label }}
            </el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="日期">
          <el-date-picker v-model="form.occurred_at" type="date" value-format="YYYY-MM-DD" placeholder="2026-12-08" />
        </el-form-item>
        <el-form-item label="标题">
          <el-input v-model="form.title" placeholder="如：第一次主动和同桌分享绘本" />
        </el-form-item>
        <el-form-item label="描述（选填）">
          <el-input v-model="form.description" type="textarea" :rows="2" />
        </el-form-item>
        <el-form-item label="照片/作品（选填）">
          <div v-if="form.assetId && !form.asset" class="current-asset">
            <img :src="`/api/v1/assets/${form.assetId}/content`" alt="当前照片或作品" class="edit-image" />
            <Button size="sm" variant="quiet" @click="form.assetId = null">移除图片</Button>
          </div>
          <input type="file" accept="image/*" @change="pickAsset" />
        </el-form-item>
        <div class="actions">
          <Button variant="primary" :loading="busy" @click="submit">保存记录</Button>
          <Button variant="quiet" @click="cancelForm">取消</Button>
        </div>
      </el-form>
    </div>
    <template v-if="!growthId">
      <p v-if="!loading && !items.length" class="empty">暂无成长记录</p>
      <div v-else class="entry-list">
        <router-link
          v-for="item in items"
          :key="item.id"
          :to="`/students/${student.id}/growth/${item.id}`"
          class="entry-card"
        >
          <span class="entry-title">{{ item.title }}</span>
          <span class="entry-kind">{{ kindLabels[item.kind] }}</span>
        </router-link>
      </div>
    </template>
    <article v-else-if="selectedRecord && !expanded" class="detail">
      <div class="detail-meta">{{ kindLabels[selectedRecord.kind] }} · {{ selectedRecord.occurred_at }}</div>
      <img v-if="selectedRecord.asset_id" :src="`/api/v1/assets/${selectedRecord.asset_id}/content`" :alt="selectedRecord.title" class="growth-image" />
      <p v-if="selectedRecord.description" class="description">{{ selectedRecord.description }}</p>
    </article>
    <p v-else-if="!loading && !selectedRecord" class="empty">记录不存在</p>
  </section>
</template>
<style scoped>
.growth-page { width: 100%; padding-top: 32px; font-size: 16px; color: #262626; }
.heading, .actions { display: flex; align-items: center; gap: 16px; }
.heading { justify-content: space-between; }
h2 { margin: 0; font-size: 20px; }
.growth-form { padding: 32px 0; border-bottom: 1px solid #e5e5e5; }
.growth-page :deep(.el-form-item) { margin-bottom: 24px; }
.growth-page :deep(.el-form-item__label) { font-size: 16px; }
.growth-page :deep(.el-input__wrapper), .growth-page :deep(.el-textarea__inner) { box-shadow: none; border: 1px solid #d4d4d4; }
.entry-list { display: grid; gap: 16px; margin-top: 24px; }
.entry-card { display: grid; grid-template-columns: minmax(0, 1fr) auto; align-items: center; gap: 24px; min-height: 80px; padding: 16px 24px; border: 1px solid #dedfda; border-radius: 8px; background: #efefeb; color: #262626; text-decoration: none; transition: background-color 160ms ease, border-color 160ms ease; }
.entry-card:hover { background: #e5e8e8; border-color: #b9c2c7; }
.entry-card:focus-visible { outline: 2px solid #304b63; outline-offset: 2px; }
.entry-title { font-size: 16px; color: #262626; overflow-wrap: anywhere; }
.entry-kind { color: #555; font-size: 16px; white-space: nowrap; }
.current-asset { display: flex; align-items: center; gap: 16px; width: 100%; margin-bottom: 16px; }
.edit-image { max-width: 160px; max-height: 120px; object-fit: contain; }
.detail { padding: 24px 0; }
.detail-meta { color: #555; }
.growth-image { display: block; max-width: 100%; max-height: 480px; object-fit: contain; margin-top: 24px; }
.description { white-space: pre-wrap; overflow-wrap: anywhere; line-height: 1.7; margin-top: 24px; }
.empty { padding: 32px 0; color: #666; }
</style>
