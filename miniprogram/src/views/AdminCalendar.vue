<script setup>
import { chinaDateTime, formatRange } from "../platform";
import { onMounted, ref } from "vue";
import { api } from "../api";
import { dictLabel, dictTagType } from "../dict";

defineOptions({ options: { styleIsolation: "apply-shared" } });

const date = ref(chinaDateTime().slice(0, 10));
const blocks = ref([]);
const error = ref("");
const loading = ref(true);
let version = 0;

async function load() {
  const request = ++version;
  error.value = "";
  loading.value = true;
  try {
    const next = await api.calendar(date.value);
    if (request === version) blocks.value = next;
  } catch (e) {
    if (request === version) error.value = e.message;
  } finally {
    if (request === version) loading.value = false;
  }
}

function selectDate(event) {
  date.value = event.detail.value;
  blocks.value = [];
  load();
}

onMounted(load);
</script>

<template>
  <view class="panel">
    <view class="heading-3">当天占用</view>
    <view class="toolbar">
      <picker mode="date" :value="date" @change="selectDate">
        <view class="picker-value calendar-date">{{ date }}<text class="picker-chevron">⌄</text></view>
      </picker>
      <button class="btn ghost" :disabled="loading" @click="load">刷新</button>
    </view>
    <view class="error" v-if="error">{{ error }}</view>
    <scroll-view scroll-x class="table-scroll"><view class="table">
      <view class="table-head">
        <view class="table-row"><view class="table-heading">房间</view><view class="table-heading">主题</view><view class="table-heading">时间</view><view class="table-heading">状态</view></view>
      </view>
      <view class="table-body">
        <view class="table-row" v-for="b in blocks" :key="`${b.room_id}-${b.booking_id}`">
          <view class="table-cell">{{ b.room_name }}</view>
          <view class="table-cell">{{ b.title }}</view>
          <view class="table-cell">{{ formatRange(b.start_at, b.end_at) }}</view>
          <view class="table-cell"><text class="tag" :class="dictTagType('booking_status', b.status)">{{ dictLabel('booking_status', b.status) }}</text></view>
        </view>
      </view>
    </view></scroll-view>
    <view v-if="loading" class="state">正在加载占用日历…</view>
    <view v-else-if="!error && !blocks.length" class="state">当天暂无预约</view>
  </view>
</template>
