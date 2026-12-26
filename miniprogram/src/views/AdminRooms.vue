<script setup>
import { chinaDateTime, chooseDocument, chooseImage, confirmAction, formatRange, uploadNamedDocument } from "../platform";
import { onMounted, ref } from "vue";
import { api, assetUrl } from "../api";
import { dictLabel, dictTagType, EQUIPMENT_KEYS, EQUIPMENT_LABELS, equipmentTags } from "../dict";
import MiniCheck from "./MiniCheck.vue";
import MiniNumber from "./MiniNumber.vue";
import MiniTabs from "./MiniTabs.vue";

defineOptions({ options: { styleIsolation: "apply-shared" } });

const rows = ref([]);
const error = ref("");
const success = ref("");
const editingId = ref(null);
const importing = ref(false);
const applying = ref(false);
const previewFile = ref("");
const previewRooms = ref([]);
const saving = ref(false);
const loading = ref(true);
const deleting = ref(null);
const activeTab = ref("add");
const tabs = [
  { value: "add", label: "新增会议室" },
  { value: "list", label: "会议室管理" },
  { value: "calendar", label: "占用日历" },
  { value: "utilization", label: "利用率" },
  { value: "waitlist", label: "候补排队" },
  { value: "noshow", label: "爽约率" },
];
const opsDate = ref(chinaDateTime().slice(0, 10));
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
  return equipmentTags(eq).join(" ") || "无";
}

function percent(rate) {
  return `${Math.round((Number(rate) || 0) * 1000) / 10}%`;
}

async function loadOps() {
  opsLoading.value = true;
  error.value = "";
  try {
    [calendarRows.value, utilizationRows.value, waitRows.value, noShow.value] = await Promise.all([
      api.calendar(opsDate.value),
      api.roomUtilization(opsDate.value),
      api.adminWaitlist(),
      api.roomNoShow(30),
    ]);
  } catch (e) {
    error.value = e.message;
  } finally {
    opsLoading.value = false;
  }
}

function selectOpsDate(event) {
  opsDate.value = event.detail.value;
  loadOps();
}

async function releaseNow() {
  error.value = "";
  success.value = "";
  try {
    const result = await api.releaseNoShows();
    success.value = `已释放 ${result.released} 条爽约预约`;
    await loadOps();
  } catch (e) {
    error.value = e.message;
  }
}

async function load() {
  loading.value = true;
  try {
    rows.value = await api.adminRooms();
  } catch (e) {
    error.value = e.message;
  } finally {
    loading.value = false;
  }
}

function clearImageChoice() {
  imageFile.value = null;
  imagePreview.value = "";
  removeImage.value = false;
}

function dropImage() {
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

async function onImage() {
  try {
    const file = await chooseImage();
    if (!file) return;
    imageFile.value = file;
    imagePreview.value = file;
    removeImage.value = false;
  } catch (e) {
    error.value = e.message;
  }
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
  imagePreview.value = assetUrl(room.image_url) || "";
  error.value = "";
  success.value = "";
}

async function removeRoom(room) {
  if (deleting.value !== null) return;
  deleting.value = room.id;
  error.value = "";
  success.value = "";
  try {
    if (!await confirmAction(`确定删除「${room.name}」？已有预约记录时无法删除。`, "提示")) return;
    await api.deleteRoom(room.id);
    if (editingId.value === room.id) startCreate();
    success.value = "会议室已删除";
    await load();
  } catch (e) {
    error.value = e.message;
  } finally {
    deleting.value = null;
  }
}

async function onUpload() {
  error.value = "";
  success.value = "";
  importing.value = true;
  try {
    const file = await chooseDocument();
    if (!file) return;
    const data = await uploadNamedDocument(file, api.importRoomsPreview);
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
  if (saving.value) return;
  error.value = "";
  success.value = "";
  saving.value = true;
  const editing = Boolean(editingId.value);
  try {
    if (editing) {
      await api.updateRoom(editingId.value, form.value);
    } else {
      const { is_active, ...payload } = form.value;
      const created = await api.createRoom(payload);
      editingId.value = created.id;
    }
    if (removeImage.value && !imageFile.value && editing) {
      await api.deleteRoomImage(editingId.value);
    }
    if (imageFile.value) {
      await api.uploadRoomImage(editingId.value, imageFile.value);
    }
    startCreate();
    activeTab.value = "list";
    success.value = editing ? "会议室已更新" : "会议室已新增";
    await load();
  } catch (e) {
    error.value = e.message;
  } finally {
    saving.value = false;
  }
}

onMounted(() => {
  load();
  loadOps();
});
</script>

<template>
  <view class="panel">
    <view class="heading-3">会议室管理</view>
    <MiniTabs v-model="activeTab" :items="tabs" />
    <view v-if="error" class="error">{{ error }}</view>
    <view v-if="success" class="ok">{{ success }}</view>

    <template v-if="activeTab === 'add'">
      <view class="inner-box">
        <view class="heading-4">从文档补充会议室</view>
        <view class="paragraph muted">上传 PDF / Word / TXT / Excel，确认预览后将解析结果写入。</view>
        <button class="upload-box" :disabled="importing || applying" @click="onUpload">
          <image class="ui-icon" src="/static/icons/upload.svg" mode="aspectFit" />
          {{ importing ? '正在解析文档…' : '从微信聊天选择文档' }}
        </button>

        <template v-if="previewRooms.length">
          <view class="paragraph muted">来自 {{ previewFile }}。同名会议室会更新，新名称会新增。</view>
          <scroll-view scroll-x class="table-scroll">
            <view class="table">
              <view class="table-head">
                <view class="table-row"><view class="table-heading">名称</view><view class="table-heading">容量</view><view class="table-heading">位置</view><view class="table-heading">设备</view><view class="table-heading">说明</view></view>
              </view>
              <view class="table-body">
                <view v-for="room in previewRooms" :key="room.name" class="table-row">
                  <view class="table-cell">{{ room.name }}</view>
                  <view class="table-cell">{{ room.capacity }}</view>
                  <view class="table-cell">{{ room.campus }} {{ room.building }}{{ room.floor }}</view>
                  <view class="table-cell">{{ equipmentText(room.equipment) }}</view>
                  <view class="table-cell">{{ room.description }}</view>
                </view>
              </view>
            </view>
          </scroll-view>
          <view class="actions spaced">
            <button class="btn" :loading="applying" :disabled="applying" @click="applyImport">确认写入</button>
            <button class="btn ghost" :disabled="applying" @click="clearPreview">取消</button>
          </view>
        </template>
      </view>

      <view class="inner-box">
        <view class="heading-4">{{ editingId ? '编辑会议室' : '新增会议室' }}</view>
        <view class="form-wrap">
          <view class="grid two">
            <view class="field">名称<input class="field-input" v-model="form.name" placeholder="四楼8433会议室" /></view>
            <view class="field">容量<MiniNumber v-model="form.capacity" :min="1" :max="200" /></view>
            <view class="field">校区<input class="field-input" v-model="form.campus" /></view>
            <view class="field">楼栋<input class="field-input" v-model="form.building" /></view>
            <view class="field">楼层<input class="field-input" v-model="form.floor" /></view>
            <view class="field">负责部门<input class="field-input" v-model="form.department" /></view>
          </view>
          <view class="field">详细地址<input class="field-input" v-model="form.address" /></view>
          <view class="field">说明<input class="field-input" v-model="form.description" /></view>
          <view class="field">设备
            <view class="check-row">
              <MiniCheck v-for="key in EQUIPMENT_KEYS" :key="key" v-model="form.equipment[key]" :label="EQUIPMENT_LABELS[key]" />
            </view>
          </view>
          <view class="field">
            <view>会议室图片</view>
            <image v-if="imagePreview" class="room-form-photo" :src="imagePreview" mode="aspectFill" />
            <view v-else class="room-form-photo empty">暂无图片</view>
            <view class="actions">
              <button class="btn ghost" :disabled="saving" @click="onImage">{{ imagePreview ? '更换图片' : '上传图片' }}</button>
              <button v-if="imagePreview" class="btn ghost" :disabled="saving" @click="dropImage">移除图片</button>
            </view>
          </view>
          <view v-if="editingId" class="field">
            <view>启用</view>
            <switch :checked="form.is_active" color="#1f6feb" @change="form.is_active = $event.detail.value" />
          </view>
          <view class="actions">
            <button class="btn" :loading="saving" :disabled="saving" @click="save">{{ editingId ? '保存修改' : '新增会议室' }}</button>
            <button v-if="editingId" class="btn ghost" :disabled="saving" @click="startCreate">取消编辑</button>
          </view>
        </view>
      </view>
    </template>

    <template v-else-if="activeTab === 'list'">
      <scroll-view scroll-x class="table-scroll">
        <view class="table">
          <view class="table-head">
            <view class="table-row"><view class="table-heading">名称</view><view class="table-heading">容量</view><view class="table-heading">位置</view><view class="table-heading">设备</view><view class="table-heading">状态</view><view class="table-heading">操作</view></view>
          </view>
          <view class="table-body">
            <view v-for="room in rows" :key="room.id" class="table-row">
              <view class="table-cell">{{ room.name }}</view>
              <view class="table-cell">{{ room.capacity }}</view>
              <view class="table-cell">{{ room.campus }} {{ room.building }}{{ room.floor }}</view>
              <view class="table-cell">{{ equipmentText(room.equipment) }}</view>
              <view class="table-cell">
                <text class="tag" :class="dictTagType('room_active', room.is_active)">{{ dictLabel('room_active', room.is_active) }}</text>
              </view>
              <view class="table-cell">
                <view class="actions no-wrap">
                  <button class="text-link" :disabled="deleting !== null" @click="startEdit(room)">编辑</button>
                  <button class="text-link danger-link" :disabled="deleting !== null" @click="removeRoom(room)">删除</button>
                </view>
              </view>
            </view>
          </view>
        </view>
      </scroll-view>
      <view v-if="loading" class="state">正在加载会议室…</view>
      <view v-else-if="!error && !rows.length" class="state">暂无会议室</view>
    </template>

    <template v-else-if="activeTab === 'calendar'">
      <view class="toolbar">
        <picker mode="date" :value="opsDate" @change="selectOpsDate">
          <view class="picker-value calendar-date">{{ opsDate }}<text class="picker-chevron">⌄</text></view>
        </picker>
        <button class="btn ghost" :disabled="opsLoading" @click="loadOps">刷新</button>
      </view>
      <scroll-view scroll-x class="table-scroll"><view class="table">
        <view class="table-head">
          <view class="table-row"><view class="table-heading">房间</view><view class="table-heading">主题</view><view class="table-heading">时间</view><view class="table-heading">状态</view></view>
        </view>
        <view class="table-body">
          <view class="table-row" v-for="row in calendarRows" :key="`${row.room_id}-${row.booking_id}`">
            <view class="table-cell">{{ row.room_name }}</view>
            <view class="table-cell">{{ row.title }}</view>
            <view class="table-cell">{{ formatRange(row.start_at, row.end_at) }}</view>
            <view class="table-cell"><text class="tag" :class="dictTagType('booking_status', row.status)">{{ dictLabel('booking_status', row.status) }}</text></view>
          </view>
        </view>
      </view></scroll-view>
      <view v-if="opsLoading" class="state">正在加载占用日历…</view>
      <view v-else-if="!calendarRows.length" class="state">当天没有占用</view>
    </template>

    <template v-else-if="activeTab === 'utilization'">
      <view class="paragraph muted">按工作日 08:00–21:00 计算已确认和已签到预约占开放时间的比例。周末开放时长为 0。</view>
      <view class="toolbar">
        <picker mode="date" :value="opsDate" @change="selectOpsDate">
          <view class="picker-value calendar-date">{{ opsDate }}<text class="picker-chevron">⌄</text></view>
        </picker>
        <button class="btn ghost" :disabled="opsLoading" @click="loadOps">刷新</button>
      </view>
      <scroll-view scroll-x class="table-scroll"><view class="table">
        <view class="table-head">
          <view class="table-row"><view class="table-heading">房间</view><view class="table-heading">已占用分钟</view><view class="table-heading">开放分钟</view><view class="table-heading">利用率</view></view>
        </view>
        <view class="table-body">
          <view class="table-row" v-for="row in utilizationRows" :key="row.room_id">
            <view class="table-cell">{{ row.room_name }}</view>
            <view class="table-cell">{{ row.booked_minutes }}</view>
            <view class="table-cell">{{ row.open_minutes }}</view>
            <view class="table-cell">{{ percent(row.rate) }}</view>
          </view>
        </view>
      </view></scroll-view>
      <view v-if="opsLoading" class="state">正在加载利用率…</view>
    </template>

    <template v-else-if="activeTab === 'waitlist'">
      <view class="paragraph muted">同一房间、重叠时段最多排队 20 人。爽约释放后，队首有 15 分钟确认。</view>
      <scroll-view scroll-x class="table-scroll"><view class="table">
        <view class="table-head">
          <view class="table-row"><view class="table-heading">房间</view><view class="table-heading">用户</view><view class="table-heading">时间</view><view class="table-heading">状态</view></view>
        </view>
        <view class="table-body">
          <view class="table-row" v-for="row in waitRows" :key="row.id">
            <view class="table-cell">{{ row.room_name }}</view>
            <view class="table-cell">{{ row.user_name }}</view>
            <view class="table-cell">{{ formatRange(row.start_at, row.end_at) }}</view>
            <view class="table-cell">{{ row.status === "offered" ? "待确认" : "排队中" }}</view>
          </view>
        </view>
      </view></scroll-view>
      <view v-if="opsLoading" class="state">正在加载候补…</view>
      <view v-else-if="!waitRows.length" class="state">当前没有候补</view>
    </template>

    <template v-else>
      <view class="paragraph muted">近 {{ noShow.days }} 天已开始的预约中，爽约 {{ noShow.no_show }} / {{ noShow.total }}，爽约率 {{ percent(noShow.rate) }}。开始后 15 分钟仍未签到会释放房间；只处理最近 24 小时内的预约，避免把上线前的记录都记成爽约。</view>
      <button class="btn" @click="releaseNow">立即释放爽约</button>
      <scroll-view scroll-x class="table-scroll" style="margin-top: 12px"><view class="table">
        <view class="table-head">
          <view class="table-row"><view class="table-heading">房间</view><view class="table-heading">爽约</view><view class="table-heading">已开始</view><view class="table-heading">爽约率</view></view>
        </view>
        <view class="table-body">
          <view class="table-row" v-for="row in noShow.rooms" :key="row.room_id">
            <view class="table-cell">{{ row.room_name }}</view>
            <view class="table-cell">{{ row.no_show }}</view>
            <view class="table-cell">{{ row.total }}</view>
            <view class="table-cell">{{ percent(row.rate) }}</view>
          </view>
        </view>
      </view></scroll-view>
      <view v-if="opsLoading" class="state">正在加载爽约率…</view>
    </template>
  </view>
</template>
