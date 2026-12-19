<script setup lang="ts">
import type { Material } from "../../api/services/studentMaterials";
import BlocksRenderer from "../../components/BlocksRenderer.vue";

defineProps<{ material: Material; kind: "steps" | "checklist" }>();

function rows(text: string, kind: "steps" | "checklist") {
  return text.split(/\r?\n/).filter((line) => line.trim()).map((line) => {
    if (kind === "steps") return line.replace(/^\s*(?:\d+[.、．)）]|[（(]\d+[)）])\s*/, "");
    return line.replace(/^\s*(?:□|☐|\[\s*\])\s*/, "");
  });
}
</script>

<template>
  <div class="material-content">
    <template v-for="(block, index) in material.blocks" :key="index">
      <div v-if="block.type === 'text' && rows(block.text, kind).length" class="material-table-wrap">
        <table class="material-table">
          <thead>
            <tr v-if="kind === 'steps'"><th scope="col" class="number-column">序号</th><th scope="col">步骤内容</th></tr>
            <tr v-else><th scope="col">检查内容</th><th scope="col" class="check-column">完成</th></tr>
          </thead>
          <tbody>
            <tr v-for="(line, lineIndex) in rows(block.text, kind)" :key="lineIndex">
              <td v-if="kind === 'steps'" class="number-column">{{ lineIndex + 1 }}</td>
              <td class="material-text">{{ line }}</td>
              <td v-if="kind === 'checklist'" class="check-column"><span class="check-box" aria-label="待勾选"></span></td>
            </tr>
          </tbody>
        </table>
      </div>
      <BlocksRenderer v-else-if="block.type !== 'text'" :blocks="[block]" />
    </template>
  </div>
</template>

<style scoped>
.material-content { display: grid; gap: 16px; }
.material-table-wrap { width: 100%; overflow-x: auto; }
.material-table { width: 100%; border-collapse: collapse; table-layout: fixed; background: #fff; color: #42474b; }
.material-table th, .material-table td { border: 1px solid #d9dddf; padding: 16px; text-align: left; line-height: 1.7; vertical-align: middle; }
.material-table th { background: #f3f4f3; color: #304b63; font-weight: 600; }
.material-table .number-column, .material-table .check-column { width: 80px; text-align: center; }
.material-text { white-space: pre-wrap; overflow-wrap: anywhere; }
.check-box { display: inline-block; width: 18px; height: 18px; border: 1px solid #8c949a; vertical-align: middle; }
@media (max-width: 600px) {
  .material-table th, .material-table td { padding: 12px; }
  .material-table .number-column, .material-table .check-column { width: 64px; }
}
@media print {
  .material-table { break-inside: auto; }
  .material-table tr { break-inside: avoid; }
  .material-table th { print-color-adjust: exact; }
}
</style>
