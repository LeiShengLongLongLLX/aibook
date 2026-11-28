<script setup>
import MiniSelect from "./MiniSelect.vue";
import MiniCheck from "./MiniCheck.vue";
import MiniNumber from "./MiniNumber.vue";
import { computed, onMounted, ref } from "vue";
import { chinaDateTime, formatRange, useRoute, useRouter } from "../platform";
import { api } from "../api";

defineOptions({ options: { styleIsolation: "apply-shared" } });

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
const submitting = ref(false);
const searching = ref(false);
const bookingKeys = new Map();
const roomOptions = computed(() => [
  { value: "", label: "先查空闲再选，或直接指定" },
  ...rooms.value.map((room) => ({ value: String(room.id), label: `${room.name}（${room.capacity}人）` })),
]);
const bookableTimes = Array.from({ length: 26 }, (_, index) => {
  const hours = String(8 + Math.floor(index / 2)).padStart(2, "0");
  const time = `${hours}:${index % 2 ? "30" : "00"}`;
  return { value: time, label: time };
});
const timeOptions = computed(() => {
  if (bookableTimes.some(({ value }) => value === startTime.value)) return bookableTimes;
  return [...bookableTimes, { value: startTime.value, label: startTime.value }];
});

function tomorrowStr() {
  const day = new Date(chinaDateTime());
  do {
    day.setUTCDate(day.getUTCDate() + 1);
  } while (day.getUTCDay() === 0 || day.getUTCDay() === 6);
  return day.toISOString().slice(0, 10);
}

onMounted(async () => {
  date.value = route.query.date || tomorrowStr();
  startTime.value = route.query.start_time || "14:00";
  durationMin.value = Number(route.query.duration_min || 60);
  people.value = Number(route.query.people || 8);
  needProjector.value = route.query.need_projector === "1";
  if (route.query.room_id) roomId.value = String(route.query.room_id);

  if (route.query.start_at && route.query.end_at && route.query.room_id) {
    roomId.value = String(route.query.room_id);
    const start = new Date(route.query.start_at);
    const local = chinaDateTime(start);
    date.value = local.slice(0, 10);
    startTime.value = local.slice(11, 16);
    const end = new Date(route.query.end_at);
    durationMin.value = Math.round((end - start) / 60000);
  }
  try {
    rooms.value = await api.rooms();
  } catch (e) {
    error.value = e.message;
  }
});

async function search() {
  if (searching.value) return;
  searching.value = true;
  error.value = "";
  candidates.value = [];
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
  } finally {
    searching.value = false;
  }
}

async function submit(selectedRoomId) {
  if (submitting.value) return;
  error.value = "";
  message.value = "";
  const rid = selectedRoomId || roomId.value;
  if (!rid) {
    error.value = "请选择会议室";
    return;
  }
  const startAt = new Date(`${date.value}T${startTime.value}:00+08:00`);
  const endAt = new Date(startAt.getTime() + Number(durationMin.value) * 60000);
  if (!Number.isFinite(endAt.getTime()) || !Number.isInteger(Number(people.value)) || Number(people.value) < 1) {
    error.value = "请检查预约时间、时长和人数";
    return;
  }
  const payload = {
    room_id: Number(rid), start_at: startAt.toISOString(), end_at: endAt.toISOString(),
    people: Number(people.value), title: title.value, source: route.query.source || "form",
  };
  const signature = JSON.stringify(payload);
  if (!bookingKeys.has(signature)) {
    bookingKeys.set(signature, `mini-${Date.now()}-${Math.random().toString(36).slice(2)}`);
  }
  submitting.value = true;
  try {
    const booking = await api.createBooking(payload, bookingKeys.get(signature));
    message.value = `预约成功：#${booking.id} ${booking.room_name}`;
    setTimeout(() => {
      if (route.path === "/bookings/new") router.push("/bookings");
    }, 600);
  } catch (e) {
    error.value = e.message;
    submitting.value = false;
  }
}
</script>

<template>
  <view class="panel">
    <view class="heading-3">表单预约 / 确认</view>
    <view class="form-wrap">
      <view class="field">
        <view>日期</view>
        <picker mode="date" :value="date" @change="date = $event.detail.value">
          <view class="picker-value">{{ date }}<text class="picker-chevron">⌄</text></view>
        </picker>
      </view>
      <view class="field">
        <view>开始时间</view>
        <MiniSelect v-model="startTime" :options="timeOptions" />
      </view>
      <view class="field">
        <view>时长（分钟）</view>
        <MiniNumber v-model="durationMin" :min="30" :max="240" :step="30" />
      </view>
      <view class="field">
        <view>人数</view>
        <MiniNumber v-model="people" :min="1" :max="200" />
      </view>
      <view class="field">
        <view>主题</view>
        <input class="field-input" v-model="title" placeholder="会议主题" />
      </view>
      <view class="field">
        <view>会议室</view>
        <MiniSelect v-model="roomId" :options="roomOptions" filterable />
      </view>
      <view class="field"><MiniCheck v-model="needProjector" label="需要投影" /></view>
      <view class="actions">
        <button class="btn ghost" :loading="searching" :disabled="searching || submitting" @click="search">查询空闲</button>
        <button class="btn" :loading="submitting" :disabled="submitting" @click="submit()">提交预约</button>
      </view>
      <view v-if="error" class="error">{{ error }}</view>
      <view v-if="message" class="ok">{{ message }}</view>
    </view>
    <template v-if="candidates.length">
      <view class="divider-label">空闲会议室</view>
      <view class="room-grid">
        <view v-for="item in candidates" :key="item.room_id" class="card">
          <view class="card-head">{{ item.room_name }}</view>
          <view class="muted">{{ item.reason }}</view>
          <view class="muted">{{ formatRange(item.start_at, item.end_at) }}</view>
          <button class="btn card-action" :disabled="submitting" @click="submit(item.room_id)">预订此间</button>
        </view>
      </view>
    </template>
  </view>
</template>
