<script setup lang="ts">
import type { ReportContent } from "../../api/services/reports";
import type { Lesson } from "../../api/services/lessons";
import type { Student } from "../../api/services/students";
const content = defineModel<ReportContent>({ required: true });
defineProps<{ lesson: Lesson; students: Student[]; disabled: boolean }>();
</script>
<template>
  <div class="teacher-report-form">
    <label for="report-overview">本课目标与实际开展</label>
    <el-input id="report-overview" v-model="content.overview" type="textarea" :rows="4" :disabled="disabled" />
    <label for="report-performance">学生表现</label>
    <el-input id="report-performance" v-model="content.student_performance" type="textarea" :rows="4" :disabled="disabled" />
    <label for="report-support">课堂支持与调整</label>
    <el-input id="report-support" v-model="content.classroom_support" type="textarea" :rows="3" :disabled="disabled" />
    <label for="report-next">下一课怎么教</label>
    <el-input id="report-next" v-model="content.next_steps" type="textarea" :rows="3" :disabled="disabled" />
  </div>
</template>
