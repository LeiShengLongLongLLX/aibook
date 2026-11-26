<script setup>
import { onMounted, ref } from "vue";
import { useRouter } from "vue-router";
import { api } from "../api";

const router = useRouter();
const rooms = ref([]);
const minCapacity = ref(1);
const needProjector = ref(false);
const needVideo = ref(false);
const needMicrophone = ref(false);
const error = ref("");

function equipmentTags(eq = {}) {
  const tags = [];
  if (eq.projector) tags.push("投影");
  if (eq.video) tags.push("视频会议");
  if (eq.whiteboard) tags.push("白板");
  if (eq.microphone) tags.push("话筒");
  return tags;
}

async function load() {
  error.value = "";
  try {
    const params = { min_capacity: String(minCapacity.value) };
    if (needProjector.value) params.need_projector = "true";
    if (needVideo.value) params.need_video = "true";
    if (needMicrophone.value) params.need_microphone = "true";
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
      <div class="field">
        <label>需要视频会议</label>
        <select v-model="needVideo">
          <option :value="false">不限</option>
          <option :value="true">需要</option>
        </select>
      </div>
      <div class="field">
        <label>需要话筒</label>
        <select v-model="needMicrophone">
          <option :value="false">不限</option>
          <option :value="true">需要</option>
        </select>
      </div>
    </div>
    <button class="btn ghost" @click="load">筛选</button>
    <div class="error" v-if="error">{{ error }}</div>
    <div class="room-grid">
      <div v-for="room in rooms" :key="room.id" class="card room-card">
        <h4>{{ room.name }}</h4>
        <img v-if="room.image_url" class="room-photo" :src="room.image_url" :alt="room.name" />
        <div v-else class="room-photo empty">暂无图片</div>
        <div class="room-facts">
          <div><span>校区</span><span>{{ room.campus }}</span></div>
          <div><span>楼栋</span><span>{{ room.building }}</span></div>
          <div><span>详细地址</span><span>{{ room.address || "—" }}</span></div>
          <div><span>负责部门</span><span>{{ room.department || "—" }}</span></div>
          <div><span>容量</span><span>{{ room.capacity }} 人</span></div>
        </div>
        <div style="margin: 8px 0">
          <span class="tag" v-for="t in equipmentTags(room.equipment)" :key="t">{{ t }}</span>
        </div>
        <p class="muted room-desc">{{ room.description }}</p>
        <button class="btn" @click="book(room)">去预约</button>
      </div>
    </div>
  </div>
</template>
