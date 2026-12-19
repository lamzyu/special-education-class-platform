<script setup lang="ts">
import type { PreparationSession } from "../../api/services/preparation";
import Button from "../../components/Button.vue";

defineProps<{ session: PreparationSession; busy: boolean; error: string }>();
const text = defineModel<string>({ required: true });
const emit = defineEmits<{
  send: [message: string];
  summarize: [];
  retry: [id: string];
  back: [];
}>();
function send() {
  const message = text.value.trim();
  if (!message) return;
  emit("send", message);
}
</script>

<template>
  <section>
    <h2>与 Agent 对话</h2>
    <div class="chat-history" aria-live="polite">
      <template v-for="item in session.interactions" :key="item.id">
        <template v-if="item.stage === 'chat'">
          <article class="chat-message teacher"><strong>教师</strong><p>{{ item.message }}</p></article>
          <article v-if="item.reply" class="chat-message"><strong>Agent</strong><p>{{ item.reply }}</p></article>
        </template>
        <p v-if="item.status === 'pending'" class="subtle">正在处理，请稍候…</p>
        <p v-if="item.status === 'failed'" class="inline-error">
          {{ item.error?.message || '本次请求未完成' }}
          <Button size="sm" variant="ghost" :disabled="busy" @click="emit('retry', item.id)">重试</Button>
        </p>
      </template>
      <p v-if="!session.interactions.length" class="subtle">可以从课堂目标、学生情况或活动想法开始。</p>
    </div>
    <p v-if="error" class="inline-error" role="alert">{{ error }}</p>
    <el-input v-model="text" :disabled="busy" type="textarea" :rows="4" maxlength="6000" aria-label="备课对话内容"
      placeholder="输入想讨论的教学内容" />
    <div class="chat-actions">
      <Button variant="primary" :disabled="busy || !text.trim()" @click="send">发送</Button>
      <Button variant="secondary" :disabled="busy" @click="emit('summarize')">整理教学内容</Button>
      <Button variant="ghost" @click="emit('back')">返回备课</Button>
    </div>
  </section>
</template>

<style scoped>
.chat-history { display: grid; gap: 12px; margin: 20px 0; }
.chat-message { padding: 15px 18px; border-radius: 12px; background: #f3f4f3; }
.chat-message.teacher { background: #f3f4f3; }
.chat-message p { white-space: pre-wrap; margin: 6px 0 0; }
.chat-actions { display: flex; flex-wrap: wrap; gap: 12px; margin-top: 16px; }
</style>
