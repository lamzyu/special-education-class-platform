<script setup lang="ts">
import { computed, nextTick, onMounted, onUnmounted, ref, watch } from "vue";
import { useRoute } from "vue-router";
import sample from "./graph.sample.json";
import type { KnowledgeGraph, GraphNode } from "./graph.types";
import PrepareFromNodeDialog from "./PrepareFromNodeDialog.vue";
import MethodIcon from "./MethodIcon.vue";
import { plot } from "./methodPlot";

const graph = sample as KnowledgeGraph;
const route = useRoute();
const query = ref("");

const nodes = new Map(graph.nodes.map(n => [n.id, n]));
const types = [...new Set(graph.nodes.map(n => n.type))];
const initial = nodes.get(String(route.query.node)) ?? nodes.get("aba") ?? graph.nodes[0];
const focusId = ref(initial.id);
const selected = ref(initial.id);
const expanded = ref(initial.type);
const zoom = ref(1);
const viewport = ref<HTMLElement>();
const mobileBar = ref<HTMLElement>();
const toolbar = ref<HTMLElement>();
const search = ref<HTMLInputElement>();
const directoryOpen = ref(false);
const full = ref(false);
const tab = ref(0);
const hot = ref("");
const width = ref(0);
const height = ref(0);
const collapsed = ref<string[]>([]);
const prepareOpen = ref(false);
const categories = computed(() => types.map(type => ({
  type,
  nodes: graph.nodes.filter(n => n.type === type && (!query.value.trim() ||
    `${n.label} ${n.summary} ${n.type}`.toLowerCase().includes(query.value.trim().toLowerCase()))),
})).filter(group => group.nodes.length));

const focus = computed(() => nodes.get(focusId.value)!);
const current = computed(() => nodes.get(selected.value)!);
function edgesOf(id: string) {
  return graph.edges.filter(e => e.source === id || e.target === id)
    .map(e => ({ ...e, node: nodes.get(e.source === id ? e.target : e.source)! }));
}
const related = computed(() => edgesOf(selected.value));
const layout = computed(() => plot(focus.value, edgesOf(focusId.value), width.value, height.value, full.value, zoom.value));
const accent = computed(() => hot.value || selected.value);
const wires = computed(() => layout.value.wires.slice().sort((a, b) =>
  Number(a.id === accent.value) - Number(b.id === accent.value)));
const pan = computed(() => layout.value.w * layout.value.scale > width.value + 1 ||
  layout.value.H * layout.value.scale > height.value + 1);

function showGraph(node: GraphNode) {
  focusId.value = selected.value = node.id;
  expanded.value = node.type;
  zoom.value = 1;
  tab.value = 0;
  hot.value = "";
  directoryOpen.value = false;
  collapsed.value = [];
  nextTick(() => {
    if (toolbar.value && toolbar.value.getBoundingClientRect().top < 0) toolbar.value.scrollIntoView({ block: "start" });
  });
}
function showRelated(node: GraphNode) {
  query.value = "";
  showGraph(node);
}
function isExpanded(type: string) {
  return query.value.trim() ? !collapsed.value.includes(type) : expanded.value === type;
}
function toggleGroup(type: string) {
  if (!query.value.trim()) expanded.value = expanded.value === type ? "" : type;
  else collapsed.value = isExpanded(type) ? [...collapsed.value, type] : collapsed.value.filter(t => t !== type);
}
watch(query, () => { collapsed.value = []; });
function toggleDir() {
  directoryOpen.value = !directoryOpen.value;
  if (directoryOpen.value) nextTick(() => search.value?.focus());
}
function changeZoom(delta: number) {
  zoom.value = delta ? Math.round(Math.min(2, Math.max(.6, zoom.value + delta)) * 10) / 10 : 1;
  if (!delta) nextTick(center);
}
function zoomed(on: boolean) {
  full.value = on;
  zoom.value = 1;
}
function center() {
  const el = viewport.value;
  if (!el) return;
  el.scrollLeft = Math.max(0, (el.scrollWidth - el.clientWidth) / 2);
  el.scrollTop = layout.value.mobile ? 0 : Math.max(0, (el.scrollHeight - el.clientHeight) / 2);
}
watch(layout, center, { flush: "post" });
let dragGraph: { x: number; y: number; l: number; t: number } | null = null;
function startDrag(ev: PointerEvent) {
  const viewport = ev.currentTarget as HTMLElement;
  if (ev.pointerType !== "mouse" || ev.button || (ev.target as Element).closest(".node") || !pan.value) return;
 if(ev.clientX-viewport.getBoundingClientRect().left>=viewport.clientWidth||ev.clientY-viewport.getBoundingClientRect().top>=viewport.clientHeight)return;
 dragGraph={x:ev.clientX,y:ev.clientY,l:viewport.scrollLeft,t:viewport.scrollTop};
 viewport.setPointerCapture(ev.pointerId);viewport.classList.add('dragging')
}
function moveDrag(ev: PointerEvent) {
  if (!dragGraph) return;
  const el = ev.currentTarget as HTMLElement;
  el.scrollLeft = dragGraph.l + dragGraph.x - ev.clientX;
  el.scrollTop = dragGraph.t + dragGraph.y - ev.clientY;
}
function stopDrag() {
  dragGraph = null;
  viewport.value?.classList.remove("dragging");
}
function changeTab(e: KeyboardEvent, delta: number) {
  tab.value = (tab.value + delta + 4) % 4;
  const tabs = (e.currentTarget as HTMLElement).parentElement!.querySelectorAll("button");
  tabs[tab.value].focus();
}
function resize() {
  if (window.innerWidth > 1000) directoryOpen.value = false;
}
function escape(e: KeyboardEvent) {
  if (e.key === "Escape" && full.value) zoomed(false);
}
let observer: ResizeObserver;
onMounted(() => {
  // 只根据外框排版，避免滚动条改变可用宽度后反复触发重排。
  observer = new ResizeObserver(([entry]) => {
    const box = entry.borderBoxSize[0];
    const style = getComputedStyle(entry.target);
    const horizontal = parseFloat(style.borderLeftWidth) + parseFloat(style.borderRightWidth);
    const vertical = parseFloat(style.borderTopWidth) + parseFloat(style.borderBottomWidth);
    width.value = Math.max(0, Math.floor(box.inlineSize - horizontal));
    height.value = Math.max(0, Math.floor(box.blockSize - vertical));
  });
  observer.observe(viewport.value!, { box: "border-box" });
  window.addEventListener("resize", resize);
  document.addEventListener("keydown", escape);
});
onUnmounted(() => {
  observer.disconnect();
  window.removeEventListener("resize", resize);
  document.removeEventListener("keydown", escape);
});
</script>

<template>
<section class="knowledge">
<div class="khead"><h1>知识图谱</h1>
<router-link class="prevlink" to="/"><svg width="16" height="16" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="m12 19-7-7 7-7"/><path d="M19 12H5"/></svg>返回工作台</router-link></div>
<div class="klayout">
<div ref="mobileBar" style="display:contents"></div>
<aside class="directory" aria-label="教学方法目录" id="directory" :class="{ unfold: directoryOpen }">
<label class="box-search"><svg width="20" height="20" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="m21 21-4.34-4.34"/><circle cx="11" cy="11" r="8"/></svg><input placeholder="搜索方法或关键词" aria-label="搜索方法或关键词" type="search" id="filter" ref="search" v-model="query" @keydown.enter="categories[0] && showGraph(categories[0].nodes[0])" autocomplete="off"></label>
<nav id="methods" aria-label="教学方法">
  <template v-for="group in categories" :key="group.type">
    <button class="group-label" :aria-expanded="isExpanded(group.type)" @click="toggleGroup(group.type)">
      <MethodIcon :category="types.indexOf(group.type)" :size="16" />
      <span>{{ group.type }}</span><svg width="16" height="16" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="m9 18 6-6-6-6"/></svg>
    </button>
    <div class="branch" :hidden="!isExpanded(group.type)">
      <button v-for="n in group.nodes" :key="n.id" class="item-nav" :class="{ active: n.id === focusId }"
        :aria-pressed="n.id === focusId" @click="showGraph(n)">{{ n.label }}</button>
    </div>
  </template>
  <p v-if="!categories.length">没有找到相关方法</p>
</nav>
</aside>
<div id="graphMain" :class="{ zoomed: full }">
<Teleport :to="mobileBar || 'body'" :disabled="!directoryOpen">
<div class="gtoolbar" ref="toolbar"><h2>{{ full ? current.label : '方法关联' }}</h2>
<div class="gtools">
<button class="gpick" :aria-expanded="directoryOpen" @click="toggleDir" aria-controls="directory"><svg width="20" height="20" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M8 5h13"/><path d="M13 12h8"/><path d="M13 19h8"/><path d="M3 10a2 2 0 0 0 2 2h3"/><path d="M3 5v12a2 2 0 0 0 2 2h3"/></svg>教学方法</button>
<div class="zctrl">
<button class="icon" id="minus" :disabled="zoom <= .6" @click="changeZoom(-.1)" aria-label="缩小图谱" title="缩小"><svg width="20" height="20" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12h14"/></svg></button><output id="pct" aria-live="polite">{{ Math.round(100 * zoom) }}%</output>
<button class="icon" id="plus" :disabled="zoom >= 2" @click="changeZoom(.1)" aria-label="放大图谱" title="放大"><svg width="20" height="20" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12h14"/><path d="M12 5v14"/></svg></button>
<button class="icon" id="reset" @click="changeZoom(0)" aria-label="重置缩放" title="重置缩放"><svg width="16" height="16" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/><path d="M3 3v5h5"/></svg></button></div>
<button class="icon" id="full" @click="zoomed(!full)" :title="full ? '退出全屏' : '全屏查看'" :aria-label="full ? '退出全屏' : '全屏查看'"><svg v-if="full" width="16" height="16" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M8 3v3a2 2 0 0 1-2 2H3"/><path d="M21 8h-3a2 2 0 0 1-2-2V3"/><path d="M3 16h3a2 2 0 0 1 2 2v3"/><path d="M16 21v-3a2 2 0 0 1 2-2h3"/></svg><svg v-else width="16" height="16" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M8 3H5a2 2 0 0 0-2 2v3"/><path d="M21 8V5a2 2 0 0 0-2-2h-3"/><path d="M3 16v3a2 2 0 0 0 2 2h3"/><path d="M16 21h3a2 2 0 0 0 2-2v-3"/></svg></button></div></div>
</Teleport>
<section class="viewport" ref="viewport" :class="{ pan }"
  :style="{ height: full ? 'auto' : (layout.H + 2) + 'px', display: 'grid', alignItems: 'center',
    overflow: pan ? 'auto' : 'hidden' }"
  @pointerdown="startDrag" @pointermove="moveDrag" @lostpointercapture="stopDrag" tabindex="0" aria-label="教学方法关系图">
  <svg aria-hidden="true" class="dotfield"><defs><pattern id="gridDots" width="16" height="16" patternUnits="userSpaceOnUse"><circle cx="8" cy="8" r=".85"/></pattern></defs><rect width="100%" height="100%" fill="url(#gridDots)"/></svg>
  <div id="bounds" v-if="width" style="position:relative;overflow:hidden" :style="{
    width: Math.round(layout.w * layout.scale) + 'px', height: Math.round(layout.H * layout.scale) + 'px'
  }">
    <div class="stage" :class="{ compact: layout.compact, stack: layout.mobile }"
      :style="{ width: layout.w + 'px', height: layout.H + 'px', transform: 'scale(' + layout.scale + ')' }">
      <svg id="lines" aria-hidden="true" :viewBox="[0, 0, layout.w, layout.H].join(' ')">
        <g v-for="edge in wires" :key="edge.id" :data-node="edge.id" :class="{ lit: edge.id === accent }">
          <path :d="edge.d" />
          <text :x="edge.tx" :y="edge.ty" text-anchor="middle" dominant-baseline="central">{{ edge.relation }}</text>
        </g>
      </svg>
      <button v-for="b in layout.buttons" :key="b.node.id" class="node" :class="{ root: b.root }"
        :data-id="b.node.id" :aria-label="b.node.label" :aria-pressed="selected === b.node.id"
        :style="{ width: b.w + 'px', minHeight: b.h + 'px', left: b.x + 'px', top: b.y + 'px', transform: 'translateY(-50%)' }"
        @click="selected = b.node.id" @focus="hot = b.node.id" @pointerenter="hot = b.node.id"
        @blur="hot = ''" @pointerleave="hot = ''">
        <MethodIcon :category="types.indexOf(b.node.type)" :size="b.root ? 32 : b.w < 216 ? 20 : 24" />
        <span class="n-copy"><span class="n-name">{{ b.label }}</span><span v-if="b.abbr" class="n-short">{{ b.abbr }}</span></span>
      </button>
    </div>
  </div>
</section>
<section id="facts">
<div class="bar"><h2 id="selected" aria-live="polite">{{ current.label }}</h2>
<div id="detailsAction">
<button id="move" :hidden="focusId === selected" @click="showRelated(current)">以此为中心</button>
<button class="home-primary" id="apply" @click="prepareOpen = true"><svg width="16" height="16" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M13.4 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-7.4"/><path d="M2 6h4"/><path d="M2 10h4"/><path d="M2 14h4"/><path d="M2 18h4"/><path d="M21.378 5.626a1 1 0 1 0-3.004-3.004l-5.01 5.012a2 2 0 0 0-.506.854l-.837 2.87a.5.5 0 0 0 .62.62l2.87-.837a2 2 0 0 0 .854-.506z"/></svg>采用这个方法备课</button></div></div>
<p id="summary">{{ current.summary }}</p>
<div class="detailtab" role="tablist" aria-label="教学方法详情">
<button v-for="(name, i) in ['详细介绍', '实施要点', '相关方法', '内容来源']" :key="name" role="tab"
  :id="'info' + i" :aria-selected="tab === i" :tabindex="tab === i ? 0 : -1" aria-controls="description"
  @click="tab = i" @keydown.left.prevent="changeTab($event, -1)" @keydown.right.prevent="changeTab($event, 1)">{{ name }}</button></div>
<div id="description" role="tabpanel" :aria-labelledby="'info' + tab">
  <template v-if="tab === 0">
    <p>{{ current.detail }}</p>
    <template v-if="current.audience"><h3>适用对象</h3><p>{{ current.audience }}</p></template>
  </template>
  <ul v-else-if="tab === 1"><li v-for="(point, i) in current.points" :key="i">{{ point }}</li></ul>
  <template v-else-if="tab === 2">
    <button v-for="edge in related" :key="edge.node.id" class="rel" @click="showRelated(edge.node)">
      {{ edge.node.label }}<span>{{ edge.relation }}</span><svg width="16" height="16" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="m9 18 6-6-6-6"/></svg>
    </button>
  </template>
  <template v-else>
    <strong>{{ current.source_title }}</strong>
    <p v-if="current.source_locator">{{ current.source_locator }}</p>
    <a v-if="current.source_url" :href="current.source_url" target="_blank" rel="noopener noreferrer" class="footlink">查看来源<svg width="16" height="16" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M15 3h6v6"/><path d="M10 14 21 3"/><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/></svg></a>
  </template>
</div>
</section></div></div>
</section>
<Teleport to="body">
  <PrepareFromNodeDialog :key="current.id" v-model="prepareOpen" :node="current" />
</Teleport>
</template>
