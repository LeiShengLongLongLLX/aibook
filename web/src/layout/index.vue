<script setup>
import { useAppStore } from "../store/app";
import Sidebar from "./Sidebar.vue";
import Navbar from "./Navbar.vue";
import AppMain from "./AppMain.vue";

const appStore = useAppStore();
</script>

<template>
  <el-container class="layout">
    <el-aside :width="appStore.sidebarCollapsed ? '64px' : '220px'" class="aside">
      <Sidebar />
    </el-aside>
    <el-container>
      <el-header class="header">
        <Navbar />
      </el-header>
      <el-main class="main">
        <AppMain />
      </el-main>
    </el-container>
  </el-container>
</template>

<style scoped>
.layout {
  height: 100vh;
}
.aside {
  background: #fff;
  border-right: 1px solid #e5eaf1;
  transition: width 0.2s;
  overflow: hidden;
}
.header {
  height: 56px;
  padding: 0 16px;
  background: #fff;
  border-bottom: 1px solid #e5eaf1;
}
.main {
  background: #f3f6fb;
}
</style>
