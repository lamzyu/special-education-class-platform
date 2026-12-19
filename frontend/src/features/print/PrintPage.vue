<script setup lang="ts">
import { ref, onMounted, computed } from "vue";
import { useRoute } from "vue-router";
import { lessonsApi, type Lesson } from "../../api/services/lessons";
import { reportsApi, type ClassroomReport } from "../../api/services/reports";
import PlanPreview from "../preparation/PlanPreview.vue";
import Button from "../../components/Button.vue";
import BlocksRenderer from "../../components/BlocksRenderer.vue";
import { studentMaterialsApi, type MaterialSet } from "../../api/services/studentMaterials";

const route = useRoute();
const lesson = ref<Lesson>();
const report = ref<ClassroomReport>();
const error = ref("");
const savedMaterials = ref<MaterialSet | null>(null);
const people = computed(() => lesson.value?.student_snapshots || []);
const mode = ref<"plan" | "steps" | "student">(route.query.mode === "student" ? "student" : "plan");
const studentResources = computed(() => {
  return savedMaterials.value?.materials ?? [];
});
const print = () => window.print();
onMounted(async () => {
  try {
    if (route.params.report_id) {
      report.value = await reportsApi.get(String(route.params.report_id));
      lesson.value = await lessonsApi.get(report.value.lesson_id);
    } else lesson.value = await lessonsApi.get(String(route.params.id));
    if (lesson.value) savedMaterials.value = await studentMaterialsApi.forLesson(lesson.value.id);
  } catch (e) {
    error.value = (e as Error).message;
  }
});
</script>
<template>
  <div class="print-toolbar">
    <router-link
      :to="
        lesson ? `/lessons/${lesson.id}/${report ? 'report' : 'prepare'}` : '/'
      "
      >← 返回</router-link
    ><template v-if="!report"
      ><Button variant="secondary" @click="mode = 'plan'">完整教案</Button
      ><Button variant="secondary" @click="mode = 'steps'">教学步骤单</Button>
      <Button variant="secondary" @click="mode = 'student'">学生材料</Button></template
    ><Button variant="primary" @click="print">打印 / 保存 PDF</Button>
  </div>
  <p v-if="error" class="inline-error">{{ error }}</p>
  <article v-if="lesson" class="print-document">
    <p class="eyebrow">
      特教课堂辅助平台 ·
      {{ report ? "课堂报告" : mode === "steps" ? "教学步骤单" : mode === 'student' ? '学生课堂材料' : "教师教案" }}
    </p>
    <h1>{{ lesson.title }}</h1>
    <p v-if="report || mode !== 'student'">
      参与学生：{{ people.map((s) => s.name).join("、") || "未保存历史姓名" }} ·
      教案 v{{ report?.source_plan_version || lesson.plan_version }}
    </p>
    <p v-if="lesson.snapshot_origin === 'migration'" class="subtle">
      档案描述为迁移时基线，此前未保存的历史描述不可还原。
    </p>
    <template v-if="report"
      ><p>
        {{ report.status === "confirmed" ? "已确认" : "草稿" }} ·
        {{ new Date(report.generated_at).toLocaleString("zh-CN") }} · 记录 v{{
          report.source_record_version
        }}
      </p>
      <p v-if="report.is_stale">
        本报告保存后课堂记录已有更正。
      </p>
      <h2>本课目标与实际开展</h2><p class="preserve-lines">{{ report.content.overview }}</p>
      <h2>学生表现</h2><p class="preserve-lines">{{ report.content.student_performance }}</p>
      <h2>课堂支持与调整</h2><p class="preserve-lines">{{ report.content.classroom_support }}</p>
      <h2>下一课怎么教</h2><p class="preserve-lines">{{ report.content.next_steps }}</p>
      </template
    ><PlanPreview
      v-else-if="mode === 'plan' && lesson.plan"
      :plan="lesson.plan"
      :students="people"
    /><template v-else-if="mode === 'student'">
      <article v-for="(resource, index) in studentResources" :key="index">
        <h2>{{ resource.title }}</h2>
        <BlocksRenderer :blocks="resource.blocks" />
      </article>
      <p v-if="!studentResources.length">暂无可用学生材料，请确认教案后按需生成。</p>
    </template><template v-else-if="lesson.plan"
      ><div v-for="a in lesson.plan.activities" :key="a.id">
        <h2>{{ a.order }}. {{ a.title }}</h2>
        <div v-for="t in a.tasks" :key="t.id" class="print-task">
          <h3>{{ t.title }}</h3>
          <p>准备：{{ t.teacher_preparation }}</p>
          <ol>
            <li v-for="s in t.steps" :key="s.id">
              <strong>{{ s.instruction }}</strong>
              <p>
                观察：{{ s.observation_focus }}<br />完成标准：{{
                  s.completion_criterion
                }}
              </p>
            </li>
          </ol>
        </div>
      </div></template
    >
    <p v-else>尚未保存教案。</p>
  </article>
  <p v-else-if="!error">正在读取打印内容…</p>
</template>
