<script setup>
import { computed, onMounted, ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import { api, clearToken, getToken, getUserCache, setUserCache } from "./api";

const route = useRoute();
const router = useRouter();
const user = ref(getUserCache());

const showNav = computed(() => route.path !== "/login");
const wide = computed(() => route.path === "/chat");
const roleLabel = computed(() => {
  if (!user.value) return "";
  return user.value.role === "admin" ? "管理员" : "普通账户";
});
const avatarSrc = computed(() => user.value?.avatar_url || "/default-avatar.svg");

async function loadMe() {
  if (!getToken()) {
    user.value = null;
    setUserCache(null);
    return;
  }
  try {
    user.value = await api.me();
    setUserCache(user.value);
  } catch {
    clearToken();
    user.value = null;
    router.push("/login");
  }
}

function logout() {
  clearToken();
  user.value = null;
  router.push("/login");
}

onMounted(loadMe);
</script>

<template>
  <div v-if="!showNav">
    <router-view @authed="loadMe" />
  </div>
  <div v-else class="shell" :class="{ wide }">
    <div class="topbar">
      <div>
        <div class="brand">AIBook会议室智能预约助手</div>
        <div class="muted" v-if="user">
          {{ user.name }}（{{ user.employee_no }} · {{ roleLabel }}）
        </div>
      </div>
      <div class="topbar-right">
        <div class="nav">
          <router-link to="/chat">助手</router-link>
          <router-link to="/rooms">会议室</router-link>
          <router-link to="/bookings">我的预约</router-link>
          <router-link to="/bookings/new">表单预约</router-link>
          <template v-if="user?.role === 'admin'">
            <router-link to="/admin/rooms">管理房间</router-link>
            <router-link to="/admin/calendar">占用日历</router-link>
          </template>
          <button class="btn ghost" @click="logout">退出</button>
        </div>
        <router-link to="/account" class="avatar-link" title="账户信息">
          <img :src="avatarSrc" alt="账户头像" />
        </router-link>
      </div>
    </div>
    <router-view @authed="loadMe" @updated="loadMe" />
  </div>
</template>
