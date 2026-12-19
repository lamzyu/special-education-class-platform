<script setup lang="ts">
import { onBeforeUnmount, onMounted } from "vue";
import { useRoute } from "vue-router";
import { articles } from "./homeArticles";

const route = useRoute();
const article = articles.find(entry => entry.slug === route.params.slug);
const previousTitle = document.title;
onMounted(() => {
  if (article) document.title = article.manual ? article.title : article.title + " · 特教课堂";
});
onBeforeUnmount(() => { document.title = previousTitle; });
</script>

<template>
  <div class="article-reader">
    <router-link to="/" class="prevlink">
      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor"
        stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
        <path d="M19 12H5m7-7-7 7 7 7" />
      </svg>返回工作台
    </router-link>
    <article v-if="article">
      <header class="article-banner">
        <h1>{{ article.title }}</h1>
      </header>
      <div class="article-body">
        <template v-for="(part, i) in article.blocks" :key="i">
          <img v-if="part.kind === 'image'" :src="part.src" :alt="part.alt"
            :loading="i === 0 ? 'eager' : 'lazy'" decoding="async">
          <h2 v-else-if="part.kind === 'h3'">{{ part.text }}</h2>
          <p v-else>{{ part.text }}</p>
        </template>
      </div>
    </article>
    <h1 v-else class="article-banner">找不到这篇文章</h1>
  </div>
</template>
