<script setup lang="ts">
import { onMounted, ref } from "vue";
import { useRouter } from "vue-router";
import Button from "../../components/Button.vue";
import { ElMessage } from "element-plus";
import { studentsApi, type Student } from "../../api/services/students";

const router = useRouter();

const students = ref<Student[]>([]);
const busy = ref(false);

async function load() {
  try {
    students.value = (await studentsApi.list()).items;
  } catch (e) {
    ElMessage.error((e as Error).message);
  }
}

async function createStudent() {
  await router.push("/students/new");
}

onMounted(load);
</script>
<template>
  <div class="page-title">
    <div>
      <router-link to="/" class="back-link">← 返回工作台</router-link>
      <span class="stage-tag stage-blue">学生 · 档案</span>
      <h1>学生档案</h1>
      
    </div>
    <Button variant="secondary" :loading="busy" @click="createStudent">新建学生</Button>
  </div>
  
  <section>
    <h2>学生名单</h2>
    <el-empty v-if="!students.length" description="暂无学生档案" />
    <button
      v-for="student in students"
      :key="student.id"
      class="list-row"
      @click="$router.push({ path: `/students/${student.id}` })"
    >
      <strong>{{ student.name }}</strong>
      <span>{{ student.interests.join(" · ") || "尚未填写兴趣材料" }}</span>
    </button>
  </section>
</template>
