<script setup>
import { onMounted, ref } from "vue";
import { api } from "../api";

const rows = ref([]);
const error = ref("");
const form = ref({
  name: "",
  capacity: 8,
  building: "A栋",
  floor: "3F",
  has_projector: true,
  has_video: false,
  has_whiteboard: true,
  description: "",
});

async function load() {
  try {
    rows.value = await api.adminRooms();
  } catch (e) {
    error.value = e.message;
  }
}

async function createRoom() {
  error.value = "";
  try {
    await api.createRoom(form.value);
    form.value.name = "";
    await load();
  } catch (e) {
    error.value = e.message;
  }
}

onMounted(load);
</script>

<template>
  <div class="panel">
    <h3>管理会议室</h3>
    <p class="muted">请使用管理员账号 A001 登录。</p>
    <div class="grid two">
      <div class="field"><label>名称</label><input v-model="form.name" placeholder="D401" /></div>
      <div class="field"><label>容量</label><input v-model.number="form.capacity" type="number" /></div>
      <div class="field"><label>楼栋</label><input v-model="form.building" /></div>
      <div class="field"><label>楼层</label><input v-model="form.floor" /></div>
    </div>
    <label style="display:flex;gap:8px;align-items:center;margin-bottom:8px">
      <input v-model="form.has_projector" type="checkbox" /> 投影
    </label>
    <button class="btn" @click="createRoom">新增</button>
    <div class="error" v-if="error">{{ error }}</div>
    <table class="table" style="margin-top: 16px">
      <thead>
        <tr><th>名称</th><th>容量</th><th>位置</th><th>设备</th><th>状态</th></tr>
      </thead>
      <tbody>
        <tr v-for="r in rows" :key="r.id">
          <td>{{ r.name }}</td>
          <td>{{ r.capacity }}</td>
          <td>{{ r.building }}{{ r.floor }}</td>
          <td>
            {{ r.has_projector ? "投影 " : "" }}
            {{ r.has_video ? "视频 " : "" }}
            {{ r.has_whiteboard ? "白板" : "" }}
          </td>
          <td>{{ r.is_active ? "启用" : "停用" }}</td>
        </tr>
      </tbody>
    </table>
  </div>
</template>
