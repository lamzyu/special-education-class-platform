<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, shallowRef, watch } from "vue";
import { useRoute } from "vue-router";
import { currentUser } from "../../app/session";
import css from "./workspace-design.css?inline";

defineProps<{ calm: boolean }>();
defineEmits<{ "update:calm": [value: boolean]; logout: [] }>();
const host = ref<HTMLElement>();
const target = shallowRef<HTMLElement>();
const side = ref<HTMLElement>();
const open = ref(false);
const route = useRoute();

// 把原稿样式隔离在这两个页面内，保留其他页面的公共样式。
let lock: MutationObserver;
onBeforeUnmount(() => lock?.disconnect());
onMounted(() => {
  const root = host.value!.attachShadow({ mode: "open" });
  const style = document.createElement("style");
  style.textContent = css;
  const container = document.createElement("div");
  root.append(style, container);
  lock = new MutationObserver(() => {
    host.value?.toggleAttribute("data-locked", !!container.querySelector("dialog[open], .zoomed"));
  });
  lock.observe(container, { subtree: true, attributes: true, attributeFilter: ["open", "class"] });
  target.value = container;
});
function blurSide() {
  const active = host.value?.shadowRoot?.activeElement;
  if (active instanceof HTMLElement && side.value?.contains(active)) active.blur();
}
function closeMenu() {
  open.value = false;
  blurSide();
}
watch(() => route.path, () => {
  closeMenu();
  host.value?.removeAttribute("data-locked");
  window.scrollTo(0, 0);
});
</script>

<template>
  <div ref="host" class="workspace-design" />
  <Teleport v-if="target" :to="target">
    <div class="design-page" :class="{ calm }">
<div class="app-shell" id="top" :class="{ open }" @keydown.esc="closeMenu">
<aside class="home-sidebar" aria-label="功能导航" id="side" ref="side" @mouseleave="blurSide" @click="closeMenu">
<router-link to="/" class="home-side-brand"><span class="home-side-mark"><svg width="20" height="20" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M12 7v14"/><path d="M3 18a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1h5a4 4 0 0 1 4 4 4 4 0 0 1 4-4h5a1 1 0 0 1 1 1v13a1 1 0 0 1-1 1h-6a3 3 0 0 0-3 3 3 3 0 0 0-3-3z"/></svg></span><span class="home-side-label">特教课堂</span></router-link>
<nav>
<router-link to="/" exact-active-class="active" aria-label="工作台"><svg width="20" height="20" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M15 21v-8a1 1 0 0 0-1-1h-4a1 1 0 0 0-1 1v8"/><path d="M3 10a2 2 0 0 1 .709-1.528l7-6a2 2 0 0 1 2.582 0l7 6A2 2 0 0 1 21 10v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/></svg><span class="home-side-label">工作台</span></router-link>
<router-link to="/lessons" aria-label="备课"><svg width="20" height="20" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M12 7v14"/><path d="M3 18a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1h5a4 4 0 0 1 4 4 4 4 0 0 1 4-4h5a1 1 0 0 1 1 1v13a1 1 0 0 1-1 1h-6a3 3 0 0 0-3 3 3 3 0 0 0-3-3z"/></svg><span class="home-side-label">备课</span></router-link>
<router-link to="/classroom" aria-label="课堂"><svg width="20" height="20" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M2 3h20"/><path d="M21 3v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V3"/><path d="m7 21 5-5 5 5"/></svg><span class="home-side-label">课堂</span></router-link>
<router-link to="/students" aria-label="学生档案"><svg width="20" height="20" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><path d="M16 3.128a4 4 0 0 1 0 7.744"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><circle cx="9" cy="7" r="4"/></svg><span class="home-side-label">学生档案</span></router-link>
<router-link to="/reports" aria-label="课堂报告"><svg width="20" height="20" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M6 22a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h8a2.4 2.4 0 0 1 1.704.706l3.588 3.588A2.4 2.4 0 0 1 20 8v12a2 2 0 0 1-2 2z"/><path d="M14 2v5a1 1 0 0 0 1 1h5"/><path d="M10 9H8"/><path d="M16 13H8"/><path d="M16 17H8"/></svg><span class="home-side-label">课堂报告</span></router-link>
<router-link to="/student-materials" aria-label="学生材料"><svg width="20" height="20" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M12 7v14"/><path d="M3 18a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1h5a4 4 0 0 1 4 4 4 4 0 0 1 4-4h5a1 1 0 0 1 1 1v13a1 1 0 0 1-1 1h-6a3 3 0 0 0-3 3 3 3 0 0 0-3-3z"/></svg><span class="home-side-label">学生材料</span></router-link>
<router-link to="/aac" aria-label="AAC沟通卡"><svg width="20" height="20" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M12 19v3"/><path d="M19 10v2a7 7 0 0 1-14 0v-2"/><rect x="9" y="2" width="6" height="13" rx="3"/></svg><span class="home-side-label">AAC沟通卡</span></router-link>
<div class="home-side-divider"></div>
<router-link to="/knowledge-graph" exact-active-class="active"  aria-label="知识图谱"><svg width="20" height="20" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><rect x="16" y="16" width="6" height="6" rx="1"/><rect x="2" y="16" width="6" height="6" rx="1"/><rect x="9" y="2" width="6" height="6" rx="1"/><path d="M5 16v-3a1 1 0 0 1 1-1h12a1 1 0 0 1 1 1v3"/><path d="M12 12V8"/></svg><span class="home-side-label">知识图谱</span></router-link>
</nav>
</aside>
<button class="veil" @click="closeMenu" aria-label="收起菜单"></button>
<header class="app-header">
<button class="icon" id="menu" aria-label="打开导航" aria-controls="side" :aria-expanded="open" @click="open = true"><svg width="20" height="20" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M4 5h16"/><path d="M4 12h16"/><path d="M4 19h16"/></svg></button>
<nav class="header-nav" aria-label="主导航">
<router-link to="/" exact-active-class="selected">工作台</router-link>
<router-link to="/students">学生档案</router-link>
<router-link to="/aac">AAC沟通卡</router-link>
</nav>
<div class="header-account">
<button class="calm-toggle" :aria-pressed="calm" @click="$emit('update:calm', !calm)" ><svg width="16" height="16" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M20.985 12.486a9 9 0 1 1-9.473-9.472c.405-.022.617.46.402.803a6 6 0 0 0 8.268 8.268c.344-.215.825-.004.803.401"/></svg><span>{{ calm ? '低刺激开' : '低刺激' }}</span></button><span class="avatar">师</span><span class="head-name">{{ currentUser?.name || '教师' }}</span>
<button v-if="currentUser" class="icon exit" @click="$emit('logout')" aria-label="退出登录"><svg width="20" height="20" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="m16 17 5-5-5-5"/><path d="M21 12H9"/><path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/></svg></button></div>
</header>
<main class="workspace"><slot /></main>
</div>
    </div>
  </Teleport>
</template>
<style>
body:has(.workspace-design)::after { display: none; }
body:has(.workspace-design[data-locked]) { overflow: hidden; }
</style>
