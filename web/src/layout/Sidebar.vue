<script setup>
import { computed } from "vue";
import { useRoute } from "vue-router";
import { useAppStore } from "../store/app";
import { useUserStore } from "../store/user";
import router from "../router";

const appStore = useAppStore();
const userStore = useUserStore();
const route = useRoute();

const menus = computed(() => {
  const children = router.options.routes.find((r) => r.path === "/")?.children || [];
  return children.filter((r) => {
    if (r.meta?.hidden) return false;
    if (r.meta?.roles && !r.meta.roles.includes(userStore.role)) return false;
    return true;
  });
});
</script>

<template>
  <div class="logo">{{ appStore.sidebarCollapsed ? "AI" : "AIBook · 对话预约" }}</div>
  <el-menu :default-active="route.path" :collapse="appStore.sidebarCollapsed" router>
    <el-menu-item v-for="m in menus" :key="m.path" :index="'/' + m.path">
      <el-icon><component :is="m.meta.icon" /></el-icon>
      <template #title>{{ m.meta.title }}</template>
    </el-menu-item>
  </el-menu>
</template>

<style scoped>
.logo {
  height: 56px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 500;
  font-size: 15px;
  color: #1f6feb;
  white-space: nowrap;
  overflow: hidden;
}
.el-menu {
  border-right: none;
}
</style>
