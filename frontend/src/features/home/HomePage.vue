<script setup lang="ts">
import LessonSymbol from "./LessonSymbol.vue";
import HomeArticleCarousel from "./HomeArticleCarousel.vue";
import { lessonsApi } from "../../api/services/lessons";
import { computed, onMounted, ref } from "vue";

const recent = ref<Awaited<ReturnType<typeof lessonsApi.list>>["items"]>([]);
const all = ref<Awaited<ReturnType<typeof lessonsApi.list>>["items"]>([]);
const today = computed(() =>
  all.value
    .filter((l) => l.status === "in_progress" || l.status === "ready")
    .sort((a, b) => new Date(b.updated_at).getTime() - new Date(a.updated_at).getTime())
    .slice(0, 6),
);
const error = ref("");
const loading = ref(true);
onMounted(async () => {
  try {
    const owned = (await lessonsApi.list()).items;
    all.value = owned;
    recent.value = owned.slice(0, 3);
  } catch (e) {
    error.value = (e as Error).message;
  } finally {
    loading.value = false;
  }
});
</script>

<template>
<div class="home-dashboard">
<div class="home-intro"><h1>工作台</h1>
<button class="home-primary" @click="$router.push('/lessons')" ><svg width="16" height="16" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12h14"/><path d="M12 5v14"/></svg>新建备课</button></div>

<HomeArticleCarousel />
<div class="home-columns">
<div class="desk-paper" aria-hidden="true">
<svg class="margin-art" width="224" height="664" viewBox="0 0 224 664" focusable="false">
<defs>
<pattern id="desk-dots" width="16" height="16" patternUnits="userSpaceOnUse"><circle cx="8" cy="8" r="1.25" fill="currentColor"/></pattern>
<pattern id="desk-lines" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(36)"><path d="M0 0V8" stroke="currentColor" stroke-width="1.5"/></pattern>
</defs>
<path d="M0 32H96V112H0Z" fill="url(#desk-dots)" opacity=".18"/>
<path d="M0 208A88 88 0 0 1 0 384Z" fill="currentColor" opacity=".044"/>
<path d="M0 272L96 368H0Z" fill="url(#desk-lines)" opacity=".14"/>
<path d="M0 472H56V528H0" stroke="currentColor" fill="none" stroke-width="1.5" opacity=".13"/>
<path d="M8 496H120V576H8Z" fill="url(#desk-dots)" opacity=".14"/>
</svg>
<svg class="outer-art" width="176" height="432" viewBox="0 0 176 432" focusable="false">
<path d="M176 8L72 112H176Z" fill="currentColor" opacity=".045"/>
<path d="M96 64H176V144H96Z" fill="url(#desk-dots)" opacity=".15"/>
<circle cx="176" cy="330" r="80" stroke="currentColor" stroke-width="1.5" fill="none" opacity=".11"/>
<circle cx="176" cy="330" r="56" fill="url(#desk-lines)" opacity=".13"/>
</svg>
</div>
<svg class="desk-book" viewBox="0 0 320 240" aria-hidden="true" focusable="false">
<path d="M48 208a112 112 0 0 1 224 0" fill="currentColor" opacity=".045"/>
<path d="M224 48h88v80h-88Z" fill="url(#desk-dots)" opacity=".22"/>
<path d="M0 128h64v56H0Z" fill="url(#desk-dots)" opacity=".16"/>
<circle cx="120" cy="64" r="32" fill="currentColor" opacity=".10"/>
<path d="M132 122l44-76 44 76Z" fill="url(#desk-lines)" opacity=".31"/>
<path d="M61 88h48v48H61Z" fill="none" stroke="currentColor" stroke-width="2" opacity=".25" transform="rotate(-12 85 112)"/>
<path d="M202 92h40v40h-40Z" fill="currentColor" opacity=".10" transform="rotate(12 222 112)"/>
<g stroke="currentColor" stroke-linejoin="miter" stroke-width="2" stroke-linecap="square">
<path d="M24 208H296" fill="none" opacity=".18"/>
<path d="M48 152h224l16 56H32Z" fill="currentColor" opacity=".09"/>
<path d="M160 161Q118 134 58 141L43 196Q111 186 160 208Q209 186 277 196L262 141Q202 134 160 161Z" fill="var(--desk-bg)" stroke="none"/>
<path d="M160 161Q118 134 58 141L43 196Q111 186 160 208Q209 186 277 196L262 141Q202 134 160 161V208" fill="none" opacity=".30"/>
<path d="M160 196Q124 175 59 180M160 196Q196 175 261 180M160 186Q119 162 62 168M160 186Q201 162 258 168" fill="none" opacity=".13"/>
</g></svg>
<div class="home-main">
<section class="home-section">
<div class="home-heading"><h2>今日课堂</h2>
<router-link to="/classroom">全部课堂 <svg width="16" height="16" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="m9 18 6-6-6-6"/></svg></router-link></div>
<div class="home-list" id="classes">
<p v-if="error" role="alert" class="home-state">{{ error }}</p>
            <p v-else-if="loading" class="home-state">正在读取课堂…</p>
            <p v-else-if="!today.length" class="home-state">暂无进行中或待上的课堂</p>
<button class="home-row" v-for="lesson in today" :key="lesson.id" @click="$router.push(`/lessons/${lesson.id}/classroom`)">
  <LessonSymbol :title="lesson.title" />
  <span class="home-row-content"><strong>{{ lesson.title }}</strong></span>
  <span class="minutes"></span>
  <span class="home-row-status" :class="{ ended: lesson.status === 'completed' }">{{ { draft: "备课中", ready: "待上课", in_progress: "课堂中", completed: "已结束" }[lesson.status] }}</span>
  <span class="home-row-action">进入课堂 <svg width="16" height="16" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12h14"/><path d="m12 5 7 7-7 7"/></svg></span></button>
</div>
</section>
<section class="home-section home-recent">
<div class="home-heading"><h2>最近备课</h2>
<router-link to="/lessons">全部备课 <svg width="16" height="16" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="m9 18 6-6-6-6"/></svg></router-link></div>
<div class="home-list" id="plans">
<p v-if="error" role="alert" class="home-state">{{ error }}</p>
            <p v-else-if="loading" class="home-state">正在读取备课…</p>
            <p v-else-if="!recent.length" class="home-state">暂无备课记录</p>
<button class="home-row" v-for="lesson in recent" :key="lesson.id" @click="$router.push(`/lessons/${lesson.id}/${lesson.status === 'completed' ? 'report' : lesson.status === 'in_progress' ? 'classroom' : 'prepare'}`)">
  <LessonSymbol :title="lesson.title" />
  <span class="home-row-content"><strong>{{ lesson.title }}</strong></span>
  <span class="minutes"></span>
  <span class="home-row-status" :class="{ ended: lesson.status === 'completed' }">{{ { draft: "备课中", ready: "待上课", in_progress: "课堂中", completed: "已结束" }[lesson.status] }}</span>
  <span class="home-row-action">查看 <svg width="16" height="16" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12h14"/><path d="m12 5 7 7-7 7"/></svg></span></button>
</div>
</section>
</div>
<aside class="home-quick"><h2>常用功能</h2>
<nav aria-label="常用功能">
<router-link to="/students"><span class="tile"><svg width="24" height="24" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><path d="M16 3.128a4 4 0 0 1 0 7.744"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><circle cx="9" cy="7" r="4"/></svg></span><strong>学生档案</strong><svg width="16" height="16" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="m9 18 6-6-6-6"/></svg></router-link>
<router-link to="/reports"><span class="tile"><svg width="24" height="24" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M6 22a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h8a2.4 2.4 0 0 1 1.704.706l3.588 3.588A2.4 2.4 0 0 1 20 8v12a2 2 0 0 1-2 2z"/><path d="M14 2v5a1 1 0 0 0 1 1h5"/><path d="M10 9H8"/><path d="M16 13H8"/><path d="M16 17H8"/></svg></span><strong>课堂报告</strong><svg width="16" height="16" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="m9 18 6-6-6-6"/></svg></router-link>
<router-link to="/knowledge-graph" ><span class="tile"><svg width="24" height="24" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><rect x="16" y="16" width="6" height="6" rx="1"/><rect x="2" y="16" width="6" height="6" rx="1"/><rect x="9" y="2" width="6" height="6" rx="1"/><path d="M5 16v-3a1 1 0 0 1 1-1h12a1 1 0 0 1 1 1v3"/><path d="M12 12V8"/></svg></span><strong>知识图谱</strong><svg width="16" height="16" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="m9 18 6-6-6-6"/></svg></router-link>
</nav>
</aside></div></div>
</template>
