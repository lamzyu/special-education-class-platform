<script setup lang="ts">
import { computed, nextTick, onMounted, onUnmounted, ref } from "vue";

import { articles } from "./homeArticles";

import dttCover from "./articles/dtt-4.jpeg";
import emtCover from "./articles/emt-2.webp";
import pecsCover from "./articles/pecs-2.jpeg";
import manualCover from "./articles/dtt-1.jpeg";

const covers: Record<string, string> = {
  dtt: dttCover, emt: emtCover, pecs: pecsCover, manual: manualCover,
};
const pos = ref(0);
const item = computed(() => articles[pos.value]);
// 窄屏优先在词组之间换行，缩写跟随对应的中文名称。
const titleParts = computed(() => item.value.title.split(/(?=自然情境|教学 EMT|沟通系统|使用手册)/u));
const articleLink = computed(() => ({ name: "home-article", params: { slug: item.value.slug } }));
const backward = ref(false);
let origin: number[] | null = null;
let block = 0;

function slide(i: number) {
  if (i === pos.value) return;
  backward.value = i < pos.value;
  pos.value = (i + articles.length) % articles.length;
}
function stepByKey(e: KeyboardEvent, offset: number) {
  slide(pos.value + offset);
  const button = e.target;
  if (button instanceof HTMLElement && button.matches(".shelf-pick")) {
    const nav = button.parentElement;
    nextTick(() => nav?.querySelector<HTMLButtonElement>('[aria-pressed="true"]')?.focus());
  }
}
function startSwipe(e: PointerEvent) {
  if (e.isPrimary && e.button === 0) origin = [e.clientX, e.clientY];
}
function cancelSwipe() { origin = null; }
function endSwipe(e: PointerEvent) {
  if (!origin) return;
  const dx = e.clientX - origin[0], dy = e.clientY - origin[1];
  origin = null;
  if (Math.abs(dx) > 48 && Math.abs(dx) > Math.abs(dy) * 1.3) {
    slide(pos.value + (dx < 0 ? 1 : -1));
    block = performance.now() + 260;
  }
}
function blockClick(e: MouseEvent) {
  if (performance.now() < block && e.detail) {
    e.preventDefault();
    e.stopPropagation();
  }
}
onMounted(() => {
  window.addEventListener("pointercancel", cancelSwipe);
  window.addEventListener("pointerup", endSwipe);
});
onUnmounted(() => {
  window.removeEventListener("pointercancel", cancelSwipe);
  window.removeEventListener("pointerup", endSwipe);
});
</script>
<template>
<div class="spot" @keydown.left.prevent="stepByKey($event, -1)" @keydown.right.prevent="stepByKey($event, 1)" @pointerdown="startSwipe" @click.capture="blockClick"><svg class="chalk" viewBox="0 0 1152 328" preserveAspectRatio="none" aria-hidden="true" focusable="false">
<defs>
<pattern id="paperpoints" width="16" height="16" patternUnits="userSpaceOnUse"><circle cx="8" cy="8" r="1.25" fill="currentColor"/></pattern>
<pattern id="rulelines" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(34)"><path d="M0 0V8" stroke="currentColor" stroke-width="1.5"/></pattern>
</defs>
<g fill="currentColor">
<path opacity=".052" d="M624 289A258 258 0 0 1 1140 289Z"/>
<path opacity=".054" d="M1016 289L1088 144H1152V289Z"/>
<path opacity=".14" fill="url(#rulelines)" d="M560 289L657 122L754 289Z"/>
<path opacity=".21" fill="url(#paperpoints)" d="M998 48H1152V146H998Z"/>
<circle cx="502" cy="168" r="40" opacity=".052"/>
<path fill="none" stroke="currentColor" stroke-width="1.6" opacity=".19" d="M522 212h64v-64h-64Z"/>
<path d="M454 72h76v40h-76Z" fill="url(#paperpoints)" opacity=".22"/>
<path d="M0 30H112V0H0Z" fill="url(#paperpoints)" opacity=".15"/>
</g>
</svg>
<section class="reading-shelf" aria-label="教学文章与使用手册" aria-roledescription="轮播">
  <div class="shelf-window">
    <router-link :to="articleLink" class="shelf-link" aria-live="polite" aria-atomic="true" :aria-label="item.title" draggable="false">
      <Transition :name="backward ? 'shelf-prev' : 'shelf-next'">
        <div :key="item.slug" class="shelf-page" :data-cover="item.slug">
          <div class="shelf-cover">
            <img :src="covers[item.slug]" alt="" draggable="false" />
          </div>
          <div class="shelf-copy">
            <h2><span v-for="(part, index) in titleParts" :key="index">{{ part }}</span></h2>
            <span class="shelf-read">
              {{ item.manual ? "查看手册" : "阅读文章" }}
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor"
                stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                <path d="M4 12h16m-6-6 6 6-6 6"/>
              </svg>
            </span>
          </div>
        </div>
      </Transition>
    </router-link>
    <div class="shelf-nav" role="group" aria-label="切换文章">
      <button v-for="(article, index) in articles" :key="article.slug" type="button"
        class="shelf-pick" :aria-label="article.title" :aria-pressed="pos === index"
        @click="slide(index)"></button>
    </div>
  </div>
</section>
<figure class="main-art"><svg class="chalk" viewBox="0 0 1152 328" preserveAspectRatio="none" aria-hidden="true" focusable="false">
<defs>
<pattern id="paperpointsM" width="16" height="16" patternUnits="userSpaceOnUse"><circle cx="8" cy="8" r="1.25" fill="currentColor"/></pattern>
<pattern id="rulelinesM" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(34)"><path d="M0 0V8" stroke="currentColor" stroke-width="1.5"/></pattern>
</defs>
<g fill="currentColor">
<path opacity=".052" d="M624 289A258 258 0 0 1 1140 289Z"/>
<path opacity=".054" d="M1016 289L1088 144H1152V289Z"/>
<path opacity=".14" fill="url(#rulelinesM)" d="M560 289L657 122L754 289Z"/>
<path opacity=".21" fill="url(#paperpointsM)" d="M998 48H1152V146H998Z"/>
<circle cx="502" cy="168" r="40" opacity=".052"/>
<path fill="none" stroke="currentColor" stroke-width="1.6" opacity=".19" d="M522 212h64v-64h-64Z"/>
<path d="M454 72h76v40h-76Z" fill="url(#paperpointsM)" opacity=".22"/>
<path d="M0 30H112V0H0Z" fill="url(#paperpointsM)" opacity=".15"/>
</g>
</svg><img src="./classroom-art.png" alt="" draggable="false"></figure></div>
</template>
