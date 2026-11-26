<script setup>
import { onMounted, ref } from "vue";
import { api } from "../api";

const rows = ref([]);
const error = ref("");
const success = ref("");
const editingId = ref(null);
const importing = ref(false);
const applying = ref(false);
const previewFile = ref("");
const previewRooms = ref([]);
const uploadAccept = ".pdf,.doc,.docx,.txt,.xlsx,application/pdf,application/msword,application/vnd.openxmlformats-officedocument.wordprocessingml.document,text/plain,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet";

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
const imageFile = ref(null);
const imagePreview = ref("");
const removeImage = ref(false);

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

function clearImageChoice() {
  if (imagePreview.value.startsWith("blob:")) URL.revokeObjectURL(imagePreview.value);
  imageFile.value = null;
  imagePreview.value = "";
  removeImage.value = false;
}

function dropImage() {
  if (imagePreview.value.startsWith("blob:")) URL.revokeObjectURL(imagePreview.value);
  imageFile.value = null;
  imagePreview.value = "";
  removeImage.value = true;
}

function startCreate() {
  editingId.value = null;
  form.value = emptyForm();
  clearImageChoice();
  error.value = "";
  success.value = "";
}

function onImage(event) {
  const file = event.target.files?.[0];
  event.target.value = "";
  if (!file) return;
  if (imagePreview.value.startsWith("blob:")) URL.revokeObjectURL(imagePreview.value);
  imageFile.value = file;
  imagePreview.value = URL.createObjectURL(file);
  removeImage.value = false;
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
  clearImageChoice();
  imagePreview.value = room.image_url || "";
  error.value = "";
  success.value = "";
}

async function removeRoom(room) {
  if (!window.confirm(`确定删除「${room.name}」？已有预约记录时无法删除。`)) return;
  error.value = "";
  success.value = "";
  try {
    await api.deleteRoom(room.id);
    if (editingId.value === room.id) startCreate();
    success.value = "会议室已删除";
    await load();
  } catch (e) {
    error.value = e.message;
  }
}

async function onUpload(event) {
  const file = event.target.files?.[0];
  event.target.value = "";
  if (!file) return;
  error.value = "";
  success.value = "";
  importing.value = true;
  try {
    const data = await api.importRoomsPreview(file);
    previewFile.value = data.filename || file.name;
    previewRooms.value = data.rooms || [];
    success.value = `已从 ${previewFile.value} 识别 ${previewRooms.value.length} 间会议室，确认后写入`;
  } catch (e) {
    previewFile.value = "";
    previewRooms.value = [];
    error.value = e.message;
  } finally {
    importing.value = false;
  }
}

function clearPreview() {
  previewFile.value = "";
  previewRooms.value = [];
}

async function applyImport() {
  if (!previewRooms.value.length) return;
  error.value = "";
  success.value = "";
  applying.value = true;
  try {
    const result = await api.importRoomsApply(previewRooms.value);
    success.value = `已写入知识库：新增 ${result.created}，更新 ${result.updated}`;
    clearPreview();
    await load();
  } catch (e) {
    error.value = e.message;
  } finally {
    applying.value = false;
  }
}

async function save() {
  error.value = "";
  success.value = "";
  try {
    let saved;
    if (editingId.value) {
      saved = await api.updateRoom(editingId.value, form.value);
      success.value = "会议室已更新";
    } else {
      const { is_active, ...payload } = form.value;
      saved = await api.createRoom(payload);
      success.value = "会议室已新增";
    }
    if (removeImage.value && !imageFile.value && editingId.value) {
      await api.deleteRoomImage(editingId.value);
    }
    if (imageFile.value && saved?.id) {
      await api.uploadRoomImage(saved.id, imageFile.value);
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

    <h4>从文档补充会议室</h4>
    <p class="muted">上传 PDF、Word、TXT 或 Excel。系统先抽出文字，再交给外部大模型整理成会议室字段。确认预览后才会写入。</p>
    <div class="field">
      <label>上传文档（PDF、Word、TXT、Excel）</label>
      <input type="file" :accept="uploadAccept" :disabled="importing || applying" @change="onUpload" />
    </div>
    <p class="muted" v-if="importing">正在解析文档...</p>

    <div v-if="previewRooms.length" style="margin-bottom: 16px">
      <p class="muted">来自 {{ previewFile }}。同名会议室会更新，新名称会新增。</p>
      <table class="table">
        <thead>
          <tr><th>名称</th><th>容量</th><th>位置</th><th>设备</th><th>说明</th></tr>
        </thead>
        <tbody>
          <tr v-for="room in previewRooms" :key="room.name">
            <td>{{ room.name }}</td>
            <td>{{ room.capacity }}</td>
            <td>{{ room.campus }} {{ room.building }}{{ room.floor }}</td>
            <td>{{ equipmentText(room.equipment) }}</td>
            <td>{{ room.description }}</td>
          </tr>
        </tbody>
      </table>
      <div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:8px">
        <button class="btn" :disabled="applying" @click="applyImport">
          {{ applying ? "写入中..." : "写入知识库" }}
        </button>
        <button class="btn ghost" :disabled="applying" @click="clearPreview">取消</button>
      </div>
    </div>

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
      <div class="field" style="grid-column: 1 / -1">
        <label>会议室图片</label>
        <img v-if="imagePreview" class="room-form-photo" :src="imagePreview" alt="会议室图片预览" />
        <div v-else class="room-photo empty">暂无图片</div>
        <input type="file" accept="image/jpeg,image/png,image/gif,image/webp" @change="onImage" />
        <button
          v-if="imagePreview"
          class="btn ghost"
          type="button"
          @click="dropImage"
        >
          移除图片
        </button>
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
          <td>
            <div style="display:flex;gap:8px;flex-wrap:wrap">
              <button class="btn ghost" @click="startEdit(r)">编辑</button>
              <button class="btn danger" v-if="editingId === r.id" @click="removeRoom(r)">删除</button>
            </div>
          </td>
        </tr>
      </tbody>
    </table>
  </div>
</template>
