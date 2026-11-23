<script setup>
import { onMounted, ref } from "vue";
import { api } from "../api";

const rows = ref([]);
const error = ref("");

async function load() {
  error.value = "";
  try {
    rows.value = await api.bookings();
  } catch (e) {
    error.value = e.message;
  }
}

async function cancel(id) {
  try {
    await api.cancelBooking(id);
    await load();
  } catch (e) {
    error.value = e.message;
  }
}

onMounted(load);
</script>

<template>
  <div class="panel">
    <h3>我的预约</h3>
    <div class="error" v-if="error">{{ error }}</div>
    <table class="table">
      <thead>
        <tr>
          <th>房间</th>
          <th>主题</th>
          <th>人数</th>
          <th>时间</th>
          <th>状态</th>
          <th>操作</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="row in rows" :key="row.id">
          <td>{{ row.room_name }}</td>
          <td>{{ row.title }}</td>
          <td>{{ row.people }}</td>
          <td>{{ row.start_at }} ~ {{ row.end_at }}</td>
          <td>
            <span class="tag" :class="{ warn: row.status !== 'confirmed' }">{{ row.status }}</span>
          </td>
          <td>
            <button
              v-if="row.status === 'confirmed'"
              class="btn danger"
              @click="cancel(row.id)"
            >
              取消
            </button>
          </td>
        </tr>
      </tbody>
    </table>
  </div>
</template>
