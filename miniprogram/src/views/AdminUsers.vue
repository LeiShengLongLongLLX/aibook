<script setup>
import MiniSelect from "./MiniSelect.vue";
import MiniTabs from "./MiniTabs.vue";
import { confirmAction, displayDateTime } from "../platform";
import { computed, onMounted, ref } from "vue";
import { api } from "../api";

defineOptions({ options: { styleIsolation: "apply-shared" } });

const sections = [
  { value: "users", label: "账号列表" },
  { value: "registrations", label: "注册记录" },
  { value: "changes", label: "角色变更记录" },
];
const section = ref("users");
const users = ref([]);
const registrations = ref([]);
const changes = ref([]);
const search = ref("");
const roleFilter = ref("");
const loading = ref(true);
const saving = ref(false);
const loadError = ref("");
const actionError = ref("");
const success = ref("");

const roleLabel = (role) => (role === "admin" ? "管理员" : "普通用户");
const roleStyle = (role) => (role === "admin" ? "warning" : "info");
const registrationSources = { registration: "用户注册", seed: "系统初始化", existing: "历史账号" };
const roleOptions = [
  { value: "", label: "全部角色" },
  { value: "admin", label: "管理员" },
  { value: "employee", label: "普通用户" },
];
const formatTime = displayDateTime;

const filteredUsers = computed(() => {
  const query = search.value.trim().toLowerCase();
  return users.value.filter((user) => {
    const matchesRole = !roleFilter.value || user.role === roleFilter.value;
    return matchesRole && [user.employee_no, user.name].some((value) => (value || "").toLowerCase().includes(query));
  });
});

async function load() {
  loading.value = true;
  loadError.value = "";
  try {
    [users.value, registrations.value, changes.value] = await Promise.all([
      api.adminUsers(), api.userRegistrations(), api.userRoleChanges(),
    ]);
  } catch (error) {
    loadError.value = error.message;
  } finally {
    loading.value = false;
  }
}

async function changeRole(user, role) {
  if (saving.value) return;
  const promote = role === "admin";
  const description = promote
    ? "升级后，该账号可以管理会议室、查看占用日历、查看用户记录，并将其他普通用户升级为管理员。"
    : "撤销后，该账号将失去管理员权限，仍可作为普通用户预约会议室。";
  saving.value = true;
  try {
    if (!await confirmAction(`确定将 ${user.name}（${user.employee_no}）设为${roleLabel(role)}？\n\n${description}`, "提示")) return;
    actionError.value = "";
    success.value = "";
    try {
      await api.changeUserRole(user.id, role);
      success.value = `${user.employee_no} 已设为${roleLabel(role)}`;
    } catch (error) {
      actionError.value = error.message;
    }
    await load();
  } finally {
    saving.value = false;
  }
}

onMounted(load);
</script>

<template>
  <view class="panel">
    <view class="heading-3">用户管理</view>
    <MiniTabs v-model="section" :items="sections" />

    <view v-if="actionError" class="paragraph error">{{ actionError }}</view>
    <view v-if="success" class="paragraph ok">{{ success }}</view>
    <view v-if="loading" class="paragraph muted">正在加载…</view>
    <view v-else-if="loadError">
      <view class="paragraph error">{{ loadError }}</view>
      <button class="btn ghost" @click="load">重试</button>
    </view>
    <template v-else-if="section === 'users'">
      <view class="toolbar">
        <view class="search-control user-search">
          <input v-model="search" placeholder="搜索账号或姓名" confirm-type="search" />
          <button v-if="search" class="text-link" @click="search = ''">清除</button>
        </view>
        <view class="role-filter">
          <MiniSelect v-model="roleFilter" :options="roleOptions" />
        </view>
      </view>
      <view>
        <scroll-view scroll-x class="table-scroll"><view class="table table-accounts">
          <view class="table-head"><view class="table-row"><view class="table-heading">账号</view><view class="table-heading">姓名</view><view class="table-heading">角色</view><view class="table-heading">操作</view></view></view>
          <view class="table-body">
            <view class="table-row" v-for="user in filteredUsers" :key="user.id">
              <view class="table-cell">{{ user.employee_no }}</view><view class="table-cell">{{ user.name }}</view>
              <view class="table-cell"><text class="tag" :class="roleStyle(user.role)">{{ roleLabel(user.role) }}</text></view>
              <view class="table-cell">
                <button v-if="user.can_promote" class="text-link" :disabled="saving" @click="changeRole(user, 'admin')">设为管理员</button>
                <button v-else-if="user.can_revoke" class="text-link danger-link" :disabled="saving" @click="changeRole(user, 'employee')">撤销管理员权限</button>
                <text v-else class="muted">仅查看</text>
              </view>
            </view>
          </view>
        </view></scroll-view>
        <view v-if="!filteredUsers.length" class="state">没有符合条件的账号</view>
      </view>
    </template>
    <view v-else-if="section === 'registrations'">
      <scroll-view scroll-x class="table-scroll"><view class="table">
        <view class="table-head"><view class="table-row"><view class="table-heading">账号</view><view class="table-heading">姓名</view><view class="table-heading">注册时间</view><view class="table-heading">来源</view></view></view>
        <view class="table-body">
          <view class="table-row" v-for="item in registrations" :key="item.user_id">
            <view class="table-cell">{{ item.employee_no }}</view><view class="table-cell">{{ item.name }}</view>
            <view class="table-cell">{{ formatTime(item.created_at) }}</view><view class="table-cell">{{ registrationSources[item.source] || item.source }}</view>
          </view>
        </view>
      </view></scroll-view>
      <view v-if="!registrations.length" class="state">暂无注册记录</view>
    </view>
    <view v-else>
      <scroll-view scroll-x class="table-scroll"><view class="table">
        <view class="table-head"><view class="table-row"><view class="table-heading">操作者</view><view class="table-heading">目标账号</view><view class="table-heading">变更前</view><view class="table-heading">变更后</view><view class="table-heading">时间</view></view></view>
        <view class="table-body">
          <view class="table-row" v-for="item in changes" :key="item.id">
            <view class="table-cell">{{ item.actor_employee_no }}</view><view class="table-cell">{{ item.target_employee_no }}</view>
            <view class="table-cell"><text class="tag" :class="roleStyle(item.previous_role)">{{ roleLabel(item.previous_role) }}</text></view>
            <view class="table-cell"><text class="tag" :class="roleStyle(item.new_role)">{{ roleLabel(item.new_role) }}</text></view>
            <view class="table-cell">{{ formatTime(item.changed_at) }}</view>
          </view>
        </view>
      </view></scroll-view>
      <view v-if="!changes.length" class="state">暂无角色变更记录</view>
    </view>
  </view>
</template>

