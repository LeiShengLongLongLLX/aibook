<script setup>
import { confirmAction, formatRange } from "../platform";
import { onMounted, ref } from "vue";
import { api } from "../api";
import { dictLabel, dictTagType } from "../dict";

defineOptions({ options: { styleIsolation: "apply-shared" } });

const rows = ref([]);
const error = ref("");
const loading = ref(true);
const cancelling = ref(null);

async function load() {
  error.value = "";
  loading.value = true;
  try {
    rows.value = await api.bookings();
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
            <button
              v-if="row.status === 'confirmed'"
              class="text-link danger-link"
              :disabled="cancelling !== null"
              @click="cancel(row)"
            >
              取消
            </button>
          </view>
        </view>
      </view>
    </view></scroll-view>
    <view v-if="loading" class="state">正在加载预约记录…</view>
    <view v-else-if="!error && !rows.length" class="state">暂无预约记录</view>
  </view>
</template>
