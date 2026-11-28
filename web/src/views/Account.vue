<script setup>
import { computed, onMounted, ref } from "vue";
import { ElMessage } from "element-plus";
import { api } from "../api";
import { useUserStore } from "../store/user";

const userStore = useUserStore();
const form = ref({ name: "", phone: "", email: "" });
const saving = ref(false);
const uploading = ref(false);
const passwords = ref({ current: "", next: "", repeat: "" });
const changingPassword = ref(false);
const activeTab = ref("profile");

const user = computed(() => userStore.info);
const avatarSrc = computed(() => user.value?.avatar_url || "/default-avatar.svg");

async function load() {
  try {
    await userStore.loadUser();
    resetForm();
  } catch (e) {
    ElMessage.error(e.message);
  }
}

function resetForm() {
  form.value = {
    name: user.value?.name || "",
    phone: user.value?.phone || "",
    email: user.value?.email || "",
  };
}

async function save() {
  if (!form.value.name.trim()) {
    ElMessage.warning("请填写用户名称");
    return;
  }
  saving.value = true;
  try {
    const updated = await api.updateMe({
      name: form.value.name.trim(),
      phone: form.value.phone.trim(),
      email: form.value.email.trim(),
    });
    userStore.setInfo(updated);
    ElMessage.success("保存成功");
  } catch (e) {
    ElMessage.error(e.message);
  } finally {
    saving.value = false;
  }
}

async function uploadAvatar(options) {
  uploading.value = true;
  try {
    const updated = await api.uploadAvatar(options.file);
    userStore.setInfo(updated);
    ElMessage.success("头像已更新");
  } catch (e) {
    ElMessage.error(e.message);
  } finally {
    uploading.value = false;
  }
}

async function changePassword() {
  const { current, next, repeat } = passwords.value;
  if (!current) {
    ElMessage.warning("请输入当前密码");
    return;
  }
  if (next.length < 6) {
    ElMessage.warning("新密码至少 6 位");
    return;
  }
  if (next !== repeat) {
    ElMessage.warning("两次输入的新密码不一致");
    return;
  }
  changingPassword.value = true;
  try {
    const res = await api.changePassword({ current_password: current, new_password: next });
    passwords.value = { current: "", next: "", repeat: "" };
    ElMessage.success(res.message || "密码已修改");
  } catch (e) {
    ElMessage.error(e.message);
  } finally {
    changingPassword.value = false;
  }
}

onMounted(load);
</script>

<template>
  <el-row :gutter="16">
    <el-col :xs="24" :md="8" style="margin-bottom: 16px">
      <div class="page-card">
        <h3 class="section-title">个人资料</h3>
        <div class="profile-head">
          <el-upload
            :show-file-list="false"
            accept="image/jpeg,image/png,image/gif,image/webp"
            :http-request="uploadAvatar"
            :disabled="uploading"
          >
            <div class="avatar-block">
              <el-avatar :size="100" :src="avatarSrc" />
              <div class="avatar-hint">修改头像</div>
            </div>
          </el-upload>
        </div>
        <el-descriptions :column="1" label-width="90px">
          <el-descriptions-item label="登录名称">{{ user?.employee_no || "-" }}</el-descriptions-item>
          <el-descriptions-item label="手机号码">{{ user?.phone || "-" }}</el-descriptions-item>
          <el-descriptions-item label="所属部门">{{ user?.department || "-" }}</el-descriptions-item>
          <el-descriptions-item label="邮箱地址">{{ user?.email || "-" }}</el-descriptions-item>
        </el-descriptions>
      </div>
    </el-col>

    <el-col :xs="24" :md="16">
      <div class="page-card">
        <h3 class="section-title">基本资料</h3>
        <el-tabs v-model="activeTab">
          <el-tab-pane label="基本资料" name="profile">
            <el-form label-width="90px" class="basic-form">
              <el-form-item label="用户名称">
                <el-input v-model="form.name" />
              </el-form-item>
              <el-form-item label="手机号码">
                <el-input v-model="form.phone" />
              </el-form-item>
              <el-form-item label="邮箱">
                <el-input v-model="form.email" />
              </el-form-item>
              <el-form-item>
                <el-button type="primary" :loading="saving" @click="save">保存</el-button>
                <el-button @click="resetForm">关闭</el-button>
              </el-form-item>
            </el-form>
          </el-tab-pane>
          <el-tab-pane label="修改密码" name="password">
            <el-form label-width="90px" class="password-form">
              <el-form-item label="当前密码">
                <el-input v-model="passwords.current" type="password" show-password placeholder="请输入当前密码" />
              </el-form-item>
              <el-form-item label="新密码">
                <el-input v-model="passwords.next" type="password" show-password placeholder="至少 6 位" />
              </el-form-item>
              <el-form-item label="确认新密码">
                <el-input v-model="passwords.repeat" type="password" show-password placeholder="再次输入新密码" />
              </el-form-item>
              <el-form-item>
                <el-button type="primary" :loading="changingPassword" @click="changePassword">确认修改</el-button>
              </el-form-item>
            </el-form>
          </el-tab-pane>
        </el-tabs>
      </div>
    </el-col>
  </el-row>
</template>

<style scoped>
.profile-head {
  display: flex;
  justify-content: center;
  margin-bottom: 20px;
}
.avatar-block {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
  cursor: pointer;
}
.avatar-hint {
  font-size: 13px;
  color: #1f6feb;
}
/* 基本资料 / 修改密码：右侧留白与左侧 label（用户名称）留白对齐，保证输入框等长 */
.basic-form :deep(.el-form-item__content),
.password-form :deep(.el-form-item__content) {
  padding-right: 22px;
}
</style>
