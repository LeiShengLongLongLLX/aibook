"""会议室设备配置：投影 / 视频会议 / 白板 / 话筒。"""

from __future__ import annotations

from typing import Any

EQUIPMENT_KEYS = ("projector", "video", "whiteboard", "microphone")

EQUIPMENT_LABELS = {
    "projector": "投影设备",
    "video": "视频会议系统",
    "whiteboard": "白板",
    "microphone": "话筒",
}

DEFAULT_EQUIPMENT: dict[str, bool] = {
    "projector": False,
    "video": False,
    "whiteboard": False,
    "microphone": False,
}


def normalize_equipment(data: dict[str, Any] | None = None) -> dict[str, bool]:
    out = dict(DEFAULT_EQUIPMENT)
    if not data:
        return out
    for key in EQUIPMENT_KEYS:
        if key in data and data[key] is not None:
            out[key] = bool(data[key])
    return out


def equipment_labels(equipment: dict[str, Any] | None) -> list[str]:
    eq = normalize_equipment(equipment)
    return [EQUIPMENT_LABELS[k] for k in EQUIPMENT_KEYS if eq.get(k)]


def has_equipment(equipment: dict[str, Any] | None, key: str) -> bool:
    return bool(normalize_equipment(equipment).get(key))
