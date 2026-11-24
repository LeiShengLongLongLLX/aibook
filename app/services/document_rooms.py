"""把上传文档抽成文本，再交给外部 LLM 整理成会议室字段。"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
from io import BytesIO
from pathlib import Path

from pydantic import ValidationError

from sqlalchemy.orm import Session

from app.domain.equipment import EQUIPMENT_KEYS, normalize_equipment
from app.llm_gateway import LLMError, chat_completion, llm_enabled
from app.models import Room
from app.repositories import room_repo
from app.schemas import RoomDraft

MAX_BYTES = 8 * 1024 * 1024
MAX_CHARS = 20000
ALLOWED_SUFFIXES = {".pdf", ".doc", ".docx", ".txt", ".xlsx"}

_LABEL_TO_KEY = {
    "投影": "projector",
    "投影仪": "projector",
    "投影设备": "projector",
    "视频": "video",
    "视频会议": "video",
    "视频会议系统": "video",
    "白板": "whiteboard",
    "话筒": "microphone",
    "麦克风": "microphone",
}

_PROMPT = """你是会议室资料整理助手。根据下面的文档文本，提取其中提到的会议室，只输出 JSON 数组，不要解释。
每个对象使用这些字段：
- name: 会议室名称，必填
- capacity: 可容纳人数，整数；文档没写就填 8
- campus: 校区，没写就填「将军路校区」
- building: 楼栋，没写就填「集成电路学院楼」
- floor: 楼层，尽量用 2F 这种写法
- address: 详细地址
- department: 负责部门，没写就填「集成电路学院」
- equipment: 对象，键只能是 projector、video、whiteboard、microphone，值为 true 或 false
- description: 开放时间、使用限制、备注等上面字段装不下的信息
- is_active: 是否启用，默认 true
文档里没有的会议室不要编造。没有会议室时输出 []。
"""


class DocumentParseError(Exception):
    pass


def parse_uploaded_file(filename: str, data: bytes) -> list[RoomDraft]:
    if not llm_enabled():
        raise DocumentParseError("未配置 LLM，无法解析文档")
    text = extract_text(filename, data)
    if not text.strip():
        raise DocumentParseError("没有从文件中读出文字")
    if len(text) > MAX_CHARS:
        text = text[:MAX_CHARS]
    try:
        raw = chat_completion(
            [
                {"role": "system", "content": _PROMPT},
                {"role": "user", "content": text},
            ],
            temperature=0,
            timeout=90,
        )
    except LLMError as exc:
        raise DocumentParseError(str(exc)) from exc
    return drafts_from_llm(raw)


def extract_text(filename: str, data: bytes) -> str:
    if len(data) > MAX_BYTES:
        raise DocumentParseError("文件不能超过 8MB")
    suffix = Path(filename or "").suffix.lower()
    if suffix not in ALLOWED_SUFFIXES:
        raise DocumentParseError("只支持 pdf、doc、docx、txt、xlsx")
    if suffix == ".txt":
        return _decode_text(data)
    if suffix == ".pdf":
        return _pdf_text(data)
    if suffix == ".docx":
        return _docx_text(data)
    if suffix == ".doc":
        return _docx_text(_convert_doc(data))
    if suffix == ".xlsx":
        return _xlsx_text(data)
    raise DocumentParseError("只支持 pdf、doc、docx、txt、xlsx")


def apply_room_drafts(db: Session, rooms: list[RoomDraft]) -> tuple[int, int]:
    created = 0
    updated = 0
    merged: dict[str, RoomDraft] = {}
    for room in rooms:
        merged[room.name.strip()] = room
    for draft in merged.values():
        data = draft.model_dump()
        data["name"] = draft.name.strip()
        data["equipment"] = normalize_equipment(data.get("equipment"))
        existing = room_repo.get_by_name(db, data["name"])
        if existing:
            for key, value in data.items():
                setattr(existing, key, value)
            updated += 1
        else:
            db.add(Room(**data))
            created += 1
    db.commit()
    return created, updated


def drafts_from_llm(raw: str) -> list[RoomDraft]:
    payload = _load_json(raw)
    if isinstance(payload, dict):
        payload = payload.get("rooms") or payload.get("data") or [payload]
    if not isinstance(payload, list):
        raise DocumentParseError("模型没有返回会议室列表")
    rooms: list[RoomDraft] = []
    seen: set[str] = set()
    for item in payload:
        if not isinstance(item, dict):
            continue
        cleaned = _clean_item(item)
        if not cleaned.get("name"):
            continue
        try:
            draft = RoomDraft.model_validate(cleaned)
        except ValidationError as exc:
            raise DocumentParseError(f"解析结果无法对应会议室字段：{exc.errors()[0]['msg']}") from exc
        key = draft.name.strip()
        if key in seen:
            rooms = [room for room in rooms if room.name.strip() != key]
        seen.add(key)
        rooms.append(draft)
    if not rooms:
        raise DocumentParseError("文档中没有识别到会议室")
    return rooms


def _clean_item(item: dict) -> dict:
    name = str(item.get("name") or "").strip()[:64]
    equipment = item.get("equipment")
    if isinstance(equipment, list):
        mapped = {key: False for key in EQUIPMENT_KEYS}
        for label in equipment:
            key = _LABEL_TO_KEY.get(str(label).strip(), str(label).strip())
            if key in mapped:
                mapped[key] = True
        equipment = mapped
    elif isinstance(equipment, dict):
        mapped = {}
        for key, value in equipment.items():
            target = _LABEL_TO_KEY.get(str(key).strip(), str(key).strip())
            if target in EQUIPMENT_KEYS:
                mapped[target] = value
        equipment = mapped
    return {
        "name": name,
        "capacity": _as_int(item.get("capacity"), 8),
        "campus": _clip(item.get("campus"), "将军路校区", 64),
        "building": _clip(item.get("building"), "集成电路学院楼", 64),
        "floor": _clip(item.get("floor"), "2F", 16),
        "address": _clip(item.get("address"), "", 255),
        "department": _clip(item.get("department"), "集成电路学院", 64),
        "equipment": normalize_equipment(equipment if isinstance(equipment, dict) else None),
        "description": _clip(item.get("description"), "", 2000),
        "is_active": _as_bool(item.get("is_active"), True),
    }


def _clip(value, default: str, limit: int) -> str:
    text = default if value is None else str(value).strip()
    return (text or default)[:limit]


def _as_int(value, default: int) -> int:
    if isinstance(value, bool) or value is None:
        return default
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    digits = "".join(ch for ch in str(value) if ch.isdigit())
    return int(digits) if digits else default


def _as_bool(value, default: bool) -> bool:
    if isinstance(value, bool):
        return value
    if value is None:
        return default
    text = str(value).strip().lower()
    if text in {"1", "true", "yes", "y", "是", "启用"}:
        return True
    if text in {"0", "false", "no", "n", "否", "停用"}:
        return False
    return default


def _load_json(raw: str):
    text = raw.strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:].strip()
    start_obj = text.find("{")
    start_arr = text.find("[")
    starts = [n for n in (start_obj, start_arr) if n >= 0]
    if not starts:
        raise DocumentParseError("模型未返回 JSON")
    start = min(starts)
    end = max(text.rfind("}"), text.rfind("]"))
    if end < start:
        raise DocumentParseError("模型未返回 JSON")
    try:
        return json.loads(text[start : end + 1])
    except json.JSONDecodeError as exc:
        raise DocumentParseError("模型返回的 JSON 无法解析") from exc


def _decode_text(data: bytes) -> str:
    for encoding in ("utf-8-sig", "utf-8", "gbk"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="ignore")


def _pdf_text(data: bytes) -> str:
    from pypdf import PdfReader

    reader = PdfReader(BytesIO(data))
    return "\n".join(page.extract_text() or "" for page in reader.pages)


def _docx_text(data: bytes) -> str:
    from docx import Document

    document = Document(BytesIO(data))
    parts = [p.text for p in document.paragraphs if p.text.strip()]
    for table in document.tables:
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells]
            line = "\t".join(cell for cell in cells if cell)
            if line:
                parts.append(line)
    return "\n".join(parts)


def _xlsx_text(data: bytes) -> str:
    from openpyxl import load_workbook

    workbook = load_workbook(BytesIO(data), read_only=True, data_only=True)
    parts: list[str] = []
    try:
        for sheet in workbook.worksheets:
            parts.append(f"# {sheet.title}")
            for row in sheet.iter_rows(values_only=True):
                cells = ["" if value is None else str(value).strip() for value in row]
                if any(cells):
                    parts.append("\t".join(cells))
    finally:
        workbook.close()
    return "\n".join(parts)


def _convert_doc(data: bytes) -> bytes:
    if shutil.which("soffice") is None:
        raise DocumentParseError("服务器未安装 LibreOffice，无法解析 .doc，请另存为 .docx 后上传")
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "upload.doc"
        src.write_bytes(data)
        try:
            subprocess.run(
                ["soffice", "--headless", "--convert-to", "docx", "--outdir", tmp, str(src)],
                check=True,
                timeout=90,
                capture_output=True,
                env={**os.environ, "HOME": tmp},
            )
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
            raise DocumentParseError("无法解析该 .doc 文件，请另存为 .docx 后上传") from exc
        out = Path(tmp) / "upload.docx"
        if not out.exists():
            raise DocumentParseError("无法解析该 .doc 文件，请另存为 .docx 后上传")
        return out.read_bytes()
