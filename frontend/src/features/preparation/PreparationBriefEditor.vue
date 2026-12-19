<script setup lang="ts">
import { computed } from "vue";
import type { PreparationBrief } from "../../api/services/preparation";
import Button from "../../components/Button.vue";

const brief = defineModel<PreparationBrief>({ required: true });
defineProps<{ busy: boolean; confirmed: boolean; changedContext: boolean; unsavedInputs: boolean; draftConflict: boolean; error: string }>();
const emit = defineEmits<{ confirm: []; complete: []; regenerate: []; back: [] }>();
const fields: { key: keyof PreparationBrief; label: string }[] = [
  { key: "goals", label: "课程目标" },
  { key: "activity", label: "课堂大致安排（选填）" },
  { key: "requirements", label: "课堂要求（选填）" },
  { key: "student_context", label: "学生情况（选填）" },
];
const missing = computed(() => !brief.value.goals.trim());
</script>
<template>
  <section>
    <h2>确认教学内容</h2>
    <p class="subtle">请核对并修改摘要，确认后生成教案。</p>
    <p v-if="missing" class="preview-notice">请填写课程目标。</p>
    <p v-if="changedContext" class="inline-error">课程或学生资料已变化，请重新整理并确认摘要。</p>
    <p v-if="unsavedInputs" class="inline-error">备课描述有未保存的修改，请返回备课并重新整理。</p>
    <p v-if="draftConflict" class="inline-error">请先处理摘要草稿冲突。</p>
    <p v-if="error" class="inline-error" role="alert">{{ error }}</p>
    <div v-for="field in fields" :key="field.key" class="brief-field">
      <label :for="'brief-' + field.key">{{ field.label }}</label>
      <el-input :id="'brief-' + field.key" v-model="brief[field.key]" type="textarea" :rows="2" :disabled="busy" />
    </div>
    <p v-if="confirmed && !changedContext" class="subtle">教学摘要已确认。</p>
    <div class="brief-actions">
      <Button variant="primary" :disabled="busy || changedContext || unsavedInputs || draftConflict || missing" @click="emit('confirm')">确认教学内容</Button>
      
      <Button variant="secondary" :disabled="busy" @click="emit('regenerate')">重新整理</Button>
      <Button variant="ghost" @click="emit('back')">返回备课</Button>
    </div>
  </section>
</template>
<style scoped>
.brief-field { margin: 18px 0; }
.brief-field label { display: block; margin-bottom: 7px; font-weight: 600; }
.brief-actions { display: flex; flex-wrap: wrap; gap: 12px; margin-top: 20px; }
</style>
