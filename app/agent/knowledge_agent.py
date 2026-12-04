"""Knowledge Agent：回答预约规则、房间位置和设备说明，不创建或取消预约。"""

from __future__ import annotations

import re

from sqlalchemy.orm import Session

from app.domain import rules
from app.repositories import room_repo

_FAQ: list[tuple[str, str, tuple[str, ...]]] = [
    (
        "开放时间",
        f"会议室在工作日 {rules.OPEN_TIME.strftime('%H:%M')}–{rules.CLOSE_TIME.strftime('%H:%M')} 开放，周末不能预约。",
        ("开放时间", "几点", "周末", "几点开"),
    ),
    (
        "提前预约",
        f"最多提前 {rules.MAX_ADVANCE_DAYS} 天，并且至少提前 {rules.MIN_NOTICE_MINUTES} 分钟。",
        ("提前", "最早", "最晚"),
    ),
    (
        "时长",
        f"单次预约最短 {rules.MIN_DURATION_MINUTES} 分钟，最长 {rules.MAX_DURATION_MINUTES // 60} 小时，按 {rules.STEP_MINUTES} 分钟递增。",
        ("多久", "时长", "几个小时", "多长"),
    ),
    (
        "怎么订",
        "在对话里说明人数、楼层或房间号。确认某一间时说「帮我订」加房间号，例如「帮我订204-2」。也可以打开「表单预约」直接提交。",
        ("怎么订", "如何订", "怎么预约", "如何预约"),
    ),
    (
        "取消",
        "登录后打开「我的预约」，可以取消自己的预约。不能取消别人的预约。",
        ("取消规则", "怎么取消", "如何取消"),
    ),
    (
        "投影和视频",
        "房间有没有投影、视频会议或话筒，以会议室列表里的设备为准。对话里可以说「要投影」。",
        ("投影", "视频", "话筒", "设备"),
    ),
    (
        "签到",
        "当前版本没有现场签到。预约提交成功后状态就是已确认，不会因为未签到自动释放。",
        ("签到",),
    ),
    (
        "专属房间",
        "目前没有部门专属房间，也没有审批流。在用的会议室对登录用户都可见。",
        ("专属", "董事", "怎么申请", "审批"),
    ),
    (
        "改密码",
        "登录页密码框下面有「修改密码」。填写账号、当前密码和新密码即可，不用先登录。",
        ("密码怎么", "怎么改密码", "修改密码"),
    ),
]


def answer_question(db: Session, message: str) -> str:
    text = message.strip()
    room_answer = _room_location(db, text)
    if room_answer and any(word in text for word in ("在哪", "怎么走", "地址", "位置")):
        return room_answer

    best_title = ""
    best_answer = ""
    best_score = 0
    for title, answer, keys in _FAQ:
        score = sum(1 for key in keys if key in text)
        if score > best_score:
            best_title = title
            best_answer = answer
            best_score = score
    if best_score <= 0:
        if room_answer:
            return room_answer
        return "知识库里没有这个问题。可以问开放时间、怎么预约、取消规则或房间位置。需要人工时说「转人工」。"
    prefix = f"{best_title}："
    if room_answer and best_title not in {"怎么订", "改密码"}:
        return prefix + best_answer + "\n" + room_answer
    return prefix + best_answer


def _room_location(db: Session, text: str) -> str:
    codes = re.findall(r"\d{2,4}-\d+|\d{3,4}", text)
    rooms = room_repo.list_rooms(db)
    matched = [room for room in rooms if room.name in text or any(code in room.name for code in codes)]
    if not matched:
        return ""
    lines = ["房间位置："]
    for room in matched[:5]:
        place = room.address or f"{room.campus}{room.building}{room.floor}"
        lines.append(f"- {room.name}：{place}")
    return "\n".join(lines)
