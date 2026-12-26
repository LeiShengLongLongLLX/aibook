// 数据字典：把状态枚举统一管理（若依范式）。仅覆盖后端真实存在的枚举。
export const DICT = {
  booking_status: [
    { value: "confirmed", label: "已确认", type: "success" },
    { value: "checked_in", label: "已签到", type: "primary" },
    { value: "no_show", label: "爽约", type: "danger" },
    { value: "cancelled", label: "已取消", type: "info" },
  ],
  room_active: [
    { value: true, label: "启用", type: "success" },
    { value: false, label: "停用", type: "info" },
  ],
};

// 会议室设备字段（后端 Room.equipment 的四个布尔键）
export const EQUIPMENT_KEYS = ["projector", "video", "whiteboard", "microphone"];
export const EQUIPMENT_LABELS = {
  projector: "投影",
  video: "视频会议",
  whiteboard: "白板",
  microphone: "话筒",
};

export function equipmentTags(equipment = {}) {
  return EQUIPMENT_KEYS.filter((key) => equipment?.[key]).map((key) => EQUIPMENT_LABELS[key]);
}

export function getDict(dictType) {
  return DICT[dictType] || [];
}

export function dictLabel(dictType, value) {
  const item = getDict(dictType).find((i) => i.value === value);
  return item?.label ?? String(value ?? "");
}

export function dictTagType(dictType, value) {
  const item = getDict(dictType).find((i) => i.value === value);
  return item?.type ?? "info";
}
