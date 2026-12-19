<script setup lang="ts">
import type { Material } from "../../api/services/studentMaterials";
import BlocksRenderer from "../../components/BlocksRenderer.vue";

defineProps<{ material: Material }>();

function lines(text: string) {
  return text.split(/\r?\n/).filter((line) => line.trim());
}
</script>

<template>
  <div class="schedule-content">
    <template v-for="(block, index) in material.blocks" :key="index">
      <ol v-if="block.type === 'text' && lines(block.text).length" class="schedule-list">
        <li v-for="(line, lineIndex) in lines(block.text)" :key="lineIndex" class="schedule-item">
          {{ line }}
        </li>
      </ol>
      <BlocksRenderer v-else-if="block.type !== 'text'" :blocks="[block]" />
    </template>
  </div>
</template>

<style scoped>
.schedule-content { display: grid; gap: 16px; }
.schedule-list { list-style: none; margin: 0 0 0 8px; padding: 0; }
.schedule-item { position: relative; padding: 0 0 32px 32px; border-left: 1px solid #aeb9c1; color: #42474b; font-size: 20px; line-height: 1.7; white-space: pre-wrap; overflow-wrap: anywhere; }
.schedule-item::before { content: ""; position: absolute; top: 0.6em; left: -7px; width: 13px; height: 13px; border: 1px solid #304b63; border-radius: 50%; background: #f8f8f4; }
.schedule-item:last-child { padding-bottom: 0; border-left-color: transparent; }
@media print { .schedule-item { break-inside: avoid; } }
</style>
