<script setup>
import { ref } from "vue";
import { useRouter } from "vue-router";
import { api, setToken, setUserCache } from "../api";

const router = useRouter();
const emit = defineEmits(["authed"]);

const mode = ref("login"); // login | register | password
const error = ref("");
const success = ref("");
const loading = ref(false);

const loginForm = ref({
  employee_no: "SE2622006",
  password: "123456",
});

const registerForm = ref({
  employee_no: "",
  name: "",
  department: "集成电路学院",
  password: "",
  password2: "",
});

const passwordForm = ref({
  employee_no: "SE2622006",
  old_password: "",
  new_password: "",
  new_password2: "",
});

function switchMode(next) {
  mode.value = next;
  error.value = "";
  success.value = "";
}

async function doLogin() {
  error.value = "";
  success.value = "";
  loading.value = true;
  try {
    const data = await api.login(loginForm.value.employee_no.trim(), loginForm.value.password);
    setToken(data.access_token);
    const me = await api.me();
    setUserCache(me);
    emit("authed");
    router.push("/chat");
  } catch (e) {
    error.value = e.message || "登录失败";
  } finally {
    loading.value = false;
  }
}

async function doRegister() {
  error.value = "";
  success.value = "";
  const f = registerForm.value;
  if (!f.employee_no.trim() || !f.name.trim() || !f.password) {
    error.value = "请填写账号、姓名和密码";
    return;
  }
  if (f.password.length < 6) {
    error.value = "密码至少 6 位";
    return;
  }
  if (f.password !== f.password2) {
    error.value = "两次输入的密码不一致";
    return;
  }
  loading.value = true;
  try {
    await api.register({
      employee_no: f.employee_no.trim(),
      name: f.name.trim(),
      department: f.department.trim() || "集成电路学院",
      password: f.password,
    });
    loginForm.value.employee_no = f.employee_no.trim();
    loginForm.value.password = "";
    mode.value = "login";
    error.value = "";
    success.value = "注册成功，请登录（新账号为普通账户）";
  } catch (e) {
    error.value = e.message || "注册失败";
  } finally {
    loading.value = false;
  }
}

async function doChangePassword() {
  error.value = "";
  success.value = "";
  const f = passwordForm.value;
  if (!f.employee_no.trim() || !f.old_password || !f.new_password) {
    error.value = "请填写完整信息";
    return;
  }
  if (f.new_password.length < 6) {
    error.value = "新密码至少 6 位";
    return;
  }
  if (f.new_password !== f.new_password2) {
    error.value = "两次输入的新密码不一致";
    return;
  }
  loading.value = true;
  try {
    const res = await api.changePassword({
      employee_no: f.employee_no.trim(),
      old_password: f.old_password,
      new_password: f.new_password,
    });
    success.value = res.message || "密码已修改";
    passwordForm.value.old_password = "";
    passwordForm.value.new_password = "";
    passwordForm.value.new_password2 = "";
    loginForm.value.employee_no = f.employee_no.trim();
    loginForm.value.password = "";
    mode.value = "login";
  } catch (e) {
    error.value = e.message || "修改失败";
  } finally {
    loading.value = false;
  }
}
</script>

<template>
  <div class="login-wrap">
    <div class="panel login-card">
      <h2>AIBook 会议室预约</h2>
      <p class="muted">进入系统前请先登录。普通账户可预约；管理员可维护会议室。</p>

      <div class="auth-tabs">
        <button class="tab" :class="{ active: mode === 'login' }" @click="switchMode('login')">登录</button>
        <button class="tab" :class="{ active: mode === 'register' }" @click="switchMode('register')">注册</button>
        <button class="tab" :class="{ active: mode === 'password' }" @click="switchMode('password')">修改密码</button>
      </div>

      <template v-if="mode === 'login'">
        <div class="field">
          <label>账号</label>
          <input v-model="loginForm.employee_no" placeholder="如 SE2622006" @keyup.enter="doLogin" />
        </div>
        <div class="field">
          <label>密码</label>
          <input v-model="loginForm.password" type="password" @keyup.enter="doLogin" />
        </div>
        <button class="btn" :disabled="loading" @click="doLogin">
          {{ loading ? "登录中..." : "登录" }}
        </button>
        <p class="muted" style="margin-top: 12px">
          初始普通账号：<b>SE2622006</b> / 123456<br />
          管理员账号：<b>ADMIN001</b> / 123456
        </p>
      </template>

      <template v-else-if="mode === 'register'">
        <div class="field">
          <label>账号</label>
          <input v-model="registerForm.employee_no" placeholder="学号/工号" />
        </div>
        <div class="field">
          <label>姓名</label>
          <input v-model="registerForm.name" placeholder="真实姓名" />
        </div>
        <div class="field">
          <label>部门</label>
          <input v-model="registerForm.department" />
        </div>
        <div class="field">
          <label>密码</label>
          <input v-model="registerForm.password" type="password" placeholder="至少 6 位" />
        </div>
        <div class="field">
          <label>确认密码</label>
          <input v-model="registerForm.password2" type="password" />
        </div>
        <button class="btn" :disabled="loading" @click="doRegister">
          {{ loading ? "提交中..." : "注册普通账户" }}
        </button>
        <p class="muted" style="margin-top: 12px">注册账号默认为普通账户，无会议室后台修改权限。</p>
      </template>

      <template v-else>
        <div class="field">
          <label>账号</label>
          <input v-model="passwordForm.employee_no" />
        </div>
        <div class="field">
          <label>原密码</label>
          <input v-model="passwordForm.old_password" type="password" />
        </div>
        <div class="field">
          <label>新密码</label>
          <input v-model="passwordForm.new_password" type="password" placeholder="至少 6 位" />
        </div>
        <div class="field">
          <label>确认新密码</label>
          <input v-model="passwordForm.new_password2" type="password" />
        </div>
        <button class="btn" :disabled="loading" @click="doChangePassword">
          {{ loading ? "提交中..." : "确认修改" }}
        </button>
      </template>

      <div class="error" v-if="error">{{ error }}</div>
      <div class="ok" v-if="success">{{ success }}</div>
    </div>
  </div>
</template>
