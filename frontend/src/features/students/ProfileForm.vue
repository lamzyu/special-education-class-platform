<script setup lang="ts">
import { computed, reactive, ref } from "vue";
import { ElMessage } from "element-plus";
import Button from "../../components/Button.vue";
import {
  studentsApi,
  type Student,
  type StudentInput,
} from "../../api/services/students";

const props = defineProps<{ student: Student | null }>();
const emit = defineEmits<{ created: [id: string]; saved: [] }>();

type Strategy = { id: string | null; description: string; trigger: string };
type GoalInput = StudentInput["goals"][number];

const form = reactive({
  name: props.student?.name ?? "",
  goals: (props.student?.goals ?? []).map((goal) => ({ ...goal })) as GoalInput[],
  communication_modes: [...(props.student?.communication_modes ?? ["action"])],
  observed_abilities: (props.student?.observed_abilities ?? []).join("\n"),
  usual_supports: (props.student?.usual_supports ?? []).join("\n"),
  interests: (props.student?.interests ?? []).join("\n"),
  notes: props.student?.notes ?? "",
  birth_date: props.student?.basic_info?.birth_date ?? null,
  grade: props.student?.basic_info?.grade ?? "",
  guardian: props.student?.basic_info?.guardian ?? "",
  diagnosis: props.student?.sensitive?.diagnosis ?? "",
  disability_category: props.student?.sensitive?.disability_category ?? "",
});
const strategies = ref<Strategy[]>(
  (props.student?.support_strategies ?? []).map((item) => ({ ...item })),
);
const sensitiveOpen = ref(false);
const busy = ref(false);
const editing = ref(!props.student);
const modes = [
  { value: "speech", label: "语言" },
  { value: "gesture", label: "手势" },
  { value: "aac", label: "辅助沟通" },
  { value: "action", label: "动作" },
  { value: "other", label: "其他" },
];
const lines = (value: string) =>
  value
    .split("\n")
    .map((item) => item.trim())
    .filter(Boolean);

function buildBody() {
  return {
    name: form.name,
    goals: form.goals,
    communication_modes: form.communication_modes,
    observed_abilities: lines(form.observed_abilities),
    usual_supports: lines(form.usual_supports),
    interests: lines(form.interests),
    notes: form.notes,
    basic_info: {
      birth_date: form.birth_date || null,
      grade: form.grade,
      guardian: form.guardian,
    },
    sensitive: {
      diagnosis: form.diagnosis.trim() || null,
      disability_category: form.disability_category.trim() || null,
    },
    support_strategies: strategies.value.map((item) => ({
      id: item.id,
      description: item.description,
      trigger: item.trigger,
    })),
  };
}
const baseline = ref(JSON.stringify(buildBody()));
const dirty = computed(() => JSON.stringify(buildBody()) !== baseline.value);

async function save(redirect = true) {
  if (!form.name.trim()) {
    ElMessage.warning("请填写姓名");
    return false;
  }
  if (form.goals.some((goal) => !goal.description.trim())) {
    ElMessage.warning("请填写已添加目标的描述");
    return false;
  }
  if (strategies.value.some((item) => !item.description.trim())) {
    ElMessage.warning("请填写应对方法");
    return false;
  }
  busy.value = true;
  try {
    if (props.student) {
      const saved = await studentsApi.update(props.student.id, {
        expected_revision: props.student.revision,
        ...buildBody(),
      });
      form.goals = saved.goals.map((goal) => ({ ...goal }));
      strategies.value = (saved.support_strategies ?? []).map((item) => ({ ...item }));
      baseline.value = JSON.stringify(buildBody());
      ElMessage.success("档案已保存");
      editing.value = false;
      emit("saved");
    } else {
      const created = await studentsApi.create({
        ...(buildBody() as StudentInput),
      });
      baseline.value = JSON.stringify(buildBody());
      ElMessage.success("档案已创建");
      if (redirect) emit("created", created.id);
    }
    return true;
  } catch (e) {
    ElMessage.error((e as Error).message);
    return false;
  } finally {
    busy.value = false;
  }
}
defineExpose({ dirty, save });
</script>
<template>
  <section class="student-profile">
    <div class="profile-actions" v-if="student && !editing"><Button size="sm" icon="edit" @click="editing = true">编辑档案</Button></div>
    <template v-if="student && !editing">
      <section class="group"><h2>基本信息</h2><dl class="facts">
        <div><dt>姓名</dt><dd>{{ student.name }}</dd></div>
        <div v-if="student.basic_info?.birth_date"><dt>出生日期</dt><dd>{{ student.basic_info.birth_date }}</dd></div>
        <div v-if="student.basic_info?.grade"><dt>年级</dt><dd>{{ student.basic_info.grade }}</dd></div>
        <div v-if="student.basic_info?.guardian"><dt>监护人</dt><dd>{{ student.basic_info.guardian }}</dd></div>
      </dl></section>
      <section class="group"><h2>学生学习特点</h2><dl class="facts long">
        <div v-if="student.communication_modes.length"><dt>沟通方式</dt><dd>{{ student.communication_modes.map(value => modes.find(mode => mode.value === value)?.label ?? value).join('、') }}</dd></div>
        <div v-if="student.observed_abilities.length"><dt>已观察能力</dt><dd class="multiline">{{ student.observed_abilities.join('\n') }}</dd></div>
        <div v-if="student.interests.length"><dt>兴趣材料</dt><dd class="multiline">{{ student.interests.join('\n') }}</dd></div>
      </dl></section>
      <section class="group"><h2>教学策略</h2><dl class="facts long">
        <div v-if="student.usual_supports.length"><dt>常用方法</dt><dd class="multiline">{{ student.usual_supports.join('\n') }}</dd></div>
        <div v-if="student.support_strategies?.length"><dt>特殊情况及应对</dt><dd><div class="strategy-view" v-for="strategy in student.support_strategies" :key="strategy.id"><span v-if="strategy.trigger">{{ strategy.trigger }}： </span>{{ strategy.description }}</div></dd></div>
      </dl></section>
      <section class="group"><h2>教学目标</h2><div class="record-row" v-for="goal in student.goals" :key="goal.id"><div>{{ goal.description }}</div><div v-if="goal.criterion" class="multiline">{{ goal.criterion }}</div></div></section>
      <section class="group" v-if="student.notes"><h2>教师备注</h2><p class="multiline">{{ student.notes }}</p></section>
      <details class="group" v-if="student.sensitive?.diagnosis || student.sensitive?.disability_category"><summary>敏感信息</summary><dl class="facts"><div v-if="student.sensitive?.disability_category"><dt>残疾类别</dt><dd>{{ student.sensitive.disability_category }}</dd></div><div v-if="student.sensitive?.diagnosis"><dt>诊断名称</dt><dd>{{ student.sensitive.diagnosis }}</dd></div></dl></details>
    </template>
    <el-form v-else label-position="top">
      <section class="group"><h2>基本信息</h2><div class="form-grid">
        <el-form-item label="姓名"><el-input v-model="form.name" /></el-form-item>
        <el-form-item label="出生日期（选填）"><el-date-picker v-model="form.birth_date" type="date" value-format="YYYY-MM-DD" placeholder="2026-12-08" /></el-form-item>
        <el-form-item label="年级（选填）"><el-input v-model="form.grade" /></el-form-item>
        <el-form-item label="监护人（选填）"><el-input v-model="form.guardian" /></el-form-item>
      </div></section>
      <section class="group"><h2>学生学习特点</h2>
        <el-form-item label="沟通方式（选填）"><el-checkbox-group v-model="form.communication_modes"><el-checkbox v-for="mode in modes" :key="mode.value" :value="mode.value">{{ mode.label }}</el-checkbox></el-checkbox-group></el-form-item>
        <el-form-item label="已观察能力（选填，每行一项）"><el-input v-model="form.observed_abilities" type="textarea" :rows="3" /></el-form-item>
        <el-form-item label="兴趣材料（选填，每行一项）"><el-input v-model="form.interests" type="textarea" :rows="3" /></el-form-item>
      </section>
      <section class="group"><h2>教学策略</h2>
        <el-form-item label="常用方法（选填，每行一项）"><el-input v-model="form.usual_supports" type="textarea" :rows="3" /></el-form-item>
        <h3>特殊情况及应对</h3>
        <div v-for="(strategy, index) in strategies" :key="strategy.id || index" class="record-row">
          <div class="row-heading"><strong>情况 {{ index + 1 }}</strong><Button size="sm" variant="quiet" @click="strategies.splice(index, 1)">移除</Button></div>
          <el-form-item label="特殊情况（选填）"><el-input v-model="strategy.trigger" /></el-form-item>
          <el-form-item label="应对方法"><el-input v-model="strategy.description" type="textarea" :rows="2" /></el-form-item>
        </div><Button size="sm" variant="ghost" @click="strategies.push({ id: null, description: '', trigger: '' })">添加情况</Button>
      </section>
      <section class="group"><h2>教学目标</h2>
        <div v-for="(goal, index) in form.goals" :key="goal.id || index" class="record-row">
          <div class="row-heading"><strong>目标 {{ index + 1 }}</strong><Button size="sm" variant="quiet" @click="form.goals.splice(index, 1)">移除</Button></div>
          <el-form-item label="目标描述"><el-input v-model="goal.description" /></el-form-item>
          <el-form-item label="观察或达成标准（选填）"><el-input v-model="goal.criterion" type="textarea" :rows="4" /></el-form-item>
        </div><Button size="sm" variant="ghost" @click="form.goals.push({ id: null, description: '', criterion: null })">添加目标</Button>
      </section>
      <section class="group"><h2>教师备注</h2><el-form-item label="备注（选填）"><el-input v-model="form.notes" type="textarea" :rows="3" /></el-form-item></section>
      <details class="group" :open="sensitiveOpen" @toggle="sensitiveOpen = ($event.target as HTMLDetailsElement).open"><summary>敏感信息</summary>
        <el-form-item label="残疾类别（选填）"><el-input v-model="form.disability_category" /></el-form-item>
        <el-form-item label="诊断名称（选填）"><el-input v-model="form.diagnosis" /></el-form-item>
      </details>
      <div class="profile-actions bottom"><Button variant="primary" :loading="busy" @click="save()">保存档案</Button></div>
    </el-form>
  </section>
</template>
<style scoped>
.student-profile { max-width: 960px; color: #262626; font-size: 16px; }
.profile-actions { display: flex; justify-content: flex-end; padding-top: 24px; }
.student-profile .group { padding: 32px 0 !important; margin: 0 !important; border-bottom: 1px solid #c4c7ca !important; }
.group h2, .group summary { margin: 0 0 24px; text-align: center; font-size: 20px; font-weight: 600; color: #171717; }
.group h3 { margin: 24px 0 16px; font-size: 16px; }
.group summary { cursor: pointer; }
.form-grid, .facts { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 24px 32px; }
.facts { margin: 0; } .facts.long { grid-template-columns: 1fr; }
.facts div { min-width: 0; } .facts dt { color: #666; margin-bottom: 8px; }
.facts dd { margin: 0; overflow-wrap: anywhere; } .multiline { white-space: pre-wrap; overflow-wrap: anywhere; }
.strategy-view + .strategy-view, .record-row + .record-row { margin-top: 16px; }
.record-row { padding: 16px 0; border-bottom: 1px solid #e5e5e5; }
.row-heading { display: flex; align-items: center; justify-content: space-between; margin-bottom: 8px; }
.student-profile :deep(.el-form-item) { margin-bottom: 24px; }
.student-profile :deep(.el-form-item__label) { font-size: 16px; }
.student-profile :deep(.el-input__wrapper), .student-profile :deep(.el-textarea__inner) { box-shadow: none; border: 1px solid #d4d4d4; }
.student-profile :deep(.el-date-editor) { width: 100%; }
@media (max-width: 640px) { .form-grid, .facts { grid-template-columns: 1fr; } }
</style>
