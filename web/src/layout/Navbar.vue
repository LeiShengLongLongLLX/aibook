<script setup>
import { useRouter } from "vue-router";
import { ElMessageBox } from "element-plus";
import { useAppStore } from "../store/app";
import { useUserStore } from "../store/user";

const appStore = useAppStore();
const userStore = useUserStore();
const router = useRouter();

async function handleCommand(command) {
  if (command === "logout") {
    try {
      await ElMessageBox.confirm("确定退出登录吗？", "提示", { type: "warning" });
    } catch {
      return;
    }
    await userStore.logout();
    router.push("/login");
  } else if (command === "account") {
    router.push("/account");
  }
}
</script>

<template>
  <div class="navbar">
    <el-icon class="toggle" @click="appStore.toggleSidebar()">
      <Expand v-if="appStore.sidebarCollapsed" />
      <Fold v-else />
    </el-icon>
    <el-dropdown @command="handleCommand">
      <span class="user">
        {{ userStore.name }}（{{ userStore.employeeNo }}）
        <el-icon><ArrowDown /></el-icon>
      </span>
      <template #dropdown>
        <el-dropdown-menu>
          <el-dropdown-item command="account">个人中心</el-dropdown-item>
          <el-dropdown-item command="logout" divided>退出登录</el-dropdown-item>
        </el-dropdown-menu>
      </template>
    </el-dropdown>
  </div>
</template>

<style scoped>
.navbar {
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.toggle {
  font-size: 20px;
  cursor: pointer;
}
.user {
  display: flex;
  align-items: center;
  gap: 4px;
  cursor: pointer;
  color: #1f2a37;
  outline: none;
}
</style>
