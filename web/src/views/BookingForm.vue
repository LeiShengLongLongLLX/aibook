<script setup>
import { onMounted, ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import { api } from "../api";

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
const message = ref("");
const error = ref("");

function tomorrowStr() {
  const d = new Date();
  d.setDate(d.getDate() + 1);
  // skip weekend roughly
  while (d.getDay() === 0 || d.getDay() === 6) d.setDate(d.getDate() + 1);
  return d.toISOString().slice(0, 10);
}

onMounted(async () => {
  rooms.value = await api.rooms();
  date.value = route.query.date || tomorrowStr();
  startTime.value = route.query.start_time || "14:00";
  durationMin.value = Number(route.query.duration_min || 60);
  people.value = Number(route.query.people || 8);
  needProjector.value = route.query.need_projector === "1";
  if (route.query.room_id) roomId.value = String(route.query.room_id);

  if (route.query.start_at && route.query.end_at && route.query.room_id) {
    roomId.value = String(route.query.room_id);
    const start = new Date(route.query.start_at);
    date.value = start.toISOString().slice(0, 10);
    startTime.value = start.toTimeString().slice(0, 5);
    const end = new Date(route.query.end_at);
    durationMin.value = Math.round((end - start) / 60000);
  }
});

async function search() {
  error.value = "";
  try {
    candidates.value = await api.availability({
      date: date.value,
      start_time: startTime.value,
      duration_min: String(durationMin.value),
      people: String(people.value),
      need_projector: String(needProjector.value),
    });
    if (!candidates.value.length) error.value = "没有空闲会议室";
  } catch (e) {
    error.value = e.message;
  }
}

async function submit(selectedRoomId) {
  error.value = "";
  message.value = "";
  const rid = selectedRoomId || roomId.value;
  if (!rid) {
    error.value = "请选择会议室";
    return;
  }
  const startAt = new Date(`${date.value}T${startTime.value}:00`);
  const endAt = new Date(startAt.getTime() + Number(durationMin.value) * 60000);
  try {
    const booking = await api.createBooking({
      room_id: Number(rid),
      start_at: startAt.toISOString(),
      end_at: endAt.toISOString(),
      people: Number(people.value),
      title: title.value,
      source: route.query.source || "form",
    });
    message.value = `预约成功：#${booking.id} ${booking.room_name}`;
    setTimeout(() => router.push("/bookings"), 600);
  } catch (e) {
    error.value = e.message;
  }
}
</script>

<template>
  <div class="panel">
    <h3>表单预约 / 确认</h3>
    <div class="grid two">
      <div class="field">
        <label>日期</label>
        <input v-model="date" type="date" />
      </div>
      <div class="field">
        <label>开始时间</label>
        <input v-model="startTime" type="time" step="1800" />
      </div>
      <div class="field">
        <label>时长（分钟）</label>
        <input v-model.number="durationMin" type="number" step="30" min="30" max="240" />
      </div>
      <div class="field">
        <label>人数</label>
        <input v-model.number="people" type="number" min="1" />
      </div>
      <div class="field">
        <label>主题</label>
        <input v-model="title" />
      </div>
      <div class="field">
        <label>会议室</label>
        <select v-model="roomId">
          <option value="">先查空闲再选，或直接指定</option>
          <option v-for="r in rooms" :key="r.id" :value="String(r.id)">
            {{ r.name }}（{{ r.capacity }}人）
          </option>
        </select>
      </div>
    </div>
    <label style="display: flex; gap: 8px; align-items: center; margin-bottom: 12px">
      <input v-model="needProjector" type="checkbox" />
      需要投影
    </label>
    <div style="display: flex; gap: 8px">
      <button class="btn ghost" @click="search">查询空闲</button>
      <button class="btn" @click="submit()">提交预约</button>
    </div>
    <div class="error" v-if="error">{{ error }}</div>
    <div style="color: var(--ok); margin-top: 8px" v-if="message">{{ message }}</div>

    <div class="grid two" style="margin-top: 16px" v-if="candidates.length">
      <div v-for="item in candidates" :key="item.room_id" class="card">
        <h4>{{ item.room_name }}</h4>
        <div class="muted">{{ item.reason }}</div>
        <button class="btn" style="margin-top: 8px" @click="submit(item.room_id)">预订此间</button>
      </div>
    </div>
  </div>
</template>
