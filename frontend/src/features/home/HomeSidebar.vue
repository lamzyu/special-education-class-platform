<script setup lang="ts">
import AppIcon from "../../components/AppIcon.vue";
function closeAfterMouseLeave(event: MouseEvent) {
  const active = document.activeElement;
  const sidebar = event.currentTarget;
  if (active instanceof HTMLElement && sidebar instanceof HTMLElement && sidebar.contains(active)) active.blur();
}
</script>
<template>
  <aside class="home-sidebar" aria-label="功能导航" @mouseleave="closeAfterMouseLeave">
    <router-link to="/" class="home-side-brand"><span class="home-side-mark"><AppIcon name="book" :size="20" /></span><span class="home-side-label">特教课堂</span></router-link>
    <nav>
      <router-link to="/" exact-active-class="active"><AppIcon name="home" :size="20" /><span class="home-side-label">工作台</span></router-link>
      <router-link to="/lessons"><AppIcon name="book" :size="20" /><span class="home-side-label">备课</span></router-link>
      <router-link to="/classroom"><AppIcon name="classroom" :size="20" /><span class="home-side-label">课堂</span></router-link>
      <router-link to="/students"><AppIcon name="students" :size="20" /><span class="home-side-label">学生档案</span></router-link>
      <router-link to="/reports"><AppIcon name="report" :size="20" /><span class="home-side-label">课堂报告</span></router-link>
      <router-link to="/student-materials"><AppIcon name="book" :size="20" /><span class="home-side-label">学生材料</span></router-link>
      <router-link to="/aac"><AppIcon name="mic" :size="20" /><span class="home-side-label">AAC沟通卡</span></router-link>
      <div class="home-side-divider" />
      <router-link to="/knowledge-graph"><AppIcon name="graph" :size="20" /><span class="home-side-label">知识图谱</span></router-link>
    </nav>
  </aside>
</template>
<style scoped>
.home-sidebar{position:absolute;z-index:10;top:0;bottom:0;left:0;width:72px;min-height:100vh;padding:24px 16px;background:#343434;color:#fff;overflow:hidden;white-space:nowrap;transition:width .18s ease}.home-sidebar:hover,.home-sidebar:focus-within{width:240px;box-shadow:8px 0 24px #00000012}.home-side-brand{display:flex;align-items:center;gap:16px;padding-bottom:24px;color:#fff;font-size:16px;font-weight:700}.home-side-mark{width:40px;height:40px;display:grid;place-items:center;flex:none;border-radius:8px;background:#4b4b4b;color:#fff}.home-side-label{opacity:0;transition:opacity .12s ease}.home-sidebar:hover .home-side-label,.home-sidebar:focus-within .home-side-label{opacity:1}.home-sidebar nav{display:grid;gap:8px}.home-sidebar nav a{display:flex;align-items:center;gap:16px;width:208px;height:40px;padding:0 12px;border-radius:8px;color:#d3d3d3;font-size:16px}.home-sidebar nav a:hover{background:#484848;color:#fff}.home-sidebar nav a.active,.home-sidebar nav a.router-link-active{background:#515151;color:#fff;font-weight:600}.home-side-divider{width:184px;border-top:1px solid #595959;margin:16px 8px}@media(prefers-reduced-motion:reduce){.home-sidebar,.home-side-label{transition:none}}
</style>
