<script setup lang="ts">
import Button from "../../components/Button.vue";

const value = defineModel<string>({ required: true });
defineProps<{ label?: string; textDate?: boolean }>();
</script>
<template>
  <div class="observed-at-field">
    <label
      >{{ label || "发生时间"
      }}<input v-if="textDate"
        v-model="value"
        type="text"
        placeholder="2026-12-08"
        aria-label="记录发生时间" /><el-date-picker v-else
        v-model="value" type="datetime" format="YYYY-MM-DD HH:mm"
        value-format="YYYY-MM-DDTHH:mm:ss" placeholder="2026-12-08 09:00"
        :clearable="false" aria-label="记录发生时间" /></label
    ><Button v-if="value && !textDate" size="sm" variant="quiet" @click="value = ''">使用保存时刻</Button>
  </div>
</template>
