<script setup lang="ts">
import { computed, onMounted, ref } from "vue";
import { onBeforeRouteLeave, onBeforeRouteUpdate, useRoute, useRouter } from "vue-router";
import { ElMessage, ElMessageBox } from "element-plus";
import { studentsApi, type Student } from "../../api/services/students";
import ProfileForm from "./ProfileForm.vue";
import AbcRecords from "./AbcRecords.vue";
import GrowthBag from "./GrowthBag.vue";

const route = useRoute();
const router = useRouter();
const student = ref<Student | null>(null);
const profileForm = ref<InstanceType<typeof ProfileForm> | null>(null);
const abcRecords = ref<InstanceType<typeof AbcRecords> | null>(null);
const growthRecords = ref<InstanceType<typeof GrowthBag> | null>(null);
const busy = ref(false);
const tabs = [
  { key: "profile", label: "档案" },
  { key: "abc", label: "ABC记录" },
  { key: "growth", label: "成长记录" },
];
const recordId = computed(() => typeof route.params.recordId === "string" ? route.params.recordId : null);
const growthId = computed(() => typeof route.params.growthId === "string" ? route.params.growthId : null);
const requestedTab = recordId.value ? "abc" : growthId.value ? "growth" : String(route.query.tab ?? "profile");
const active = ref<string>(tabs.some((tab) => tab.key === requestedTab) ? requestedTab : "profile");
const isNew = computed(() => route.params.id === "new");

async function load() {
  if (isNew.value) return;
  try {
    const items = (await studentsApi.list()).items;
    student.value = items.find((item) => item.id === route.params.id) ?? null;
    if (!student.value) ElMessage.error("学生档案不存在");
  } catch (e) {
    ElMessage.error((e as Error).message);
  }
}

async function created(id: string) {
  await router.replace(`/students/${id}?tab=profile`);
  await load();
}
async function leaveProfile() {
  if (!profileForm.value?.dirty) return true;
  try {
    await ElMessageBox.confirm("学生档案有修改，是否保存？", "保存档案", {
      confirmButtonText: "保存", cancelButtonText: "不保存", distinguishCancelAndClose: true,
    });
    return await profileForm.value.save(false);
  } catch (choice) { return choice === "cancel"; }
}
async function leaveCurrent() {
  if (active.value === "profile") return leaveProfile();
  if (active.value === "abc") return (await abcRecords.value?.leave()) ?? true;
  if (active.value === "growth") return (await growthRecords.value?.leave()) ?? true;
  return true;
}
async function selectTab(tab: string) {
  if (tab !== active.value && !(await leaveCurrent())) return;
  active.value = tab;
}
onBeforeRouteLeave(leaveCurrent);
onBeforeRouteUpdate(leaveCurrent);

onMounted(load);
</script>
<template>
  <div class="page-title">
    <div>
      <router-link v-if="recordId" :to="`/students/${route.params.id}?tab=abc`" class="back-link">返回ABC记录</router-link>
      <router-link v-else-if="growthId" :to="`/students/${route.params.id}?tab=growth`" class="back-link">返回成长记录</router-link>
      <router-link v-else to="/students" class="back-link">返回学生名单</router-link>
      <h1>{{ student?.name ?? "新学生" }}</h1>
      
    </div>
  </div>
  <ProfileForm
    v-if="isNew"
    ref="profileForm"
    :student="null"
    @created="created"
  />
  <template v-else-if="student">
    <nav v-if="!recordId && !growthId" class="profile-tabs" aria-label="档案分区">
      <button
        v-for="tab in tabs"
        :key="tab.key"
        class="profile-tab"
        :class="{ 'profile-tab-active': active === tab.key }"
        @click="selectTab(tab.key)"
      >
        {{ tab.label }}
      </button>
    </nav>
    <ProfileForm v-if="active === 'profile'" ref="profileForm" :student="student" @saved="load" />
    <AbcRecords v-else-if="active === 'abc'" ref="abcRecords" :student="student" :record-id="recordId" />
    <GrowthBag v-else-if="active === 'growth'" ref="growthRecords" :student="student" :growth-id="growthId" />
  </template>
  <el-empty v-else :description="busy ? '加载中' : '学生档案不存在'" />
</template>
<style scoped>
.profile-tabs {
  display: flex;
  flex-wrap: wrap;
  gap: 24px;
  margin: 24px 0 0;
  border-bottom: 1px solid #dedede;
}
.profile-tab {
  padding: 16px 0;
  border: 0;
  border-bottom: 2px solid transparent;
  background: transparent;
  color: #555;
  font-size: 16px;
  cursor: pointer;
}
.profile-tab-active {
  border-bottom-color: var(--green);
  color: var(--green);
  font-weight: 600;
}
</style>
