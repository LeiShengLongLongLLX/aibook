<script setup>
import { onMounted, ref } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import { api } from "../api";
import { dictLabel, equipmentTags } from "../utils/dict";
import { formatRange, toDateInputValue } from "../utils/date";

const rows = ref([]);
const loading = ref(false);
const editingId = ref(null);
const importing = ref(false);
const applying = ref(false);
const previewFile = ref("");
const previewRooms = ref([]);
const imageFile = ref(null);
const imagePreview = ref("");
const removeImage = ref(false);
const activeTab = ref("add");
const opsDate = ref(toDateInputValue(new Date()));
const calendarRows = ref([]);
const utilizationRows = ref([]);
const waitRows = ref([]);
const noShow = ref({ days: 30, total: 0, no_show: 0, rate: 0, rooms: [] });
const opsLoading = ref(false);

const emptyForm = () => ({
  name: "",
  capacity: 8,
  campus: "将军路校区",
  building: "集成电路学院楼",
  floor: "2F",
  address: "",
  department: "集成电路学院",
  equipment: { projector: true, video: false, whiteboard: false, microphone: false },
  description: "",
  is_active: true,
});

const form = ref(emptyForm());

function percent(rate) {
  return `${Math.round((Number(rate) || 0) * 1000) / 10}%`;
}

async function loadOps() {
  opsLoading.value = true;
  try {
    [calendarRows.value, utilizationRows.value, waitRows.value, noShow.value] = await Promise.all([
      api.calendar(opsDate.value),
      api.roomUtilization(opsDate.value),
      api.adminWaitlist(),
      api.roomNoShow(30),
    ]);
  } catch (e) {
    ElMessage.error(e.message);
  } finally {
    opsLoading.value = false;
  }
}

async function releaseNow() {
  try {
    const result = await api.releaseNoShows();
    ElMessage.success(`已释放 ${result.released} 条爽约预约`);
    await loadOps();
  } catch (e) {
    ElMessage.error(e.message);
  }
}

async function load() {
  loading.value = true;
  try {
    rows.value = await api.adminRooms();
  } catch (e) {
    ElMessage.error(e.message);
  } finally {
    loading.value = false;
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

function onImageChange(uploadFile) {
  const file = uploadFile?.raw;
  if (!file) return;
  if (imagePreview.value.startsWith("blob:")) URL.revokeObjectURL(imagePreview.value);
  imageFile.value = file;
  imagePreview.value = URL.createObjectURL(file);
  removeImage.value = false;
}

function startCreate() {
  editingId.value = null;
  form.value = emptyForm();
  clearImageChoice();
}

function startEdit(room) {
  editingId.value = room.id;
  activeTab.value = "add";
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
}

async function removeRoom(room) {
  try {
    await ElMessageBox.confirm(`确定删除「${room.name}」？已有预约记录时无法删除。`, "提示", { type: "warning" });
  } catch {
    return;
  }
  try {
    await api.deleteRoom(room.id);
    if (editingId.value === room.id) startCreate();
    ElMessage.success("会议室已删除");
    await load();
  } catch (e) {
    ElMessage.error(e.message);
  }
}

async function onUpload(options) {
  const file = options.file;
  importing.value = true;
  try {
    const data = await api.importRoomsPreview(file);
    previewFile.value = data.filename || file.name;
    previewRooms.value = data.rooms || [];
    ElMessage.success(`已识别 ${previewRooms.value.length} 间会议室，请确认后写入`);
  } catch (e) {
    previewFile.value = "";
    previewRooms.value = [];
    ElMessage.error(e.message);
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
  applying.value = true;
  try {
    const result = await api.importRoomsApply(previewRooms.value);
    ElMessage.success(`已写入知识库：新增 ${result.created}，更新 ${result.updated}`);
    clearPreview();
    await load();
  } catch (e) {
    ElMessage.error(e.message);
  } finally {
    applying.value = false;
  }
}

async function save() {
  try {
    let saved;
    if (editingId.value) {
      saved = await api.updateRoom(editingId.value, form.value);
      ElMessage.success("会议室已更新");
    } else {
      const { is_active, ...payload } = form.value;
      saved = await api.createRoom(payload);
      ElMessage.success("会议室已新增");
    }
    // 图片：先处理移除，再上传新图
    if (editingId.value && removeImage.value && !imageFile.value) {
      await api.deleteRoomImage(editingId.value);
    }
    if (imageFile.value && saved?.id) {
      await api.uploadRoomImage(saved.id, imageFile.value);
    }
    startCreate();
    await load();
    activeTab.value = "list";
  } catch (e) {
    ElMessage.error(e.message);
  }
}

onMounted(() => {
  load();
  loadOps();
});
</script>

<template>
  <div class="page-card">
    <h3 class="section-title">会议室管理</h3>
    <el-tabs v-model="activeTab">
      <el-tab-pane label="新增会议室" name="add">
        <div class="inner-box">
        <h4 class="sub-title">从文档补充会议室</h4>
    <p class="muted">上传 PDF / Word / TXT / Excel，系统先抽出文字，再交给大模型整理成会议室字段，确认预览后才会写入。</p>
    <div class="form-wrap" style="margin-bottom: 16px">
      <el-form label-width="90px">
        <el-row :gutter="16">
          <el-col :span="24">
            <el-form-item label="上传文档" class="upload-item">
              <el-upload
                :show-file-list="false"
                accept=".pdf,.doc,.docx,.txt,.xlsx"
                :http-request="onUpload"
                :disabled="importing || applying"
                style="width: 100%"
              >
                <div class="upload-box">
                  <el-icon><Upload /></el-icon>
                  <span>{{ importing ? "正在解析文档..." : "点击上传文档（PDF / Word / TXT / Excel）" }}</span>
                </div>
              </el-upload>
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>
    </div>

    <template v-if="previewRooms.length">
      <p class="muted">来自 {{ previewFile }}。同名会议室会更新，新名称会新增。</p>
      <el-table :data="previewRooms" size="small" border style="margin-bottom: 12px">
        <el-table-column prop="name" label="名称" min-width="160" />
        <el-table-column prop="capacity" label="容量" width="70" align="center" />
        <el-table-column label="位置" min-width="200">
          <template #default="{ row }">{{ row.campus }} {{ row.building }}{{ row.floor }}</template>
        </el-table-column>
        <el-table-column label="设备" min-width="140">
          <template #default="{ row }">{{ equipmentTags(row.equipment).join(" ") || "无" }}</template>
        </el-table-column>
        <el-table-column prop="description" label="说明" min-width="160" show-overflow-tooltip />
      </el-table>
      <div class="center" style="margin-bottom: 16px">
        <el-button type="primary" :loading="applying" @click="applyImport">确认写入</el-button>
        <el-button :disabled="applying" @click="clearPreview">取消</el-button>
      </div>
    </template>
        </div>

        <div class="inner-box">
        <h4 class="sub-title">{{ editingId ? "编辑会议室" : "新增会议室" }}</h4>
    <div class="form-wrap">
      <el-form label-width="90px">
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="名称"><el-input v-model="form.name" placeholder="四楼8433会议室" /></el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="容量"><el-input-number v-model="form.capacity" :min="1" :max="200" /></el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="校区"><el-input v-model="form.campus" /></el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="楼栋"><el-input v-model="form.building" /></el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="楼层"><el-input v-model="form.floor" /></el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="负责部门"><el-input v-model="form.department" /></el-form-item>
          </el-col>
          <el-col :span="24">
            <el-form-item label="详细地址"><el-input v-model="form.address" /></el-form-item>
          </el-col>
          <el-col :span="24">
            <el-form-item label="说明"><el-input v-model="form.description" /></el-form-item>
          </el-col>
          <el-col :span="24">
            <el-form-item label="设备">
              <el-checkbox v-model="form.equipment.projector">投影</el-checkbox>
              <el-checkbox v-model="form.equipment.video">视频会议</el-checkbox>
              <el-checkbox v-model="form.equipment.whiteboard">白板</el-checkbox>
              <el-checkbox v-model="form.equipment.microphone">话筒</el-checkbox>
            </el-form-item>
          </el-col>
          <el-col :span="24">
            <el-form-item label="会议室图片" class="image-item">
              <div class="room-image-box">
                <div class="room-image-preview">
                  <img v-if="imagePreview" :src="imagePreview" alt="会议室图片" />
                  <div v-else class="room-image-empty">暂无图片</div>
                </div>
                <div class="room-image-actions">
                  <el-upload
                    :show-file-list="false"
                    accept="image/jpeg,image/png,image/gif,image/webp"
                    :auto-upload="false"
                    :on-change="onImageChange"
                  >
                    <el-button>{{ imagePreview ? "更换图片" : "上传图片" }}</el-button>
                  </el-upload>
                  <el-button v-if="imagePreview" @click="dropImage">移除图片</el-button>
                </div>
              </div>
            </el-form-item>
          </el-col>
          <el-col v-if="editingId" :span="24">
            <el-form-item label="启用">
              <el-switch v-model="form.is_active" />
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>
      <div class="center" style="margin-top: 4px">
        <el-button type="primary" @click="save">{{ editingId ? "保存修改" : "新增会议室" }}</el-button>
        <el-button v-if="editingId" @click="startCreate">取消编辑</el-button>
      </div>
    </div>
      </div>

      </el-tab-pane>

      <el-tab-pane label="会议室管理" name="list">
        <el-table v-loading="loading" :data="rows" stripe>
      <el-table-column prop="name" label="名称" min-width="160" />
      <el-table-column prop="capacity" label="容量" width="80" align="center" />
      <el-table-column label="位置" min-width="200">
        <template #default="{ row }">{{ row.campus }} {{ row.building }}{{ row.floor }}</template>
      </el-table-column>
      <el-table-column label="设备" min-width="140">
        <template #default="{ row }">{{ equipmentTags(row.equipment).join(" ") || "无" }}</template>
      </el-table-column>
      <el-table-column label="状态" width="80" align="center">
        <template #default="{ row }">
          <el-tag :type="row.is_active ? 'success' : 'info'" size="small">{{ row.is_active ? "启用" : "停用" }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="130" align="center">
        <template #default="{ row }">
          <el-button link type="primary" @click="startEdit(row)">编辑</el-button>
          <el-button link type="danger" @click="removeRoom(row)">删除</el-button>
        </template>
      </el-table-column>
        </el-table>
      </el-tab-pane>

      <el-tab-pane label="占用日历" name="calendar">
        <div class="toolbar">
          <el-date-picker v-model="opsDate" type="date" value-format="YYYY-MM-DD" @change="loadOps" />
          <el-button @click="loadOps">刷新</el-button>
        </div>
        <el-table v-loading="opsLoading" :data="calendarRows" stripe>
          <el-table-column prop="room_name" label="房间" min-width="160" />
          <el-table-column prop="title" label="主题" min-width="140" />
          <el-table-column label="时间" min-width="220">
            <template #default="{ row }">{{ formatRange(row.start_at, row.end_at) }}</template>
          </el-table-column>
          <el-table-column label="状态" width="110">
            <template #default="{ row }">{{ dictLabel("booking_status", row.status) }}</template>
          </el-table-column>
        </el-table>
        <el-empty v-if="!opsLoading && !calendarRows.length" description="当天没有占用" />
      </el-tab-pane>

      <el-tab-pane label="利用率" name="utilization">
        <p class="muted">按工作日 08:00–21:00 计算已确认和已签到预约占开放时间的比例。周末开放时长为 0。</p>
        <el-table v-loading="opsLoading" :data="utilizationRows" stripe>
          <el-table-column prop="room_name" label="房间" min-width="180" />
          <el-table-column prop="booked_minutes" label="已占用分钟" width="120" />
          <el-table-column prop="open_minutes" label="开放分钟" width="110" />
          <el-table-column label="利用率" width="110">
            <template #default="{ row }">{{ percent(row.rate) }}</template>
          </el-table-column>
        </el-table>
      </el-tab-pane>

      <el-tab-pane label="候补排队" name="waitlist">
        <p class="muted">同一房间、重叠时段最多排队 20 人。爽约释放后，队首有 15 分钟确认。</p>
        <el-table v-loading="opsLoading" :data="waitRows" stripe>
          <el-table-column prop="room_name" label="房间" min-width="160" />
          <el-table-column label="用户" min-width="140">
            <template #default="{ row }">{{ row.user_name }}</template>
          </el-table-column>
          <el-table-column label="时间" min-width="220">
            <template #default="{ row }">{{ formatRange(row.start_at, row.end_at) }}</template>
          </el-table-column>
          <el-table-column label="状态" width="120">
            <template #default="{ row }">{{ row.status === "offered" ? "待确认" : "排队中" }}</template>
          </el-table-column>
        </el-table>
        <el-empty v-if="!opsLoading && !waitRows.length" description="当前没有候补" />
      </el-tab-pane>

      <el-tab-pane label="爽约率" name="noshow">
        <p class="muted">近 {{ noShow.days }} 天已开始的预约中，爽约 {{ noShow.no_show }} / {{ noShow.total }}，爽约率 {{ percent(noShow.rate) }}。开始后 15 分钟仍未签到会释放房间；只处理最近 24 小时内的预约，避免把上线前的记录都记成爽约。</p>
        <el-button type="primary" @click="releaseNow">立即释放爽约</el-button>
        <el-table v-loading="opsLoading" :data="noShow.rooms" stripe style="margin-top: 12px">
          <el-table-column prop="room_name" label="房间" min-width="180" />
          <el-table-column prop="no_show" label="爽约" width="90" />
          <el-table-column prop="total" label="已开始" width="90" />
          <el-table-column label="爽约率" width="110">
            <template #default="{ row }">{{ percent(row.rate) }}</template>
          </el-table-column>
        </el-table>
      </el-tab-pane>
    </el-tabs>
  </div>
</template>

<style scoped>
.muted {
  color: #909399;
  font-size: 13px;
  line-height: 1.6;
}
.center {
  text-align: center;
}
.sub-title {
  margin: 0 0 12px;
  font-size: 14px;
  font-weight: 600;
  color: #303133;
}
.inner-box {
  border: 1px solid #e5eaf1;
  border-radius: 8px;
  padding: 16px;
  margin-bottom: 16px;
}
.upload-item {
  align-items: center;
}
.upload-item :deep(.el-form-item__label) {
  display: flex;
  align-items: center;
  justify-content: flex-end;
}
.image-item {
  align-items: center;
}
.image-item :deep(.el-form-item__label) {
  display: flex;
  align-items: center;
  justify-content: flex-end;
}
.room-image-box {
  display: flex;
  align-items: center;
  gap: 16px;
  flex-wrap: wrap;
}
.room-image-preview {
  width: 320px;
  height: 200px;
  border: 1px dashed #c0c4cc;
  border-radius: 6px;
  overflow: hidden;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #f7f9fc;
}
.room-image-preview img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}
.room-image-empty {
  color: #c0c4cc;
  font-size: 13px;
}
.room-image-actions {
  display: flex;
  align-items: center;
  gap: 12px;
}
.room-image-actions :deep(.el-upload) {
  display: inline-block;
  width: auto;
}
</style>
