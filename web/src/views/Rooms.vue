<script setup>
import { onMounted, ref } from "vue";
import { useRouter } from "vue-router";
import { api } from "../api";

const router = useRouter();
const rooms = ref([]);
const minCapacity = ref(1);
const needProjector = ref(false);
const error = ref("");

async function load() {
  error.value = "";
  try {
    const params = { min_capacity: String(minCapacity.value) };
    if (needProjector.value) params.need_projector = "true";
    rooms.value = await api.rooms(params);
  } catch (e) {
    error.value = e.message;
  }
}

function book(room) {
  router.push(`/bookings/new?room_id=${room.id}&people=${minCapacity.value}`);
}

onMounted(load);
</script>

<template>
  <div class="panel">
    <h3>会议室列表</h3>
    <div class="grid two">
      <div class="field">
        <label>最少人数</label>
        <input v-model.number="minCapacity" type="number" min="1" />
      </div>
      <div class="field">
        <label>需要投影</label>
        <select v-model="needProjector">
          <option :value="false">不限</option>
          <option :value="true">只要有投影</option>
        </select>
      </div>
    </div>
    <button class="btn ghost" @click="load">筛选</button>
    <div class="error" v-if="error">{{ error }}</div>
    <div class="grid two" style="margin-top: 16px">
      <div v-for="room in rooms" :key="room.id" class="card">
        <h4>{{ room.name }}</h4>
        <div class="muted">{{ room.building }}{{ room.floor }} · 容量 {{ room.capacity }}</div>
        <div style="margin: 8px 0">
          <span class="tag" v-if="room.has_projector">投影</span>
          <span class="tag" v-if="room.has_video">视频</span>
          <span class="tag" v-if="room.has_whiteboard">白板</span>
        </div>
        <p class="muted">{{ room.description }}</p>
        <button class="btn" @click="book(room)">去预约</button>
      </div>
    </div>
  </div>
</template>
