<script setup>
import { onMounted, ref } from "vue";
import { api, setUserCache } from "../api";

const emit = defineEmits(["updated"]);

const user = ref(null);
const form = ref({ name: "", department: "", phone: "", email: "" });
const error = ref("");
const success = ref("");
const saving = ref(false);
const uploading = ref(false);

const avatarSrc = () => user.value?.avatar_url || "/default-avatar.svg";
const roleLabel = () => (user.value?.role === "admin" ? "管理员" : "普通账户");

async function load() {
  user.value = await api.me();
  setUserCache(user.value);
  form.value = {
    name: user.value.name || "",
    department: user.value.department || "",
    phone: user.value.phone || "",
    email: user.value.email || "",
  };
  emit("updated");
}

async function save() {
  error.value = "";
  success.value = "";
  if (!form.value.name.trim()) {
    error.value = "请填写姓名";
    return;
  }
  saving.value = true;
  try {
    user.value = await api.updateMe({
      name: form.value.name.trim(),
      department: form.value.department.trim(),
      phone: form.value.phone.trim(),
      email: form.value.email.trim(),
    });
    setUserCache(user.value);
    success.value = "账户信息已保存";
    emit("updated");
  } catch (e) {
    error.value = e.message;
  } finally {
    saving.value = false;
  }
}

async function onAvatar(event) {
  const file = event.target.files?.[0];
  event.target.value = "";
  if (!file) return;
  error.value = "";
  success.value = "";
  uploading.value = true;
  try {
    user.value = await api.uploadAvatar(file);
    setUserCache(user.value);
    success.value = "头像已更新";
    emit("updated");
  } catch (e) {
    error.value = e.message;
  } finally {
    uploading.value = false;
  }
}

onMounted(load);
</script>

<template>
  <div class="panel account-card">
    <h3>账户信息</h3>

    <div class="account-avatar">
      <img :src="avatarSrc()" alt="账户头像" />
      <label class="btn ghost">
        {{ uploading ? "上传中..." : "上传头像" }}
        <input class="file-input" type="file" accept="image/jpeg,image/png,image/gif,image/webp" :disabled="uploading" @change="onAvatar" />
      </label>
    </div>

    <div class="grid two" v-if="user">
      <div class="field">
        <label>账号</label>
        <input :value="user.employee_no" disabled />
      </div>
      <div class="field">
        <label>角色</label>
        <input :value="roleLabel()" disabled />
      </div>
      <div class="field">
        <label>姓名</label>
        <input v-model="form.name" />
      </div>
      <div class="field">
        <label>部门</label>
        <input v-model="form.department" placeholder="选填" />
      </div>
      <div class="field">
        <label>电话</label>
        <input v-model="form.phone" placeholder="选填" />
      </div>
      <div class="field">
        <label>邮箱</label>
        <input v-model="form.email" placeholder="选填" />
      </div>
    </div>

    <button class="btn" :disabled="saving" @click="save">{{ saving ? "保存中..." : "保存资料" }}</button>
    <div class="error" v-if="error">{{ error }}</div>
    <div class="ok" v-if="success">{{ success }}</div>
  </div>
</template>
