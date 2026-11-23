<script setup>
import { onMounted, ref } from "vue";
import { api } from "../api";

const rows = ref([]);
const error = ref("");
const success = ref("");
const editingId = ref(null);

const emptyForm = () => ({
  name: "",
  capacity: 8,
  campus: "将军路校区",
  building: "集成电路学院楼",
  floor: "2F",
  address: "",
  department: "集成电路学院",
  equipment: {
    projector: true,
    video: false,
    whiteboard: false,
    microphone: false,
  },
  description: "",
  is_active: true,
});

const form = ref(emptyForm());

function equipmentText(eq = {}) {
  const parts = [];
  if (eq.projector) parts.push("投影");
  if (eq.video) parts.push("视频");
  if (eq.whiteboard) parts.push("白板");
  if (eq.microphone) parts.push("话筒");
  return parts.join(" ") || "无";
}

async function load() {
  try {
    rows.value = await api.adminRooms();
  } catch (e) {
    error.value = e.message;
  }
}

function startCreate() {
  editingId.value = null;
  form.value = emptyForm();
  error.value = "";
  success.value = "";
}

function startEdit(room) {
  editingId.value = room.id;
  form.value = {
    name: room.name,
    capacity: room.capacity,
    campus: room.campus,
    building: room.building,
    floor: room.floor,
    address: room.address || "",
    department: room.department || "集成电路学院",
    equipment: {
      projector: !!room.equipment?.projector,
      video: !!room.equipment?.video,
      whiteboard: !!room.equipment?.whiteboard,
      microphone: !!room.equipment?.microphone,
    },
    description: room.description || "",
    is_active: !!room.is_active,
  };
  error.value = "";
  success.value = "";
}

async function save() {
  error.value = "";
  success.value = "";
  try {
    if (editingId.value) {
      await api.updateRoom(editingId.value, form.value);
      success.value = "会议室已更新";
    } else {
      const { is_active, ...payload } = form.value;
      await api.createRoom(payload);
      success.value = "会议室已新增";
    }
    startCreate();
    await load();
  } catch (e) {
    error.value = e.message;
  }
}

onMounted(load);
</script>

<template>
  <div class="panel">
    <h3>管理会议室（本地知识库）</h3>
    <p class="muted">仅管理员可访问。这里的数据会用于对话查房与列表展示。</p>

    <div class="grid two">
      <div class="field"><label>名称</label><input v-model="form.name" placeholder="四楼8433会议室" /></div>
      <div class="field"><label>容量</label><input v-model.number="form.capacity" type="number" /></div>
      <div class="field"><label>校区</label><input v-model="form.campus" /></div>
      <div class="field"><label>楼栋</label><input v-model="form.building" /></div>
      <div class="field"><label>楼层</label><input v-model="form.floor" /></div>
      <div class="field"><label>负责部门</label><input v-model="form.department" /></div>
      <div class="field" style="grid-column: 1 / -1">
        <label>详细地址</label>
        <input v-model="form.address" />
      </div>
      <div class="field" style="grid-column: 1 / -1">
        <label>说明</label>
        <input v-model="form.description" />
      </div>
    </div>

    <div style="display:flex;gap:16px;flex-wrap:wrap;margin-bottom:8px">
      <label style="display:flex;gap:6px;align-items:center">
        <input v-model="form.equipment.projector" type="checkbox" /> 投影
      </label>
      <label style="display:flex;gap:6px;align-items:center">
        <input v-model="form.equipment.video" type="checkbox" /> 视频会议
      </label>
      <label style="display:flex;gap:6px;align-items:center">
        <input v-model="form.equipment.whiteboard" type="checkbox" /> 白板
      </label>
      <label style="display:flex;gap:6px;align-items:center">
        <input v-model="form.equipment.microphone" type="checkbox" /> 话筒
      </label>
      <label v-if="editingId" style="display:flex;gap:6px;align-items:center">
        <input v-model="form.is_active" type="checkbox" /> 启用
      </label>
    </div>

    <div style="display:flex;gap:8px;flex-wrap:wrap">
      <button class="btn" @click="save">{{ editingId ? "保存修改" : "新增会议室" }}</button>
      <button class="btn ghost" v-if="editingId" @click="startCreate">取消编辑</button>
    </div>

    <div class="error" v-if="error">{{ error }}</div>
    <div class="ok" v-if="success">{{ success }}</div>

    <table class="table" style="margin-top: 16px">
      <thead>
        <tr><th>名称</th><th>容量</th><th>校区/位置</th><th>设备配置</th><th>状态</th><th>操作</th></tr>
      </thead>
      <tbody>
        <tr v-for="r in rows" :key="r.id">
          <td>{{ r.name }}</td>
          <td>{{ r.capacity }}</td>
          <td>{{ r.campus }} {{ r.building }}{{ r.floor }}</td>
          <td>{{ equipmentText(r.equipment) }}</td>
          <td>{{ r.is_active ? "启用" : "停用" }}</td>
          <td><button class="btn ghost" @click="startEdit(r)">编辑</button></td>
        </tr>
      </tbody>
    </table>
  </div>
</template>
