"""Router Agent：判断意图，并决定是否转人工。不调用预约工具。"""

from __future__ import annotations

import re
from dataclasses import dataclass

HANDOFF_CONFIDENCE = 0.95
CLEAR_CONFIDENCE = 0.9
LOW_CONFIDENCE = 0.4

_COMPLAINT = ("投诉", "举报", "太差", "差劲", "垃圾", "骗人", "骗子", "什么破")
_ABUSE = ("傻逼", "傻b", "妈的", "滚蛋", "去死", "骂人", "有病")
_PRIVILEGE = (
    "别人的专属",
    "专属房间",
    "越过权限",
    "用别人的账号",
    "用他的账号",
    "用她的账号",
    "帮我订别人的",
)


@dataclass(frozen=True)
class RouteDecision:
    intent: str
    agent: str
    confidence: float
    handoff: bool = False
    reason: str = ""


def route_message(message: str) -> RouteDecision:
    text = message.strip()
    if not text:
        return RouteDecision("other", "router", LOW_CONFIDENCE, reason="empty")

    if any(word in text for word in ("转人工", "转接人工", "找行政", "找管理员")):
        return RouteDecision("complaint", "human", HANDOFF_CONFIDENCE, True, "manual")

    if any(word in text for word in _ABUSE):
        return RouteDecision("complaint", "human", HANDOFF_CONFIDENCE, True, "abuse")
    if any(word in text for word in _COMPLAINT):
        return RouteDecision("complaint", "human", HANDOFF_CONFIDENCE, True, "complaint")
    if any(word in text for word in _PRIVILEGE) or re.search(r"(替|帮).{0,6}(别人|同事).{0,6}(专属|订)", text):
        return RouteDecision("complaint", "human", HANDOFF_CONFIDENCE, True, "privilege")

    if any(word in text for word in ("爽约", "常订", "预约习惯", "取消得多", "风险高")):
        return RouteDecision("analytics", "analytics", CLEAR_CONFIDENCE)

    if _is_faq(text):
        return RouteDecision("faq", "knowledge", CLEAR_CONFIDENCE)

    if any(word in text for word in ("候补", "排队")):
        return RouteDecision("waitlist", "booking", CLEAR_CONFIDENCE)
    if any(word in text for word in ("改期", "改到", "换个时间", "推迟")):
        return RouteDecision("reschedule", "booking", CLEAR_CONFIDENCE)
    if "取消" in text and any(word in text for word in ("预约", "会议", "会议室", "这场", "订单")):
        return RouteDecision("cancel", "booking", CLEAR_CONFIDENCE)
    if any(word in text for word in ("我的预约", "看看预约", "看看我的")):
        return RouteDecision("query_booking", "booking", CLEAR_CONFIDENCE)
    if any(word in text for word in ("哪些", "有哪", "空闲", "有空", "空着", "哪几间", "有吗", "有没有", "查一下", "查一查")) and any(
        word in text for word in ("会议室", "房间", "楼")
    ):
        return RouteDecision("query_room", "booking", CLEAR_CONFIDENCE)
    if any(word in text for word in ("订", "定", "约", "预定", "预订", "会议室", "开会")):
        return RouteDecision("book_room", "booking", CLEAR_CONFIDENCE)

    return RouteDecision("other", "router", LOW_CONFIDENCE, reason="unclear")


def _is_faq(text: str) -> bool:
    if any(word in text for word in ("帮我订", "帮我定", "帮我约", "就订", "预定", "预订")):
        return False
    phrases = (
        "怎么订",
        "如何订",
        "怎么预约",
        "如何预约",
        "取消规则",
        "怎么取消",
        "如何取消",
        "开放时间",
        "几点开",
        "在哪",
        "怎么走",
        "投影怎么",
        "怎么签到",
        "如何签到",
        "怎么申请",
        "什么规则",
        "有什么规定",
        "密码怎么",
        "怎么改密码",
    )
    return any(phrase in text for phrase in phrases)


def handoff_reply(reason: str) -> str:
    labels = {
        "manual": "你要求转人工",
        "complaint": "这是一条投诉",
        "abuse": "这句话包含不当内容",
        "privilege": "这是越过权限订专属房间的请求",
    }
    label = labels.get(reason, "这条消息需要人工处理")
    return f"{label}。我已转给行政，并留下待处理摘要。管理员会在后台查看，当前对话不会继续下单。"


def clarify_reply() -> str:
    return "我还不能确定你要办什么。可以直接说：帮我订明天下午的会议室，或问「会议室怎么预约」。需要人工处理时说「转人工」。"
