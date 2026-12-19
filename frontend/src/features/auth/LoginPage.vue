<script setup lang="ts">
import { ref } from "vue";
import { useRouter } from "vue-router";
import { auth } from "../../api/services/auth";
import { currentUser } from "../../app/session";
import AppIcon from "../../components/AppIcon.vue";
import Button from "../../components/Button.vue";
const router = useRouter();
const username = ref("teacher");
const password = ref("");
const busy = ref(false);
const error = ref("");
async function login() {
  busy.value = true;
  error.value = "";
  try {
    currentUser.value = (await auth.login(username.value, password.value)).user;
    await router.push("/");
  } catch (e) {
    error.value = (e as Error).message;
  } finally {
    busy.value = false;
  }
}
</script>
<template>
  <main class="sign-in">
    <section class="sign-in-content" aria-labelledby="sign-in-title">
      <div class="sign-in-brand">
        <span class="sign-in-mark"><AppIcon name="leaf" :size="24" /></span>
        <span>特教课堂</span>
      </div>
      <h1 id="sign-in-title">教师登录</h1>
      <el-alert v-if="error" :title="error" type="error" :closable="false" />
      <el-form label-position="top" @submit.prevent="login">
        <el-form-item label="教师账号">
          <el-input v-model="username" autocomplete="username" />
        </el-form-item>
        <el-form-item label="密码">
          <el-input v-model="password" type="password" show-password autocomplete="current-password" />
        </el-form-item>
        <Button native-type="submit" variant="primary" :loading="busy" block>
          登录工作台
        </Button>
      </el-form>
      <p class="sign-in-hint">本地演示 · 账号 teacher / 密码 classroom-demo</p>
    </section>
  </main>
</template>

<style scoped>
:global(.login-shell) {
  display: block;
  width: 100%;
  min-height: 100vh;
  padding: 0;
  background: #eaf2f8;
}
.sign-in {
  display: grid;
  width: 100%;
  min-height: 100vh;
  place-items: center;
  padding: 40px 24px;
  color: #25282b;
  background: #eaf2f8 url("/login-classroom.png?v=8") center / cover no-repeat;
  font-size: 16px;
}
.sign-in-content {
  width: min(100%, 416px);
  margin: 0;
  padding: 40px;
  border: 1px solid #d9e4eb;
  border-radius: 16px;
  background: #ffffff;
  box-shadow: none;
}
.sign-in-brand {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 16px;
  margin-bottom: 40px;
  color: #25282b;
  font-size: 16px;
  font-weight: 600;
  line-height: 24px;
}
.sign-in-mark {
  display: grid;
  width: 40px;
  height: 40px;
  place-items: center;
  border: 1px solid #304b63;
  border-radius: 8px;
  color: #304b63;
}
.sign-in-content h1 {
  margin: 0 0 32px;
  color: #25282b;
  font-family: inherit;
  font-size: 24px;
  font-weight: 650;
  line-height: 32px;
  text-align: center;
  letter-spacing: 0;
}
.sign-in-content :deep(.el-alert) { margin-bottom: 24px; }
.sign-in-content :deep(.el-form-item) { margin-bottom: 24px; }
.sign-in-content :deep(.el-form-item__label) {
  height: auto;
  margin-bottom: 8px;
  padding: 0;
  color: #45484c;
  font-size: 14px;
  line-height: 24px;
}
.sign-in-content :deep(.el-input__wrapper) {
  min-height: 48px;
  padding: 0 16px;
  border: 1px solid #d7d7d7;
  border-radius: 8px;
  background: #ffffff;
  box-shadow: none;
}
.sign-in-content :deep(.el-input__wrapper:hover) { border-color: #929292; }
.sign-in-content :deep(.el-input__wrapper.is-focus) {
  border-color: #304b63;
  outline: 2px solid #304b63;
  outline-offset: 0;
  box-shadow: none;
}
.sign-in-content :deep(.el-input__inner) { color: #25282b; font-size: 16px; }
.sign-in-content :deep(.btn-primary) {
  height: 48px;
  margin-top: 8px;
  border: 1px solid #304b63;
  border-radius: 8px;
  color: #ffffff;
  background: #304b63;
  font-size: 16px;
  font-weight: 600;
  box-shadow: none;
}
.sign-in-content :deep(.btn-primary:hover:not(:disabled)) { background: #243a4c; }
.sign-in-content :deep(.btn-primary:focus-visible) { outline: 2px solid #304b63; outline-offset: 2px; }
.sign-in-hint { margin: 32px 0 0; color: #666666; font-size: 14px; line-height: 24px; text-align: center; }
@media (max-width: 640px) {
  .sign-in { padding: 24px 16px; }
  .sign-in-content { padding: 40px 24px; }
  .sign-in-brand { margin-bottom: 32px; }
}
</style>








