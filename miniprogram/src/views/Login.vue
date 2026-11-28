<script setup>
import { ref } from "vue";
import { useRouter } from "../platform";
import { api, clearToken, setToken, setUserCache } from "../api";
import MiniPassword from "./MiniPassword.vue";
import MiniTabs from "./MiniTabs.vue";

defineOptions({ options: { styleIsolation: "apply-shared" } });

const router = useRouter();
const emit = defineEmits(["authed"]);

const mode = ref("login");
const modes = [{ value: "login", label: "登录" }, { value: "register", label: "注册" }];
const error = ref("");
const success = ref("");
const loading = ref(false);

const loginForm = ref({
  employee_no: "",
  password: "",
});

const registerForm = ref({
  employee_no: "",
  name: "",
  department: "集成电路学院",
  password: "",
  password2: "",
});

function switchMode(next) {
  mode.value = next;
  error.value = "";
  success.value = "";
}

async function doLogin() {
  if (loading.value) return;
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
    clearToken();
    error.value = e.message || "登录失败";
  } finally {
    loading.value = false;
  }
}

async function doRegister() {
  if (loading.value) return;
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
</script>

<template>
  <view class="login-wrap">
    <view class="panel login-card">
      <view class="login-title">会议室智能预约助手</view>
      <MiniTabs :model-value="mode" :items="modes" stretch @update:model-value="switchMode" />

      <template v-if="mode === 'login'">
        <view class="field">
          <view>账号</view>
          <input class="field-input" v-model="loginForm.employee_no" placeholder="学号/工号" confirm-type="go" @confirm="doLogin" />
        </view>
        <view class="field">
          <view>密码</view>
          <MiniPassword v-model="loginForm.password" placeholder="密码" confirm-type="go" @confirm="doLogin" />
        </view>
        <button class="btn full-width" :disabled="loading" @click="doLogin">
          {{ loading ? "登录中..." : "登录" }}
        </button>
      </template>

      <template v-else>
        <view class="field">
          <view>账号</view>
          <input class="field-input" v-model="registerForm.employee_no" placeholder="学号/工号" />
        </view>
        <view class="field">
          <view>姓名</view>
          <input class="field-input" v-model="registerForm.name" placeholder="真实姓名" />
        </view>
        <view class="field">
          <view>部门</view>
          <input class="field-input" v-model="registerForm.department" />
        </view>
        <view class="field">
          <view>密码</view>
          <MiniPassword v-model="registerForm.password" placeholder="至少 6 位" />
        </view>
        <view class="field">
          <view>确认密码</view>
          <MiniPassword v-model="registerForm.password2" />
        </view>
        <button class="btn full-width" :disabled="loading" @click="doRegister">
          {{ loading ? "提交中..." : "注册账户" }}
        </button>
      </template>

      <view class="error" v-if="error">{{ error }}</view>
      <view class="ok" v-if="success">{{ success }}</view>
    </view>
  </view>
</template>
