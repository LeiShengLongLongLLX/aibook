<script setup>
import { onMounted, ref } from "vue";
import { ElMessage } from "element-plus";
import { api } from "../api";
import { formatRange, toDateInputValue } from "../utils/date";
import { dictLabel, dictTagType } from "../utils/dict";

const date = ref(toDateInputValue(new Date()));
const blocks = ref([]);
const loading = ref(false);

async function load() {
  loading.value = true;
  try {
    blocks.value = await api.calendar(date.value);
  } catch (e) {
    ElMessage.error(e.message);
  } finally {
    loading.value = false;
  }
}

onMounted(load);
</script>

<template>
  <div class="page-card">
    <h3 class="section-title">当天占用</h3>
    <div class="toolbar">
      <el-date-picker v-model="date" type="date" value-format="YYYY-MM-DD" @change="load" />
      <el-button @click="load">刷新</el-button>
    </div>
    <el-table v-loading="loading" :data="blocks" stripe>
      <el-table-column prop="room_name" label="房间" min-width="160" />
      <el-table-column prop="title" label="主题" min-width="140" />
      <el-table-column label="时间" min-width="220">
        <template #default="{ row }">{{ formatRange(row.start_at, row.end_at) }}</template>
      </el-table-column>
      <el-table-column label="状态" width="90" align="center">
        <template #default="{ row }">
          <el-tag :type="dictTagType('booking_status', row.status)">{{ dictLabel('booking_status', row.status) }}</el-tag>
        </template>
      </el-table-column>
    </el-table>
    <el-empty v-if="!loading && !blocks.length" description="当天暂无预约" />
  </div>
</template>
