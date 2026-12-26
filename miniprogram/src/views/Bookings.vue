<script setup>
import MiniNumber from "./MiniNumber.vue";
import MiniSelect from "./MiniSelect.vue";
import { chinaDateTime, confirmAction, formatRange } from "../platform";
import { computed, onMounted, ref } from "vue";
import { api } from "../api";
import { dictLabel, dictTagType } from "../dict";

defineOptions({ options: { styleIsolation: "apply-shared" } });

const rows = ref([]);
const waiting = ref([]);
const rooms = ref([]);
const error = ref("");
const loading = ref(true);
const cancelling = ref(null);
const checking = ref(null);
const rescheduleRow = ref(null);
const rescheduleDate = ref("");
const rescheduleTime = ref("14:00");
const rescheduleDuration = ref(60);
const savingReschedule = ref(false);
const waitForm = ref({ room_id: "", date: "", time: "14:00", duration: 60, people: 1 });
const joining = ref(false);
const accepting = ref(null);

const bookableTimes = Array.from({ length: 26 }, (_, index) => {
  const hours = String(8 + Math.floor(index / 2)).padStart(2, "0");
  const time = `${hours}:${index % 2 ? "30" : "00"}`;
  return { value: time, label: time };
});
const roomOptions = computed(() => [
  { value: "", label: "选择会议室" },
  ...rooms.value.map((room) => ({ value: String(room.id), label: room.name })),
]);

function tomorrowStr() {
  const day = new Date(chinaDateTime());
  do {
    day.setUTCDate(day.getUTCDate() + 1);
  } while (day.getUTCDay() === 0 || day.getUTCDay() === 6);
  return day.toISOString().slice(0, 10);
}

function localParts(iso) {
  const local = chinaDateTime(iso);
  return { date: local.slice(0, 10), time: local.slice(11, 16) };
}

async function load() {
  error.value = "";
  loading.value = true;
  try {
    [rows.value, waiting.value, rooms.value] = await Promise.all([
      api.bookings(),
      api.myWaitlist(),
      api.rooms(),
    ]);
    if (!waitForm.value.date) waitForm.value.date = tomorrowStr();
  } catch (e) {
    error.value = e.message;
  } finally {
    loading.value = false;
  }
}

async function cancel(row) {
  if (cancelling.value !== null) return;
  cancelling.value = row.id;
  error.value = "";
  try {
    if (!await confirmAction(`确定取消「${row.room_name}」的预约吗？`, "提示")) return;
    await api.cancelBooking(row.id);
    await load();
    uni.showToast({ title: "已取消" });
  } catch (e) {
    error.value = e.message;
  } finally {
    cancelling.value = null;
  }
}

function openReschedule(row) {
  const start = localParts(row.start_at);
  const end = new Date(row.end_at);
  rescheduleRow.value = row;
  rescheduleDate.value = start.date;
  rescheduleTime.value = start.time;
  rescheduleDuration.value = Math.max(30, Math.round((end - new Date(row.start_at)) / 60000));
}

async function submitReschedule() {
  if (!rescheduleRow.value || savingReschedule.value) return;
  const startAt = new Date(`${rescheduleDate.value}T${rescheduleTime.value}:00+08:00`);
  const endAt = new Date(startAt.getTime() + Number(rescheduleDuration.value) * 60000);
  savingReschedule.value = true;
  error.value = "";
  try {
    await api.rescheduleBooking(rescheduleRow.value.id, {
      start_at: startAt.toISOString(),
      end_at: endAt.toISOString(),
    });
    rescheduleRow.value = null;
    await load();
    uni.showToast({ title: "已改期" });
  } catch (e) {
    error.value = e.message;
  } finally {
    savingReschedule.value = false;
  }
}

async function checkIn(row) {
  if (checking.value !== null) return;
  checking.value = row.id;
  error.value = "";
  try {
    await api.checkInBooking(row.id);
    await load();
    uni.showToast({ title: "已签到" });
  } catch (e) {
    error.value = e.message;
  } finally {
    checking.value = null;
  }
}

async function submitWait() {
  if (joining.value) return;
  if (!waitForm.value.room_id) {
    error.value = "请选择会议室";
    return;
  }
  const startAt = new Date(`${waitForm.value.date}T${waitForm.value.time}:00+08:00`);
  const endAt = new Date(startAt.getTime() + Number(waitForm.value.duration) * 60000);
  joining.value = true;
  error.value = "";
  try {
    await api.joinWaitlist({
      room_id: Number(waitForm.value.room_id),
      people: Number(waitForm.value.people),
      start_at: startAt.toISOString(),
      end_at: endAt.toISOString(),
    });
    await load();
    uni.showToast({ title: "已加入候补" });
  } catch (e) {
    error.value = e.message;
  } finally {
    joining.value = false;
  }
}

async function acceptWait(row) {
  if (accepting.value !== null) return;
  accepting.value = row.id;
  error.value = "";
  try {
    await api.confirmWaitlist(row.id);
    await load();
    uni.showToast({ title: "候补已转成预约" });
  } catch (e) {
    error.value = e.message;
  } finally {
    accepting.value = null;
  }
}

onMounted(load);
</script>

<template>
  <view class="panel">
    <view class="heading-3">我的预约</view>
    <view class="error" v-if="error">{{ error }}</view>
    <scroll-view scroll-x class="table-scroll"><view class="table">
      <view class="table-head">
        <view class="table-row">
          <view class="table-heading">房间</view>
          <view class="table-heading">主题</view>
          <view class="table-heading">人数</view>
          <view class="table-heading">时间</view>
          <view class="table-heading">状态</view>
          <view class="table-heading">操作</view>
        </view>
      </view>
      <view class="table-body">
        <view class="table-row" v-for="row in rows" :key="row.id">
          <view class="table-cell">{{ row.room_name }}</view>
          <view class="table-cell">{{ row.title }}</view>
          <view class="table-cell">{{ row.people }}</view>
          <view class="table-cell">{{ formatRange(row.start_at, row.end_at) }}</view>
          <view class="table-cell">
            <text class="tag" :class="dictTagType('booking_status', row.status)">{{ dictLabel('booking_status', row.status) }}</text>
          </view>
          <view class="table-cell">
            <view v-if="row.status === 'confirmed'" class="actions no-wrap">
              <button class="text-link" @click="openReschedule(row)">改期</button>
              <button class="text-link" :disabled="checking !== null" @click="checkIn(row)">签到</button>
              <button class="text-link danger-link" :disabled="cancelling !== null" @click="cancel(row)">取消</button>
            </view>
          </view>
        </view>
      </view>
    </view></scroll-view>
    <view v-if="loading" class="state">正在加载预约记录…</view>
    <view v-else-if="!error && !rows.length" class="state">暂无预约记录</view>

    <view class="heading-3 spaced-title">候补</view>
    <view class="form-wrap wait-form">
      <view class="field">
        <view>房间</view>
        <MiniSelect v-model="waitForm.room_id" :options="roomOptions" filterable />
      </view>
      <view class="field">
        <view>日期</view>
        <picker mode="date" :value="waitForm.date" @change="waitForm.date = $event.detail.value">
          <view class="picker-value">{{ waitForm.date }}<text class="picker-chevron">⌄</text></view>
        </picker>
      </view>
      <view class="field">
        <view>开始</view>
        <MiniSelect v-model="waitForm.time" :options="bookableTimes" />
      </view>
      <view class="field">
        <view>时长</view>
        <MiniNumber v-model="waitForm.duration" :min="30" :max="240" :step="30" />
      </view>
      <view class="field">
        <view>人数</view>
        <MiniNumber v-model="waitForm.people" :min="1" :max="200" />
      </view>
      <view class="actions">
        <button class="btn" :disabled="joining" @click="submitWait">{{ joining ? "提交中..." : "加入候补" }}</button>
      </view>
    </view>
    <scroll-view scroll-x class="table-scroll"><view class="table">
      <view class="table-head">
        <view class="table-row">
          <view class="table-heading">房间</view>
          <view class="table-heading">时间</view>
          <view class="table-heading">状态</view>
          <view class="table-heading">操作</view>
        </view>
      </view>
      <view class="table-body">
        <view class="table-row" v-for="row in waiting" :key="row.id">
          <view class="table-cell">{{ row.room_name }}</view>
          <view class="table-cell">{{ formatRange(row.start_at, row.end_at) }}</view>
          <view class="table-cell">{{ row.status === "offered" ? "可以确认" : "排队中" }}</view>
          <view class="table-cell">
            <button v-if="row.status === 'offered'" class="text-link" :disabled="accepting !== null" @click="acceptWait(row)">确认预约</button>
          </view>
        </view>
      </view>
    </view></scroll-view>
    <view v-if="!loading && !waiting.length" class="state">暂无候补</view>

    <view v-if="rescheduleRow" class="password-mask" @click="rescheduleRow = null">
      <view class="panel password-dialog" @click.stop>
        <view class="password-dialog-title">改期</view>
        <view class="field">
          <view>日期</view>
          <picker mode="date" :value="rescheduleDate" @change="rescheduleDate = $event.detail.value">
            <view class="picker-value">{{ rescheduleDate }}<text class="picker-chevron">⌄</text></view>
          </picker>
        </view>
        <view class="field">
          <view>开始</view>
          <MiniSelect v-model="rescheduleTime" :options="bookableTimes" />
        </view>
        <view class="field">
          <view>时长</view>
          <MiniNumber v-model="rescheduleDuration" :min="30" :max="240" :step="30" />
        </view>
        <view class="actions">
          <button class="btn ghost" @click="rescheduleRow = null">取消</button>
          <button class="btn" :disabled="savingReschedule" @click="submitReschedule">{{ savingReschedule ? "保存中..." : "保存" }}</button>
        </view>
      </view>
    </view>
  </view>
</template>
