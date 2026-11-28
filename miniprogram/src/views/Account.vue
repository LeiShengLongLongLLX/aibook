<script setup>
import { chooseImage } from "../platform";
import { onMounted, ref } from "vue";
import { api, assetUrl, setUserCache } from "../api";
import MiniPassword from "./MiniPassword.vue";
import MiniTabs from "./MiniTabs.vue";

defineOptions({ options: { styleIsolation: "apply-shared" } });

const emit = defineEmits(["updated"]);

const user = ref(null);
const form = ref({ name: "", phone: "", email: "" });
const error = ref("");
const success = ref("");
const saving = ref(false);
const uploading = ref(false);
const passwords = ref({ current: "", next: "", repeat: "" });
const passwordError = ref("");
const passwordSuccess = ref("");
const changingPassword = ref(false);
const activeTab = ref("profile");
const tabs = [{ value: "profile", label: "基本资料" }, { value: "password", label: "修改密码" }];

const avatarSrc = () => assetUrl(user.value?.avatar_url) || "/static/default-avatar.svg";

async function load() {
  user.value = await api.me();
  setUserCache(user.value);
  resetForm();
  emit("updated");
}

function resetForm() {
  form.value = {
    name: user.value.name || "",
    phone: user.value.phone || "",
    email: user.value.email || "",
  };
}

async function save() {
  error.value = "";
  success.value = "";
  if (!form.value.name.trim()) {
    error.value = "请填写用户名称";
    return;
  }
  saving.value = true;
  try {
    user.value = await api.updateMe({
      name: form.value.name.trim(),
      phone: form.value.phone.trim(),
      email: form.value.email.trim(),
    });
    setUserCache(user.value);
    success.value = "保存成功";
    emit("updated");
  } catch (e) {
    error.value = e.message;
  } finally {
    saving.value = false;
  }
}

async function onAvatar() {
  error.value = "";
  success.value = "";
  uploading.value = true;
  try {
    const file = await chooseImage();
    if (!file) return;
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

async function changePassword() {
  passwordError.value = "";
  passwordSuccess.value = "";
  const { current, next, repeat } = passwords.value;
  if (!current) {
    passwordError.value = "请输入当前密码";
    return;
  }
  if (next.length < 6) {
    passwordError.value = "新密码至少 6 位";
    return;
  }
  if (next !== repeat) {
    passwordError.value = "两次输入的新密码不一致";
    return;
  }
  changingPassword.value = true;
  try {
    const response = await api.changePassword({ current_password: current, new_password: next });
    passwords.value = { current: "", next: "", repeat: "" };
    passwordSuccess.value = response.message;
  } catch (error) {
    passwordError.value = error.message;
  } finally {
    changingPassword.value = false;
  }
}

onMounted(() => load().catch((e) => { error.value = e.message; }));
</script>

<template>
  <view class="profile-grid">
    <view class="panel">
      <view class="heading-3">个人资料</view>
      <button class="account-avatar" :disabled="uploading || !user" @click="onAvatar">
        <image :src="avatarSrc()" mode="aspectFill" />
        <text>{{ uploading ? '上传中…' : '修改头像' }}</text>
      </button>
      <view class="profile-details">
        <view class="detail-row"><text>登录名称</text><text>{{ user?.employee_no || '—' }}</text></view>
        <view class="detail-row"><text>手机号码</text><text>{{ user?.phone || '—' }}</text></view>
        <view class="detail-row"><text>所属部门</text><text>{{ user?.department || '—' }}</text></view>
        <view class="detail-row"><text>邮箱地址</text><text>{{ user?.email || '—' }}</text></view>
      </view>
      <view v-if="error" class="error">{{ error }}</view>
      <view v-if="success" class="ok">{{ success }}</view>
    </view>
    <view class="panel">
      <view class="heading-3">基本资料</view>
      <MiniTabs v-model="activeTab" :items="tabs" />
      <view v-if="user && activeTab === 'profile'" class="form-wrap">
        <view class="field">用户名称<input class="field-input" v-model="form.name" /></view>
        <view class="field">手机号码<input class="field-input" v-model="form.phone" /></view>
        <view class="field">邮箱<input class="field-input" v-model="form.email" /></view>
        <view class="actions">
          <button class="btn" :disabled="saving" @click="save">{{ saving ? '保存中…' : '保存' }}</button>
          <button class="btn ghost" @click="resetForm">关闭</button>
        </view>
      </view>
      <form v-else-if="user" class="form-wrap" @submit="changePassword">
        <view class="field">当前密码<MiniPassword v-model="passwords.current" placeholder="请输入当前密码" /></view>
        <view class="field">新密码<MiniPassword v-model="passwords.next" placeholder="至少 6 位" /></view>
        <view class="field">确认新密码<MiniPassword v-model="passwords.repeat" placeholder="再次输入新密码" /></view>
        <button class="btn" form-type="submit" :disabled="changingPassword">{{ changingPassword ? '修改中…' : '确认修改' }}</button>
        <view v-if="passwordError" class="error">{{ passwordError }}</view>
        <view v-if="passwordSuccess" class="ok">{{ passwordSuccess }}</view>
      </form>
    </view>
  </view>
</template>
