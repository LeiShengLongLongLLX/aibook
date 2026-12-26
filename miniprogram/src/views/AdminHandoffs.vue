<script setup>
import { displayDateTime } from "../platform";
import { onMounted, ref } from "vue";
import { api } from "../api";

defineOptions({ options: { styleIsolation: "apply-shared" } });

const loading = ref(true);
const handoffs = ref([]);
const risks = ref([]);
const error = ref("");
const success = ref("");

const reasonText = {
  manual: "用户要求",
  complaint: "投诉",
  abuse: "不当内容",
  privilege: "越权订房",
};

async function load() {
  loading.value = true;
  error.value = "";
  try {
    [handoffs.value, risks.value] = await Promise.all([api.handoffs(), api.analyticsRisks()]);
  } catch (e) {
    error.value = e.message;
  } finally {
    loading.value = false;
  }
}

async function closeTicket(row) {
  error.value = "";
  success.value = "";
  try {
    await api.closeHandoff(row.id);
    success.value = "已标记处理";
    await load();
  } catch (e) {
    error.value = e.message;
  }
}

onMounted(load);
</script>

<template>
  <view class="panel">
    <view class="heading-3">转人工</view>
    <view class="paragraph muted">Router 判定投诉、不当内容或越权订房后，摘要会出现在这里。</view>
    <view v-if="error" class="error">{{ error }}</view>
    <view v-if="success" class="ok">{{ success }}</view>
    <scroll-view scroll-x class="table-scroll"><view class="table">
      <view class="table-head">
        <view class="table-row">
          <view class="table-heading">时间</view>
          <view class="table-heading">用户</view>
          <view class="table-heading">原因</view>
          <view class="table-heading">摘要</view>
          <view class="table-heading">状态</view>
          <view class="table-heading">操作</view>
        </view>
      </view>
      <view class="table-body">
        <view class="table-row" v-for="row in handoffs" :key="row.id">
          <view class="table-cell">{{ displayDateTime(row.created_at) }}</view>
          <view class="table-cell">{{ row.user_name }}（{{ row.employee_no }}）</view>
          <view class="table-cell">{{ reasonText[row.reason] || row.reason }}</view>
          <view class="table-cell">{{ row.summary }}</view>
          <view class="table-cell">{{ row.status === "open" ? "待处理" : "已处理" }}</view>
          <view class="table-cell">
            <button v-if="row.status === 'open'" class="text-link" @click="closeTicket(row)">标记处理</button>
          </view>
        </view>
      </view>
    </view></scroll-view>
    <view v-if="loading" class="state">正在加载转人工记录…</view>
    <view v-else-if="!error && !handoffs.length" class="state">还没有转人工记录</view>

    <view class="heading-3 spaced-title">取消风险</view>
    <view class="paragraph muted">Analytics 按近 30 天的取消次数提示。没有签到记录，不会自动禁订。</view>
    <scroll-view scroll-x class="table-scroll"><view class="table">
      <view class="table-head">
        <view class="table-row">
          <view class="table-heading">用户</view>
          <view class="table-heading">取消次数</view>
          <view class="table-heading">风险</view>
          <view class="table-heading">说明</view>
        </view>
      </view>
      <view class="table-body">
        <view class="table-row" v-for="row in risks" :key="row.employee_no">
          <view class="table-cell">{{ row.user_name }}（{{ row.employee_no }}）</view>
          <view class="table-cell">{{ row.cancel_count }}</view>
          <view class="table-cell">{{ row.level }}</view>
          <view class="table-cell">{{ row.note }}</view>
        </view>
      </view>
    </view></scroll-view>
    <view v-if="!loading && !risks.length" class="state">近 30 天没有需要提示的取消风险</view>
  </view>
</template>
