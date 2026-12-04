<script setup>
import { onMounted, ref } from "vue";
import { ElMessage } from "element-plus";
import { api } from "../api";

const loading = ref(false);
const handoffs = ref([]);
const risks = ref([]);

const reasonText = {
  manual: "用户要求",
  complaint: "投诉",
  abuse: "不当内容",
  privilege: "越权订房",
};

async function load() {
  loading.value = true;
  try {
    [handoffs.value, risks.value] = await Promise.all([api.handoffs(), api.analyticsRisks()]);
  } catch (error) {
    ElMessage.error(error.message);
  } finally {
    loading.value = false;
  }
}

async function closeTicket(row) {
  try {
    await api.closeHandoff(row.id);
    ElMessage.success("已标记处理");
    await load();
  } catch (error) {
    ElMessage.error(error.message);
  }
}

onMounted(load);
</script>

<template>
  <div class="page-card" v-loading="loading">
    <h3 class="section-title">转人工</h3>
    <p class="hint">Router 判定投诉、不当内容或越权订房后，摘要会出现在这里。</p>
    <el-table :data="handoffs" stripe>
      <el-table-column prop="created_at" label="时间" min-width="180" />
      <el-table-column label="用户" min-width="140">
        <template #default="{ row }">{{ row.user_name }}（{{ row.employee_no }}）</template>
      </el-table-column>
      <el-table-column label="原因" width="120">
        <template #default="{ row }">{{ reasonText[row.reason] || row.reason }}</template>
      </el-table-column>
      <el-table-column prop="summary" label="摘要" min-width="280" />
      <el-table-column label="状态" width="90">
        <template #default="{ row }">{{ row.status === "open" ? "待处理" : "已处理" }}</template>
      </el-table-column>
      <el-table-column label="操作" width="110">
        <template #default="{ row }">
          <el-button v-if="row.status === 'open'" link type="primary" @click="closeTicket(row)">标记处理</el-button>
        </template>
      </el-table-column>
    </el-table>
    <el-empty v-if="!loading && !handoffs.length" description="还没有转人工记录" />

    <h3 class="section-title">取消风险</h3>
    <p class="hint">Analytics 按近 30 天的取消次数提示。没有签到记录，不会自动禁订。</p>
    <el-table :data="risks" stripe>
      <el-table-column label="用户" min-width="160">
        <template #default="{ row }">{{ row.user_name }}（{{ row.employee_no }}）</template>
      </el-table-column>
      <el-table-column prop="cancel_count" label="取消次数" width="110" />
      <el-table-column prop="level" label="风险" width="80" />
      <el-table-column prop="note" label="说明" min-width="280" />
    </el-table>
    <el-empty v-if="!loading && !risks.length" description="近 30 天没有需要提示的取消风险" />
  </div>
</template>

<style scoped>
.hint {
  margin: 0 0 12px;
  color: #909399;
  font-size: 13px;
}
.section-title + .section-title,
.el-empty + .section-title,
.el-table + .section-title {
  margin-top: 28px;
}
</style>
