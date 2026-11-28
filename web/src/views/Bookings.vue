<script setup>
import { onMounted, ref } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import { api } from "../api";
import { dictLabel, dictTagType } from "../utils/dict";
import { formatRange } from "../utils/date";

const rows = ref([]);
const loading = ref(false);

async function load() {
  loading.value = true;
  try {
    rows.value = await api.bookings();
  } catch (e) {
    ElMessage.error(e.message);
  } finally {
    loading.value = false;
  }
}

async function cancel(row) {
  try {
    await ElMessageBox.confirm(`确定取消「${row.room_name}」的预约吗？`, "提示", { type: "warning" });
  } catch {
    return;
  }
  try {
    await api.cancelBooking(row.id);
    ElMessage.success("已取消");
    await load();
  } catch (e) {
    ElMessage.error(e.message);
  }
}

onMounted(load);
</script>

<template>
  <div class="page-card">
    <h3 class="section-title">我的预约</h3>
    <el-table v-loading="loading" :data="rows" stripe>
      <el-table-column prop="room_name" label="房间" min-width="160" />
      <el-table-column prop="title" label="主题" min-width="140" />
      <el-table-column prop="people" label="人数" width="80" align="center" />
      <el-table-column label="时间" min-width="220">
        <template #default="{ row }">{{ formatRange(row.start_at, row.end_at) }}</template>
      </el-table-column>
      <el-table-column label="状态" width="90" align="center">
        <template #default="{ row }">
          <el-tag :type="dictTagType('booking_status', row.status)">{{ dictLabel('booking_status', row.status) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="80" align="center">
        <template #default="{ row }">
          <el-button v-if="row.status === 'confirmed'" link type="danger" @click="cancel(row)">取消</el-button>
        </template>
      </el-table-column>
    </el-table>
    <el-empty v-if="!loading && !rows.length" description="暂无预约记录" />
  </div>
</template>
