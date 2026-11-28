<script setup>
import { computed, onMounted, ref } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import { api } from "../api";

const activeTab = ref("users");
const users = ref([]);
const registrations = ref([]);
const changes = ref([]);
const search = ref("");
const roleFilter = ref("");
const loading = ref(false);
const saving = ref(false);

const roleLabel = (role) => (role === "admin" ? "管理员" : "普通用户");
const roleTagType = (role) => (role === "admin" ? "warning" : "info");
const registrationSources = {
  registration: "用户注册",
  seed: "系统初始化",
  existing: "历史账号",
};

function formatTime(value) {
  if (!value) return "-";
  const d = new Date(value);
  if (Number.isNaN(d.getTime())) return value;
  const pad = (n) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`;
}

const filteredUsers = computed(() => {
  const q = search.value.trim().toLowerCase();
  return users.value.filter((u) => {
    const matchRole = !roleFilter.value || u.role === roleFilter.value;
    const matchText = !q || [u.employee_no, u.name].some((v) => (v || "").toLowerCase().includes(q));
    return matchRole && matchText;
  });
});

async function load() {
  loading.value = true;
  try {
    const [u, r, c] = await Promise.all([
      api.adminUsers(),
      api.userRegistrations(),
      api.userRoleChanges(),
    ]);
    users.value = u;
    registrations.value = r;
    changes.value = c;
  } catch (e) {
    ElMessage.error(e.message);
  } finally {
    loading.value = false;
  }
}

async function changeRole(user, role) {
  const promote = role === "admin";
  const desc = promote
    ? "升级后，该账号可管理会议室、查看占用日历、管理用户记录，并可将其他普通用户升级为管理员。"
    : "撤销后，该账号将失去管理员权限，仍可作为普通用户预约会议室。";
  try {
    await ElMessageBox.confirm(
      `确定将 ${user.name}（${user.employee_no}）设为${roleLabel(role)}？\n\n${desc}`,
      "提示",
      { type: "warning", confirmButtonText: "确定", cancelButtonText: "取消" },
    );
  } catch {
    return;
  }
  saving.value = true;
  try {
    await api.changeUserRole(user.id, role);
    ElMessage.success(`${user.employee_no} 已设为${roleLabel(role)}`);
  } catch (e) {
    ElMessage.error(e.message);
  } finally {
    await load();
    saving.value = false;
  }
}

onMounted(load);
</script>

<template>
  <div class="page-card">
    <h3 class="section-title">用户管理</h3>

    <el-tabs v-model="activeTab">
      <el-tab-pane label="账号列表" name="users">
        <div class="toolbar">
          <el-input
            v-model="search"
            placeholder="搜索账号或姓名"
            clearable
            style="width: 220px"
          />
          <el-select v-model="roleFilter" placeholder="全部角色" clearable style="width: 140px">
            <el-option label="管理员" value="admin" />
            <el-option label="普通用户" value="employee" />
          </el-select>
        </div>
        <el-table v-loading="loading" :data="filteredUsers" stripe>
          <el-table-column prop="employee_no" label="账号" min-width="140" />
          <el-table-column prop="name" label="姓名" min-width="120" />
          <el-table-column label="角色" width="100" align="center">
            <template #default="{ row }">
              <el-tag :type="roleTagType(row.role)" size="small">{{ roleLabel(row.role) }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column label="操作" width="180" align="center">
            <template #default="{ row }">
              <el-button
                v-if="row.can_promote"
                link
                type="primary"
                :disabled="saving"
                @click="changeRole(row, 'admin')"
              >设为管理员</el-button>
              <el-button
                v-else-if="row.can_revoke"
                link
                type="danger"
                :disabled="saving"
                @click="changeRole(row, 'employee')"
              >撤销管理员权限</el-button>
              <span v-else class="muted">仅查看</span>
            </template>
          </el-table-column>
        </el-table>
      </el-tab-pane>

      <el-tab-pane label="注册记录" name="registrations">
        <el-table v-loading="loading" :data="registrations" stripe>
          <el-table-column prop="employee_no" label="账号" min-width="140" />
          <el-table-column prop="name" label="姓名" min-width="120" />
          <el-table-column label="注册时间" min-width="170">
            <template #default="{ row }">{{ formatTime(row.created_at) }}</template>
          </el-table-column>
          <el-table-column label="来源" min-width="120" align="center">
            <template #default="{ row }">{{ registrationSources[row.source] || row.source }}</template>
          </el-table-column>
        </el-table>
      </el-tab-pane>

      <el-tab-pane label="角色变更记录" name="changes">
        <el-table v-loading="loading" :data="changes" stripe>
          <el-table-column prop="actor_employee_no" label="操作者" min-width="140" />
          <el-table-column prop="target_employee_no" label="目标账号" min-width="140" />
          <el-table-column label="变更前" width="100" align="center">
            <template #default="{ row }">
              <el-tag :type="roleTagType(row.previous_role)" size="small">{{ roleLabel(row.previous_role) }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column label="变更后" width="100" align="center">
            <template #default="{ row }">
              <el-tag :type="roleTagType(row.new_role)" size="small">{{ roleLabel(row.new_role) }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column label="时间" min-width="170">
            <template #default="{ row }">{{ formatTime(row.changed_at) }}</template>
          </el-table-column>
        </el-table>
      </el-tab-pane>
    </el-tabs>
  </div>
</template>

<style scoped>
.toolbar {
  margin-bottom: 16px;
}
</style>
