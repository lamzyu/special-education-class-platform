<script setup lang="ts">
import { onMounted, onUnmounted, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import { ElMessage } from "element-plus";
import AppIcon from "../components/AppIcon.vue";
import WorkspaceShell from "../features/home/WorkspaceShell.vue";
import HomeSidebar from "../features/home/HomeSidebar.vue";
import { auth } from "../api/services/auth";
import { currentUser } from "./session";
import { readDraft, writeDraft } from "./drafts";
import { applyLowStimulus } from "./lowStimulus";

const route = useRoute();
const router = useRouter();
// 低刺激偏好：App 壳先于 loadUser 挂载，须等 currentUser 就绪再读草稿
const calmOn = ref(false);
watch(
  currentUser,
  (user) => {
    if (!user) {
      // 退出登录时清掉低刺激，避免登录页还带着上一个用户的灰化
      applyLowStimulus(false);
      return;
    }
    calmOn.value = readDraft<boolean>("low-stimulus") ?? false;
  },
  { immediate: true },
);
watch(
  calmOn,
  (v) => {
    writeDraft("low-stimulus", v);
    applyLowStimulus(v);
  },
  { immediate: true },
);
const login = () => {
  currentUser.value = null;
  void router.replace("/login");
};
async function logout() {
  try {
    await auth.logout();
    login();
  } catch (e) {
    ElMessage.error((e as Error).message);
  }
}
onMounted(() => window.addEventListener("auth-required", login));
onUnmounted(() => window.removeEventListener("auth-required", login));
</script>
<template>
  <router-view v-if="route.meta.standalone" />
  <div v-else-if="route.path === '/login'" class="login-shell">
    <router-view />
  </div>
  <WorkspaceShell
    v-else-if="route.path === '/' || route.path === '/knowledge-graph' || route.name === 'home-article'"
    v-model:calm="calmOn"
    @logout="logout"
  >
    <router-view :key="route.path" />
  </WorkspaceShell>
  <div v-else class="app-shell">
    <HomeSidebar />
    <header class="app-header">
      <router-link to="/" class="brand"
        ><span class="brand-symbol"><AppIcon name="leaf" :size="24" /></span
        ><span
          >特教课堂<span class="brand-caption">教师工作台</span></span
        ></router-link
      >
      <nav class="header-nav" aria-label="主导航">
        <router-link to="/" :class="{ selected: route.path === '/' }"
          >工作台</router-link
        >
        <router-link
          to="/students"
          :class="{ selected: route.path.startsWith('/students') }"
          >学生档案</router-link
        >
        <router-link to="/student-materials">学生材料</router-link>
        <router-link to="/aac" class="aac-chip" :class="{ selected: route.path === '/aac' }"
          ><AppIcon name="mic" :size="14" />AAC沟通卡</router-link
        >
      </nav>
      <div class="header-account">
        <button
          type="button"
          class="calm-toggle"
          :aria-pressed="calmOn"
          @click="calmOn = !calmOn"
        >
          <AppIcon name="moon" :size="15" />{{
            calmOn ? "低刺激开" : "低刺激"
          }}
        </button>
        <span class="environment-label"><i />本地预览</span
        ><span class="avatar">师</span
        ><span class="account-name">{{ currentUser?.name || "教师" }}</span
        ><button
          v-if="currentUser"
          class="icon-button"
          aria-label="退出登录"
          @click="logout"
        >
          <AppIcon name="logout" :size="18" />
        </button>
      </div>
    </header>
    <main class="workspace"><router-view :key="route.path" /></main>
    <footer class="app-footer">
      <span>让教学更从容，让成长被看见。</span
      ><span>特教课堂辅助平台 · 开发预览</span>
    </footer>
  </div>
</template>

<style>
.home-app-shell{position:relative;min-height:100vh;padding-left:72px;background:#f8f8f4}.home-app-shell .app-header{height:64px;padding:0 40px;background:#f8f8f4;border-bottom:1px solid #dedfda;gap:24px}.home-app-shell .app-header .brand{display:none}.home-app-shell .header-nav{gap:32px}.home-app-shell .header-nav a{font-size:16px;color:#626469}.home-app-shell .header-nav a.selected{color:#304b63}.home-app-shell .header-nav a.selected:after{background:#304b63}.home-app-shell .header-nav a[href="/student-materials"]{display:none}.home-app-shell .header-nav .aac-chip svg{display:none}.home-app-shell .workspace{max-width:none;min-height:calc(100vh - 64px);padding:64px 64px 80px}.home-app-shell .app-footer{display:none}@media(max-width:1000px){.home-app-shell .app-header{padding:0 24px}.home-app-shell .workspace{padding:48px 40px 64px}}@media(max-width:760px){.home-app-shell .app-header{min-height:64px;height:auto;gap:16px;padding:16px}.home-app-shell .header-nav{gap:16px;flex-wrap:wrap;margin-left:0}.home-app-shell .header-nav a{font-size:14px}.home-app-shell .header-account{margin-left:0}.home-app-shell .workspace{padding:32px 16px 48px}}
</style>

<style src="../styles/teacher-workspace.css"></style>
