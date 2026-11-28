<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from "vue";
import { api, clearToken, getToken, getUserCache, setUserCache } from "../../api";
import { confirmAction, useRoute, useRouter } from "../../platform";
import Login from "../../views/Login.vue";
import Chat from "../../views/Chat.vue";
import Rooms from "../../views/Rooms.vue";
import Bookings from "../../views/Bookings.vue";
import BookingForm from "../../views/BookingForm.vue";
import Account from "../../views/Account.vue";
import AdminRooms from "../../views/AdminRooms.vue";
import AdminCalendar from "../../views/AdminCalendar.vue";
import AdminUsers from "../../views/AdminUsers.vue";

const menu = [
  { path: "/chat", label: "对话预约", icon: "chat" },
  { path: "/rooms", label: "会议室", icon: "rooms" },
  { path: "/bookings", label: "我的预约", icon: "bookings" },
  { path: "/account", label: "个人中心", icon: "account" },
  { path: "/bookings/new", label: "表单预约", icon: "form" },
  { path: "/admin/rooms", label: "会议室管理", icon: "admin-rooms", admin: true },
  { path: "/admin/calendar", label: "占用日历", icon: "calendar", admin: true },
  { path: "/admin/users", label: "用户管理", icon: "admin-users", admin: true },
];
const route = useRoute();
const router = useRouter();
const user = ref(getUserCache());
const starting = ref(Boolean(getToken()));
const compact = ref((uni.getWindowInfo?.() || uni.getSystemInfoSync()).windowWidth < 800);
const sidebarOpen = ref(!compact.value);
const profileOpen = ref(false);
const pending = ref(false);
const links = computed(() => menu.filter((item) => !item.admin || user.value?.role === "admin"));

function resize({ size }) {
  const mobile = size.windowWidth < 800;
  if (compact.value !== mobile) {
    compact.value = mobile;
    sidebarOpen.value = !mobile;
  }
}

function clearSession() {
  clearToken();
  user.value = null;
  router.push("/login");
}

async function logout() {
  profileOpen.value = false;
  if (await confirmAction("确定退出登录吗？", "提示")) clearSession();
}

async function openSection(item) {
  profileOpen.value = false;
  if (compact.value) sidebarOpen.value = false;
  if (item.path === route.path || pending.value) return;
  if (item.admin) {
    pending.value = true;
    try {
      user.value = await api.me();
      setUserCache(user.value);
      if (user.value.role !== "admin") {
        uni.showToast({ title: "需要管理员权限", icon: "none" });
        router.push("/chat");
        return;
      }
    } catch (error) {
      if (error.status === 401) clearSession();
      uni.showToast({ title: error.message, icon: "none" });
      return;
    } finally {
      pending.value = false;
    }
  }
  router.push(item.path);
}

function openAccount() {
  openSection(menu.find((item) => item.path === "/account"));
}

function syncUser() {
  user.value = getUserCache();
}

onBeforeUnmount(() => uni.offWindowResize?.(resize));
onMounted(async () => {
  uni.onWindowResize?.(resize);
  if (!getToken()) return;
  try {
    user.value = await api.me();
    setUserCache(user.value);
    router.push("/chat");
  } catch (error) {
    if (error.status === 401) clearSession();
    else uni.showToast({ title: error.message, icon: "none" });
  } finally {
    starting.value = false;
  }
});
</script>

<template>
  <view v-if="starting" class="login-wrap"><view class="panel login-card state">正在连接预约服务…</view></view>
  <Login v-else-if="route.path === '/login'" @authed="syncUser" />
  <view v-else class="app-layout" :class="{ compact }">
    <view v-if="compact && sidebarOpen" class="drawer-backdrop" @click="sidebarOpen = false" />
    <view v-if="!compact || sidebarOpen" class="app-sidebar" :class="{ folded: !sidebarOpen }">
      <view class="sidebar-logo">{{ sidebarOpen ? 'AIBook · 对话预约' : 'AI' }}</view>
      <scroll-view scroll-y class="sidebar-scroll">
        <button v-for="item in links" :key="item.path" class="sidebar-link"
          :aria-label="item.label" :class="{ active: route.path === item.path }" @click="openSection(item)">
          <image class="ui-icon" :src="'/static/icons/' + item.icon + '.svg'" mode="aspectFit" />
          <text v-if="sidebarOpen">{{ item.label }}</text>
        </button>
      </scroll-view>
    </view>
    <view class="app-body" @click="profileOpen = false">
      <view class="app-topbar">
        <button class="icon-button" aria-label="展开或收起导航" @click="sidebarOpen = !sidebarOpen">
          <image class="ui-icon" :src="sidebarOpen ? '/static/icons/fold.svg' : '/static/icons/expand.svg'" mode="aspectFit" />
        </button>
        <view class="profile-menu" @click.stop>
          <button class="profile-trigger" @click="profileOpen = !profileOpen">
            <text class="profile-name">{{ user?.name }}（{{ user?.employee_no }}）</text>
            <image class="ui-icon" src="/static/icons/down.svg" mode="aspectFit" />
          </button>
          <view v-if="profileOpen" class="profile-options">
            <button @click="openAccount">个人中心</button>
            <button class="profile-logout" @click="logout">退出登录</button>
          </view>
        </view>
      </view>
      <view class="app-content" :class="{ 'chat-content': route.path === '/chat' }">
        <Chat v-if="route.path === '/chat'" />
        <Rooms v-else-if="route.path === '/rooms'" />
        <Bookings v-else-if="route.path === '/bookings'" />
        <BookingForm v-else-if="route.path === '/bookings/new'" :key="route.revision" />
        <Account v-else-if="route.path === '/account'" @updated="syncUser" />
        <AdminRooms v-else-if="route.path === '/admin/rooms'" />
        <AdminCalendar v-else-if="route.path === '/admin/calendar'" />
        <AdminUsers v-else-if="route.path === '/admin/users'" />
      </view>
    </view>
  </view>
</template>
