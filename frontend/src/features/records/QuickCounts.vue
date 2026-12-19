<script setup lang="ts">
import { emptyCounts, type Counts } from "./counts";
const counts = defineModel<Counts>({ required: true });
const buttons = [
  ["independent", "独立完成 +1"],
  ["prompted", "提示后完成 +1"],
  ["not_completed", "未完成 +1"],
] as const;
</script>
<template>
  <div class="quick-counts">
    <h3>快捷计数</h3>
    <div class="counter-actions">
      <button v-for="[key, label] in buttons" :key="key" type="button" class="small-button" @click="counts[key] += 1">{{ label }}</button>
      <button type="button" class="small-button" @click="counts = emptyCounts()">清空</button>
    </div>
  </div>
</template>
