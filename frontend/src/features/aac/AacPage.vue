<script setup lang="ts">
import { computed, ref, watch } from "vue";
import AppIcon from "../../components/AppIcon.vue";
import materials from "./materials.json";

const selectedId = ref<(typeof materials)[number]["id"]>("core");
const selected = computed(() => materials.find((item) => item.id === selectedId.value)!);
const page = ref<number>(selected.value.startPage);
const query = ref("");
const previewFailed = ref(false);
const pageInfo = computed(() => selected.value.contents[page.value - 1]!);
const matchingPages = computed(() => selected.value.contents
  .map((content, index) => ({ ...content, number: index + 1 }))
  .filter((content) => `${content.title} ${content.description} ${content.words.join(" ")}`.includes(query.value.trim())));

watch([selectedId, page], () => { previewFailed.value = false; });

function goToPage(value: number) {
  page.value = Math.max(1, Math.min(selected.value.pages, value));
}

function selectMaterial(id: (typeof materials)[number]["id"]) {
  selectedId.value = id;
  page.value = selected.value.startPage;
  query.value = "";
}
</script>

<template>
  <div class="aac-page">
    <header class="aac-heading">
      <p class="eyebrow">AAC · 辅助与替代沟通</p>
      <h1>AAC沟通卡</h1>
      
    </header>

    <nav class="aac-categories" aria-label="AAC 资料分类">
      <button
        v-for="item in materials"
        :key="item.id"
        type="button"
        class="aac-category"
        :class="{ selected: selectedId === item.id }"
        :aria-pressed="selectedId === item.id"
        @click="selectMaterial(item.id)"
      >
        <span class="category-icon"><AppIcon :name="item.icon" :size="21" /></span>
        <span class="category-copy">
          <strong>{{ item.title }}</strong>
          
        </span>
        <span class="category-arrow" aria-hidden="true">↗</span>
      </button>
    </nav>

    

    <section class="material-panel" :aria-label="selected.title">
      <div class="material-header">
        <div>
          <h2>{{ selected.title }}</h2>
          
        </div>
        <a class="download" :href="selected.file" :download="selected.filename">↓ 下载 PDF</a>
      </div>
      <div class="contents-panel">
        <label class="word-search">查找本组资料<input v-model="query" type="search" placeholder="输入词项或主题，如：求助、课堂" /></label>
        <nav class="page-tabs" aria-label="资料主题目录">
          <button v-for="content in matchingPages" :key="content.number" type="button"
            :aria-current="page === content.number ? 'page' : undefined"
            :class="{ current: page === content.number }" @click="goToPage(content.number)">
            {{ content.number }} · {{ content.title }}
          </button>
        </nav>
        <p v-if="!matchingPages.length" class="empty-results" role="status">本组没有匹配的词项，请换个词，或切换上方资料分类。</p>
      </div>
      <p class="current-page" aria-live="polite">第 {{ page }} 页 · {{ pageInfo.title }}</p>
      <div class="viewer">
        <a v-if="!previewFailed" :href="`${selected.file}#page=${page}`" target="_blank" rel="noopener" class="preview-link" aria-label="打开当前资料 PDF，可放大或打印">
          <img :key="`${selected.id}-${page}`" :src="selected.previews[page - 1]"
            :alt="`${selected.title}，第 ${page} 页：${pageInfo.title}。${pageInfo.words.length ? pageInfo.words.join('、') : '交流伙伴使用说明：示范、等待、确认表达、回应需要和打印适配。'}`"
            @error="previewFailed = true" />
        </a>
        <p v-else class="preview-error" role="status">预览暂时未能加载，请使用“下载 PDF”或“在新窗口打开”浏览资料。</p>
      </div>
      <div class="viewer-footer">
        <div class="page-controls" aria-label="资料翻页">
          <button type="button" :disabled="page <= 1" @click="goToPage(page - 1)">← 上一页</button>
          <span aria-live="polite">{{ page }} / {{ selected.pages }}</span>
          <button type="button" :disabled="page >= selected.pages" @click="goToPage(page + 1)">下一页 →</button>
        </div>
        <a :href="selected.file" target="_blank" rel="noopener">在新窗口打开 ↗</a>
      </div>
      <p class="credit">
        图形来源 <a :href="selected.source" target="_blank" rel="noopener">ARASAAC ↗</a>
        · Sergio Palao / 阿拉贡政府 · {{ selected.license }} · 中文词项与排版为本项目适配。
        <a href="/aac-materials/README.md" target="_blank" rel="noopener">来源与使用说明 ↗</a>
      </p>
    </section>
  </div>
</template>

<style scoped>
.aac-page { max-width: 1160px; margin: 0 auto 60px; color: #42474b; }
.aac-heading { padding: 28px 0 25px; }
.aac-heading .eyebrow { margin: 0 0 10px; color: #626b72; letter-spacing: .08em; }
.aac-heading h1 { margin: 0; font-size: clamp(28px, 3vw, 38px); font-weight: 650; letter-spacing: -.03em; }
.aac-heading > p:last-child { margin: 10px 0 0; color: #626b72; font-size: 14px; }
.aac-categories { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 14px; }
.aac-category { display: flex; align-items: flex-start; gap: 14px; min-height: 116px; padding: 20px; border: 1px solid #e6e8e8; border-radius: 14px; background: #ffffff; color: #42474b; text-align: left; cursor: pointer; transition: border-color .16s, background .16s; }
.aac-category:hover { border-color: #8c949a; }
.aac-category.selected { border-color: #626b72; background: #f3f4f3; box-shadow: inset 0 0 0 1px #759473; }
.aac-category:focus-visible, .page-controls button:focus-visible, a:focus-visible { outline: 3px solid #8c949a; outline-offset: 3px; }
.category-icon { display: grid; flex: 0 0 40px; width: 40px; height: 40px; place-items: center; border-radius: 11px; background: #f3f4f3; color: #626b72; }
.selected .category-icon { background: #e6e8e8; }
.category-copy { display: grid; gap: 8px; padding-top: 1px; }
.category-copy strong { font-size: 16px; }
.category-copy > span { color: #626b72; font-size: 14px; line-height: 1.5; }
.category-arrow { margin-left: auto; color: #8c949a; }

.contents-panel { padding: 0 26px 16px; }
.word-search { display: flex; flex-wrap: wrap; align-items: center; gap: 12px; color: #626b72; font-size: 14px; }
.word-search input { flex: 1; min-width: 180px; max-width: 380px; padding: 10px 12px; border: 1px solid #c1c7cb; border-radius: 8px; color: #42474b; background: #ffffff; font: inherit; }
.word-search input:focus-visible { outline: 3px solid #8c949a; outline-offset: 2px; }
.page-tabs { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 14px; }
.page-tabs button { padding: 8px 11px; border: 1px solid #e6e8e8; border-radius: 7px; background: #ffffff; color: #304b63; font: inherit; font-size: 14px; cursor: pointer; }
.page-tabs button.current { color: #ffffff; background: #304b63; border-color: #304b63; }
.page-tabs button:focus-visible { outline: 3px solid #8c949a; outline-offset: 2px; }
.current-page { margin: 0; padding: 0 26px 14px; color: #304b63; font-size: 14px; }
.empty-results, .preview-error { color: #626b72; font-size: 14px; line-height: 1.8; }
.material-panel { margin-top: 26px; overflow: hidden; border: 1px solid #e6e8e8; border-radius: 16px; background: #ffffff; }
.material-header { display: flex; align-items: center; justify-content: space-between; gap: 20px; padding: 23px 26px; }
.material-header h2 { margin: 0; font-size: 20px; }

.download { flex: none; padding: 11px 16px; border-radius: 9px; background: #304b63; color: #ffffff; font-size: 14px; font-weight: 600; text-decoration: none; }
.download:hover { background: #304b63; }
.viewer { padding: 22px; background: #f3f4f3; }
.preview-link { display: block; }
.viewer img { display: block; width: 100%; height: auto; border-radius: 5px; background: #ffffff; }
.viewer-footer { display: flex; align-items: center; justify-content: space-between; gap: 16px; padding: 17px 26px; }
.page-controls { display: flex; align-items: center; gap: 18px; }
.page-controls button { padding: 7px 0; border: 0; background: none; color: #304b63; font: inherit; cursor: pointer; }
.page-controls button:disabled { color: #c1c7cb; cursor: default; }
.page-controls span { min-width: 48px; color: #626b72; text-align: center; font-size: 14px; }
.viewer-footer > a, .credit a { color: #626b72; text-decoration: none; }
.viewer-footer > a { font-size: 14px; }
.credit { margin: 0; padding: 0 26px 20px; color: #8c949a; font-size: 14px; line-height: 1.6; }
@media (max-width: 760px) {
  .aac-categories { grid-template-columns: 1fr; gap: 8px; }
  .aac-category { min-height: auto; padding: 14px; }
  .material-header { align-items: flex-start; padding: 18px; }
  .viewer { padding: 10px; }
  .contents-panel { padding: 0 18px 14px; }
  .current-page { padding: 0 18px 12px; }
  .material-header { flex-wrap: wrap; gap: 12px; }
  .viewer-footer { flex-wrap: wrap; padding: 14px 18px; }
  .credit { padding: 0 18px 16px; }
}
</style>
