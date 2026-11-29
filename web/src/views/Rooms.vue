<script setup>
import { onMounted, ref } from "vue";
import { useRouter } from "vue-router";
import { ElMessage } from "element-plus";
import { api } from "../api";
import { equipmentTags } from "../utils/dict";

const router = useRouter();
const rooms = ref([]);
const loading = ref(false);
const minCapacity = ref(1);
const needProjector = ref(false);
const needVideo = ref(false);
const needMicrophone = ref(false);

async function load() {
  loading.value = true;
  try {
    const params = { min_capacity: String(minCapacity.value) };
    if (needProjector.value) params.need_projector = "true";
    if (needVideo.value) params.need_video = "true";
    if (needMicrophone.value) params.need_microphone = "true";
    rooms.value = await api.rooms(params);
  } catch (e) {
    ElMessage.error(e.message);
  } finally {
    loading.value = false;
  }
}

function book(room) {
  router.push(`/bookings/new?room_id=${room.id}`);
}

onMounted(load);
</script>

<template>
  <div class="page-card">
    <h3 class="section-title">会议室</h3>
    <div class="toolbar">
      <span class="muted">最少人数</span>
      <el-input-number v-model="minCapacity" :min="1" :max="200" />
      <el-checkbox v-model="needProjector">需要投影</el-checkbox>
      <el-checkbox v-model="needVideo">需要视频会议</el-checkbox>
      <el-checkbox v-model="needMicrophone">需要话筒</el-checkbox>
      <el-button type="primary" :loading="loading" @click="load">筛选</el-button>
    </div>

    <el-empty v-if="!loading && !rooms.length" description="没有符合条件的会议室" />
    <el-row :gutter="16">
      <el-col v-for="room in rooms" :key="room.id" :xs="24" :sm="12" :md="8" style="margin-bottom: 16px">
        <el-card shadow="hover">
          <template #header>
            <div style="display: flex; justify-content: space-between; align-items: center">
              <span style="font-weight: 500">{{ room.name }}</span>
              <el-tag v-if="room.is_active" type="success" size="small">启用</el-tag>
              <el-tag v-else type="info" size="small">停用</el-tag>
            </div>
          </template>
          <div v-if="room.image_url" class="room-photo">
            <img :src="room.image_url" :alt="room.name" />
          </div>
          <div v-else class="room-photo room-photo-empty">暂无图片</div>
          <div class="room-facts">
            <div><span>校区</span><span>{{ room.campus }}</span></div>
            <div><span>楼栋</span><span>{{ room.building }}</span></div>
            <div><span>详细地址</span><span>{{ room.address || "—" }}</span></div>
            <div><span>负责部门</span><span>{{ room.department || "—" }}</span></div>
          </div>
          <div style="margin: 8px 0">
            <el-tag v-for="t in equipmentTags(room.equipment)" :key="t" size="small" style="margin-right: 6px">
              {{ t }}
            </el-tag>
            <el-tag v-if="!equipmentTags(room.equipment).length" size="small" type="info">无设备</el-tag>
          </div>
          <div class="muted" style="min-height: 20px">{{ room.description }}</div>
          <el-button type="primary" style="margin-top: 8px" @click="book(room)">去预约</el-button>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<style scoped>
.muted {
  color: #909399;
  font-size: 13px;
  line-height: 1.6;
}
.room-photo {
  height: 140px;
  border-radius: 6px;
  overflow: hidden;
  margin-bottom: 12px;
  background: #f7f9fc;
  display: flex;
  align-items: center;
  justify-content: center;
}
.room-photo img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}
.room-photo-empty {
  color: #c0c4cc;
  font-size: 13px;
  border: 1px dashed #c0c4cc;
  background: #f7f9fc;
}
.room-facts {
  display: grid;
  gap: 6px;
  margin-top: 4px;
  font-size: 13px;
  line-height: 1.6;
}
.room-facts > div {
  display: grid;
  grid-template-columns: 72px minmax(0, 1fr);
  column-gap: 12px;
}
.room-facts span:first-child {
  color: #606266;
}
.room-facts span:last-child {
  color: #303133;
}
</style>
