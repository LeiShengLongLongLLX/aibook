<script setup>
import { ref } from "vue";
import { useRouter } from "vue-router";
import { api, setToken } from "../api";

const router = useRouter();
const employeeNo = ref("E001");
const password = ref("123456");
const error = ref("");
const loading = ref(false);

async function submit() {
  error.value = "";
  loading.value = true;
  try {
    const data = await api.login(employeeNo.value.trim(), password.value);
    setToken(data.access_token);
    router.push("/chat");
  } catch (e) {
    error.value = e.message || "登录失败";
  } finally {
    loading.value = false;
  }
}
</script>

<template>
  <div class="login-wrap">
    <div class="panel login-card">
      <h2>登录 AIBook Demo</h2>
      <p class="muted">演示账号：E001 / E002 / A001，密码均为 123456</p>
      <div class="field">
        <label>工号</label>
        <input v-model="employeeNo" @keyup.enter="submit" />
      </div>
      <div class="field">
        <label>密码</label>
        <input v-model="password" type="password" @keyup.enter="submit" />
      </div>
      <button class="btn" :disabled="loading" @click="submit">
        {{ loading ? "登录中..." : "登录" }}
      </button>
      <div class="error" v-if="error">{{ error }}</div>
    </div>
  </div>
</template>
