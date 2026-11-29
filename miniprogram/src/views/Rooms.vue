<script setup>
import { onMounted, ref } from "vue";
import { api } from "../api";
import { dictLabel, dictTagType, equipmentTags } from "../dict";
import { useRouter } from "../platform";
import MiniCheck from "./MiniCheck.vue";
import MiniNumber from "./MiniNumber.vue";

defineOptions({ options: { styleIsolation: "apply-shared" } });

const router = useRouter();
const rooms = ref([]);
const loading = ref(false);
const minCapacity = ref(1);
const needProjector = ref(false);
const needVideo = ref(false);
const needMicrophone = ref(false);
const error = ref("");

async function load() {
  if (loading.value) return;
  error.value = "";
  loading.value = true;
  try {
    const params = { min_capacity: minCapacity.value };
    if (needProjector.value) params.need_projector = true;
    if (needVideo.value) params.need_video = true;
    if (needMicrophone.value) params.need_microphone = true;
    rooms.value = await api.rooms(params);
  } catch (problem) {
    error.value = problem.message;
  } finally {
    loading.value = false;
  }
}

function roomImage(room) {
  const name = room.image_url?.split("/").pop()?.replace(/\.[^.]+$/, "");
  return name ? `/static/rooms/${name}.jpg` : "";
}

onMounted(load);
</script>

<template>
  <view class="panel">
    <view class="heading-3">会议室</view>
    <view class="toolbar">
      <text class="muted">最少人数</text>
      <MiniNumber v-model="minCapacity" :min="1" :max="200" />
      <view class="check-row">
        <MiniCheck v-model="needProjector" label="需要投影" />
        <MiniCheck v-model="needVideo" label="需要视频会议" />
        <MiniCheck v-model="needMicrophone" label="需要话筒" />
      </view>
      <button class="btn" :loading="loading" :disabled="loading" @click="load">筛选</button>
    </view>
    <view v-if="error" class="error">{{ error }}</view>
    <view v-else-if="!loading && !rooms.length" class="state">没有符合条件的会议室</view>
    <view class="room-grid">
      <view v-for="room in rooms" :key="room.id" class="card">
        <view class="card-head">
          <text>{{ room.name }}</text>
          <text class="tag" :class="dictTagType('room_active', room.is_active)">{{ dictLabel('room_active', room.is_active) }}</text>
        </view>
        <image v-if="roomImage(room)" :src="roomImage(room)" mode="aspectFill" class="room-photo" />
        <view v-else class="room-photo empty">暂无图片</view>
        <view class="room-facts">
          <view><text>校区</text><text>{{ room.campus }}</text></view>
          <view><text>楼栋</text><text>{{ room.building }}</text></view>
          <view><text>详细地址</text><text>{{ room.address || '—' }}</text></view>
          <view><text>负责部门</text><text>{{ room.department || '—' }}</text></view>
        </view>
        <view class="tag-row">
          <text v-for="tag in equipmentTags(room.equipment)" :key="tag" class="tag primary">{{ tag }}</text>
          <text v-if="!equipmentTags(room.equipment).length" class="tag info">无设备</text>
        </view>
        <view v-if="room.description" class="muted">{{ room.description }}</view>
        <button class="btn card-action" @click="router.push('/bookings/new', { room_id: room.id })">去预约</button>
      </view>
    </view>
  </view>
</template>
