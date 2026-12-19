<script setup lang="ts">
import { countFields, type Counts } from "./counts";
const counts = defineModel<Counts>({ required: true });
const props = defineProps<{ taskOnly?: boolean; native?: boolean }>();
</script>
<template>
  <div class="counts-fields">
    <label v-for="[key, label] in (props.taskOnly ? countFields.filter(([key]) => ['independent', 'prompted', 'not_completed'].includes(key)) : countFields)" :key="key"
      ><span>{{ label }}</span
      ><input v-if="props.native" type="number" min="0" step="1" :value="counts[key]" :aria-label="label" @input="counts[key] = Number(($event.target as HTMLInputElement).value)" />
      <el-input-number v-else
        :model-value="counts[key]"
        @update:model-value="counts[key] = $event ?? 0"
        :min="0"
        :precision="0"
        :aria-label="label"
    /></label>
  </div>
</template>
