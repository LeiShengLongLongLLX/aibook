<script setup>
import { ref } from "vue";
import { useRouter } from "vue-router";
import { ElMessage } from "element-plus";
import { useUserStore } from "../store/user";
import { api, clearToken, getToken, setToken } from "../api";

const router = useRouter();
const userStore = useUserStore();

const mode = ref("login");
const loading = ref(false);
const passwordDialog = ref(false);
const changing = ref(false);
const passwordForm = ref({
  employee_no: "",
  current: "",
  next: "",
  repeat: "",
});

const loginForm = ref({ employee_no: "", password: "" });
const registerForm = ref({
  employee_no: "",
  name: "",
  department: "集成电路学院",
  password: "",
  password2: "",
});

async function doLogin() {
  loading.value = true;
  try {
    await userStore.login(loginForm.value.employee_no.trim(), loginForm.value.password);
    await userStore.loadUser();
    router.push("/chat");
  } catch (e) {
    ElMessage.error(e.message || "登录失败");
  } finally {
    loading.value = false;
  }
}

function openChangePassword() {
  passwordForm.value = {
    employee_no: loginForm.value.employee_no.trim(),
    current: loginForm.value.password,
    next: "",
    repeat: "",
  };
  passwordDialog.value = true;
}

async function submitChangePassword() {
  const f = passwordForm.value;
  if (!f.employee_no.trim() || !f.current || !f.next) {
    ElMessage.warning("请填写账号、当前密码和新密码");
    return;
  }
  if (f.next.length < 6) {
    ElMessage.warning("新密码至少 6 位");
    return;
  }
  if (f.next !== f.repeat) {
    ElMessage.warning("两次输入的新密码不一致");
    return;
  }
  changing.value = true;
  const previous = getToken();
  try {
    const data = await api.login(f.employee_no.trim(), f.current);
    setToken(data.access_token);
    await api.changePassword({ current_password: f.current, new_password: f.next });
    clearToken();
    if (previous) setToken(previous);
    loginForm.value.employee_no = f.employee_no.trim();
    loginForm.value.password = "";
    passwordDialog.value = false;
    ElMessage.success("密码已修改，请用新密码登录");
  } catch (e) {
    if (previous) setToken(previous);
    else clearToken();
    ElMessage.error(e.message || "修改失败");
  } finally {
    changing.value = false;
  }
}

async function doRegister() {
  const f = registerForm.value;
  if (!f.employee_no.trim() || !f.name.trim() || !f.password) {
    ElMessage.warning("请填写账号、姓名和密码");
    return;
  }
  if (f.password.length < 6) {
    ElMessage.warning("密码至少 6 位");
    return;
  }
  if (f.password !== f.password2) {
    ElMessage.warning("两次输入的密码不一致");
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
    ElMessage.success("注册成功，请登录（新账号为普通账户）");
  } catch (e) {
    ElMessage.error(e.message || "注册失败");
  } finally {
    loading.value = false;
  }
}

</script>

<template>
  <div class="login-wrap">
    <el-card class="login-card">
      <template #header>
        <div class="login-title">会议室智能预约助手</div>
      </template>
      <el-tabs v-model="mode" stretch>
        <el-tab-pane label="登录" name="login">
          <el-form label-position="top" @submit.prevent>
            <el-form-item label="账号">
              <el-input v-model="loginForm.employee_no" placeholder="学号/工号" @keyup.enter="doLogin" />
            </el-form-item>
            <el-form-item label="密码" class="password-item">
              <el-input
                v-model="loginForm.password"
                type="password"
                show-password
                placeholder="密码"
                @keyup.enter="doLogin"
              />
              <button type="button" class="change-password" @click="openChangePassword">修改密码</button>
            </el-form-item>
            <el-button type="primary" :loading="loading" style="width: 100%" @click="doLogin">
              登录
            </el-button>
          </el-form>
        </el-tab-pane>

        <el-tab-pane label="注册" name="register">
          <el-form label-position="top" @submit.prevent>
            <el-form-item label="账号">
              <el-input v-model="registerForm.employee_no" placeholder="学号/工号" />
            </el-form-item>
            <el-form-item label="姓名">
              <el-input v-model="registerForm.name" placeholder="真实姓名" />
            </el-form-item>
            <el-form-item label="部门">
              <el-input v-model="registerForm.department" />
            </el-form-item>
            <el-form-item label="密码">
              <el-input v-model="registerForm.password" type="password" show-password placeholder="至少 6 位" />
            </el-form-item>
            <el-form-item label="确认密码">
              <el-input v-model="registerForm.password2" type="password" show-password />
            </el-form-item>
            <el-button type="primary" :loading="loading" style="width: 100%" @click="doRegister">
              注册账户
            </el-button>
          </el-form>
        </el-tab-pane>
      </el-tabs>
    </el-card>

    <el-dialog v-model="passwordDialog" title="修改密码" width="420px">
      <el-form label-position="top" @submit.prevent>
        <el-form-item label="账号">
          <el-input v-model="passwordForm.employee_no" placeholder="学号/工号" />
        </el-form-item>
        <el-form-item label="当前密码">
          <el-input v-model="passwordForm.current" type="password" show-password placeholder="请输入当前密码" />
        </el-form-item>
        <el-form-item label="新密码">
          <el-input v-model="passwordForm.next" type="password" show-password placeholder="至少 6 位" />
        </el-form-item>
        <el-form-item label="确认新密码">
          <el-input v-model="passwordForm.repeat" type="password" show-password placeholder="再次输入新密码" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="passwordDialog = false">取消</el-button>
        <el-button type="primary" :loading="changing" @click="submitChangePassword">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.login-wrap {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 24px;
  background: #f3f6fb;
}
.login-card {
  width: min(420px, 100%);
}
.login-title {
  text-align: center;
  font-size: 18px;
  font-weight: 700;
  color: #1f6feb;
}
.password-item :deep(.el-form-item__content) {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
}
.password-item :deep(.el-input) {
  width: 100%;
}
.change-password {
  display: inline-block;
  margin-top: 6px;
  padding: 0;
  border: 0;
  background: none;
  font-size: 12px;
  line-height: 1.4;
  color: #909399;
  cursor: pointer;
}
.change-password:hover {
  color: #1f6feb;
}
</style>
