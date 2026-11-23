<script setup>
import { onMounted, ref } from "vue";
import { api } from "../api";

const date = ref(new Date().toISOString().slice(0, 10));
const blocks = ref([]);
const error = ref("");

async function load() {
  error.value = "";
  try {
    blocks.value = await api.calendar(date.value);
  } catch (e) {
    error.value = e.message;
  }
}

onMounted(load);
</script>

<template>
  <div class="panel">
    <h3>当天占用</h3>
    <div class="field" style="max-width: 240px">
      <label>日期</label>
      <input v-model="date" type="date" @change="load" />
    </div>
    <div class="error" v-if="error">{{ error }}</div>
    <table class="table">
      <thead>
        <tr><th>房间</th><th>主题</th><th>时间</th><th>状态</th></tr>
      </thead>
      <tbody>
        <tr v-for="b in blocks" :key="`${b.room_id}-${b.booking_id}`">
          <td>{{ b.room_name }}</td>
          <td>{{ b.title }}</td>
          <td>{{ b.start_at }} ~ {{ b.end_at }}</td>
          <td>{{ b.status }}</td>
        </tr>
        <tr v-if="!blocks.length">
          <td colspan="4" class="muted">当天暂无预约</td>
        </tr>
      </tbody>
    </table>
  </div>
</template>
