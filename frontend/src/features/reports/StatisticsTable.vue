<script setup lang="ts">
import { computed, ref } from "vue";
import type { StatisticsRow } from "../../api/services/statistics";
import type { Lesson } from "../../api/services/lessons";
import type { Student } from "../../api/services/students";
import { countFields } from "../records/counts";
import Button from "../../components/Button.vue";

const props = defineProps<{
  rows: StatisticsRow[];
  lesson: Lesson;
  students: Student[];
}>();
const evidence = ref<StatisticsRow>();
const visibleCountFields = computed(() => countFields.filter(([key]) =>
  ["independent", "prompted", "not_completed"].includes(key) || props.rows.some((row) => row.counts[key] > 0),
));
function subject(row: StatisticsRow) {
  return row.subject.type === "class"
    ? "整班"
    : row.subject.type === "group"
      ? props.lesson.plan?.groups.find((g) => g.id === row.subject.id)?.label ||
        "小组"
      : props.students.find((s) => s.id === row.subject.id)?.name || "学生";
}
function task(row: StatisticsRow) {
  const t = props.lesson.plan?.activities
    .flatMap((a) => a.tasks)
    .find((t) => t.id === row.task_id);
  return t?.title || "历史任务";
}
</script>
<template>
  <div class="statistics-table">
    
    <p v-if="!rows.length" class="subtle">
      尚无完成情况记录。
    </p>
    <div v-else class="table-scroll">
      <table>
        <thead>
          <tr>
            <th>对象与任务</th>
            <th v-for="[, label] in visibleCountFields" :key="label">{{ label }}</th>
            <th>已知结果</th>
            <th>完成次数</th>
            <th>依据</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="(row, i) in rows" :key="i">
            <td>
              {{ subject(row) }}<br />{{ task(row)
              }}<small
                >
                {{
                  row.step_id
                    ? `步骤 ${
                        lesson.plan?.activities
                          .flatMap((a) => a.tasks)
                          .flatMap((t) => t.steps)
                          .find((s) => s.id === row.step_id)?.order ||
                        "历史步骤"
                      }`
                    : "任务级"
                }}</small
              >
            </td>
            <td v-for="[key] in visibleCountFields" :key="key">
              {{ row.counts[key] }}
            </td>
            <td>{{ row.known_outcome_count }}</td>
            <td>{{ row.completed_count }}</td>
            <td>
              <Button
                variant="ghost"
                size="sm"
                @click="evidence = evidence === row ? undefined : row"
              >
                {{ row.record_ids.length }} 条记录
              </Button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
    <div v-if="evidence" class="record-history">
      <strong>统计依据</strong>
      <p v-for="(id, index) in evidence.record_ids" :key="id">
        <a :href="`#record-${id}`">查看第 {{ index + 1 }} 条记录</a>
      </p>
    </div>
  </div>
</template>
