<script setup>
import { onMounted, ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import { ElMessage } from "element-plus";
import { api } from "../api";
import { tomorrowLocal } from "../utils/date";

const route = useRoute();
const router = useRouter();

const rooms = ref([]);
const roomId = ref("");
const date = ref("");
const startTime = ref("14:00");
const durationMin = ref(60);
const people = ref(8);
const title = ref("项目讨论");
const needProjector = ref(false);
const candidates = ref([]);
const searching = ref(false);
const submitting = ref(false);

onMounted(async () => {
  try {
    rooms.value = await api.rooms();
  } catch (e) {
    ElMessage.error(e.message);
  }
  date.value = route.query.date || tomorrowLocal();
  startTime.value = route.query.start_time || "14:00";
  durationMin.value = Number(route.query.duration_min || 60);
  people.value = Number(route.query.people || 8);
  needProjector.value = route.query.need_projector === "1";
  if (route.query.room_id) roomId.value = String(route.query.room_id);

  if (route.query.start_at && route.query.end_at && route.query.room_id) {
    roomId.value = String(route.query.room_id);
    const start = new Date(route.query.start_at);
    date.value = `${start.getFullYear()}-${String(start.getMonth() + 1).padStart(2, "0")}-${String(start.getDate()).padStart(2, "0")}`;
    startTime.value = `${String(start.getHours()).padStart(2, "0")}:${String(start.getMinutes()).padStart(2, "0")}`;
    const end = new Date(route.query.end_at);
    durationMin.value = Math.round((end - start) / 60000);
  }
});

async function search() {
  searching.value = true;
  try {
    candidates.value = await api.availability({
      date: date.value,
      start_time: startTime.value,
      duration_min: String(durationMin.value),
      people: String(people.value),
      need_projector: String(needProjector.value),
    });
    if (!candidates.value.length) ElMessage.info("没有空闲会议室");
  } catch (e) {
    ElMessage.error(e.message);
  } finally {
    searching.value = false;
  }
}

async function submit(selectedRoomId) {
  const rid = selectedRoomId || roomId.value;
  if (!rid) {
    ElMessage.warning("请选择会议室");
    return;
  }
  const startAt = new Date(`${date.value}T${startTime.value}:00`);
  const endAt = new Date(startAt.getTime() + Number(durationMin.value) * 60000);
  submitting.value = true;
  try {
    const booking = await api.createBooking({
      room_id: Number(rid),
      start_at: startAt.toISOString(),
      end_at: endAt.toISOString(),
      people: Number(people.value),
      title: title.value,
      source: route.query.source || "form",
    });
    ElMessage.success(`预约成功：#${booking.id} ${booking.room_name}`);
    setTimeout(() => router.push("/bookings"), 600);
  } catch (e) {
    ElMessage.error(e.message);
  } finally {
    submitting.value = false;
  }
}
</script>

<template>
  <div class="page-card">
    <h3 class="section-title">表单预约 / 确认</h3>
    <div class="form-wrap">
      <el-form label-width="100px">
        <el-form-item label="日期">
          <el-date-picker v-model="date" type="date" value-format="YYYY-MM-DD" placeholder="选择日期" style="width: 100%" />
        </el-form-item>
        <el-form-item label="开始时间">
          <el-time-select v-model="startTime" start="08:00" end="20:30" step="00:30" placeholder="选择时间" style="width: 100%" />
        </el-form-item>
        <el-form-item label="时长(分钟)">
          <el-input-number v-model="durationMin" :min="30" :max="240" :step="30" />
        </el-form-item>
        <el-form-item label="人数">
          <el-input-number v-model="people" :min="1" :max="200" />
        </el-form-item>
        <el-form-item label="主题">
          <el-input v-model="title" placeholder="会议主题" />
        </el-form-item>
        <el-form-item label="会议室">
          <el-select v-model="roomId" placeholder="先查空闲再选，或直接指定" filterable style="width: 100%">
            <el-option v-for="r in rooms" :key="r.id" :label="`${r.name}（${r.capacity}人）`" :value="String(r.id)" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-checkbox v-model="needProjector">需要投影</el-checkbox>
        </el-form-item>
        <el-form-item>
          <el-button :loading="searching" @click="search">查询空闲</el-button>
          <el-button type="primary" :loading="submitting" @click="submit()">提交预约</el-button>
        </el-form-item>
      </el-form>
    </div>

    <template v-if="candidates.length">
      <el-divider content-position="left">空闲会议室</el-divider>
      <el-row :gutter="16">
        <el-col v-for="item in candidates" :key="item.room_id" :xs="24" :sm="12" :md="8" style="margin-bottom: 16px">
          <el-card shadow="hover">
            <template #header>
              <span style="font-weight: 600">{{ item.room_name }}</span>
            </template>
            <div class="muted">{{ item.reason }}</div>
            <div class="muted" style="margin-top: 6px">{{ item.start_at }} ~ {{ item.end_at }}</div>
            <el-button type="primary" style="margin-top: 8px" :loading="submitting" @click="submit(item.room_id)">
              预订此间
            </el-button>
          </el-card>
        </el-col>
      </el-row>
    </template>
  </div>
</template>

<style scoped>
.muted {
  color: #909399;
  font-size: 13px;
  line-height: 1.6;
}
</style>
