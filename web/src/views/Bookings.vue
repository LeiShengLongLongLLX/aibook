<script setup>
import { onMounted, ref } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import { api } from "../api";
import { dictLabel, dictTagType } from "../utils/dict";
import { formatRange, toDateInputValue, tomorrowLocal } from "../utils/date";

const rows = ref([]);
const waiting = ref([]);
const rooms = ref([]);
const loading = ref(false);
const rescheduleRow = ref(null);
const rescheduleDate = ref("");
const rescheduleTime = ref("14:00");
const rescheduleDuration = ref(60);
const waitForm = ref({ room_id: null, date: "", time: "14:00", duration: 60, people: 1 });

async function load() {
  loading.value = true;
  try {
    [rows.value, waiting.value, rooms.value] = await Promise.all([
      api.bookings(),
      api.myWaitlist(),
      api.rooms(),
    ]);
    if (!waitForm.value.date) waitForm.value.date = tomorrowLocal();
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

function openReschedule(row) {
  const start = new Date(row.start_at);
  const end = new Date(row.end_at);
  rescheduleRow.value = row;
  rescheduleDate.value = toDateInputValue(start);
  rescheduleTime.value = `${String(start.getHours()).padStart(2, "0")}:${String(start.getMinutes()).padStart(2, "0")}`;
  rescheduleDuration.value = Math.max(30, Math.round((end - start) / 60000));
}

async function submitReschedule() {
  const startAt = new Date(`${rescheduleDate.value}T${rescheduleTime.value}:00`);
  const endAt = new Date(startAt.getTime() + Number(rescheduleDuration.value) * 60000);
  try {
    await api.rescheduleBooking(rescheduleRow.value.id, {
      start_at: startAt.toISOString(),
      end_at: endAt.toISOString(),
    });
    ElMessage.success("已改期");
    rescheduleRow.value = null;
    await load();
  } catch (e) {
    ElMessage.error(e.message);
  }
}

async function checkIn(row) {
  try {
    await api.checkInBooking(row.id);
    ElMessage.success("已签到");
    await load();
  } catch (e) {
    ElMessage.error(e.message);
  }
}

async function submitWait() {
  const startAt = new Date(`${waitForm.value.date}T${waitForm.value.time}:00`);
  const endAt = new Date(startAt.getTime() + Number(waitForm.value.duration) * 60000);
  try {
    await api.joinWaitlist({
      room_id: waitForm.value.room_id,
      people: waitForm.value.people,
      start_at: startAt.toISOString(),
      end_at: endAt.toISOString(),
    });
    ElMessage.success("已加入候补");
    await load();
  } catch (e) {
    ElMessage.error(e.message);
  }
}

async function acceptWait(row) {
  try {
    await api.confirmWaitlist(row.id);
    ElMessage.success("候补已转成预约");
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
      <el-table-column label="操作" width="180" align="center">
        <template #default="{ row }">
          <el-button v-if="row.status === 'confirmed'" link type="primary" @click="openReschedule(row)">改期</el-button>
          <el-button v-if="row.status === 'confirmed'" link type="success" @click="checkIn(row)">签到</el-button>
          <el-button v-if="row.status === 'confirmed'" link type="danger" @click="cancel(row)">取消</el-button>
        </template>
      </el-table-column>
    </el-table>
    <el-empty v-if="!loading && !rows.length" description="暂无预约记录" />

    <h3 class="section-title">候补</h3>
    <el-form inline>
      <el-form-item label="房间">
        <el-select v-model="waitForm.room_id" placeholder="选择会议室" style="width: 220px">
          <el-option v-for="room in rooms" :key="room.id" :label="room.name" :value="room.id" />
        </el-select>
      </el-form-item>
      <el-form-item label="日期"><el-date-picker v-model="waitForm.date" type="date" value-format="YYYY-MM-DD" /></el-form-item>
      <el-form-item label="开始"><el-time-select v-model="waitForm.time" start="08:00" end="20:30" step="00:30" /></el-form-item>
      <el-form-item label="时长">
        <el-input-number v-model="waitForm.duration" :min="30" :max="240" :step="30" />
      </el-form-item>
      <el-form-item label="人数"><el-input-number v-model="waitForm.people" :min="1" :max="200" /></el-form-item>
      <el-form-item><el-button type="primary" @click="submitWait">加入候补</el-button></el-form-item>
    </el-form>
    <el-table :data="waiting" stripe>
      <el-table-column prop="room_name" label="房间" min-width="160" />
      <el-table-column label="时间" min-width="220">
        <template #default="{ row }">{{ formatRange(row.start_at, row.end_at) }}</template>
      </el-table-column>
      <el-table-column label="状态" width="120">
        <template #default="{ row }">{{ row.status === "offered" ? "可以确认" : "排队中" }}</template>
      </el-table-column>
      <el-table-column label="操作" width="100">
        <template #default="{ row }">
          <el-button v-if="row.status === 'offered'" link type="primary" @click="acceptWait(row)">确认预约</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog :model-value="!!rescheduleRow" title="改期" width="420px" @close="rescheduleRow = null">
      <el-form label-width="70px">
        <el-form-item label="日期"><el-date-picker v-model="rescheduleDate" type="date" value-format="YYYY-MM-DD" /></el-form-item>
        <el-form-item label="开始"><el-time-select v-model="rescheduleTime" start="08:00" end="20:30" step="00:30" /></el-form-item>
        <el-form-item label="时长"><el-input-number v-model="rescheduleDuration" :min="30" :max="240" :step="30" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="rescheduleRow = null">取消</el-button>
        <el-button type="primary" @click="submitReschedule">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>
