import httpx
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

base = "http://127.0.0.1:8000"
TZ = ZoneInfo("Asia/Shanghai")


def login(no: str) -> str:
    r = httpx.post(f"{base}/api/auth/login", json={"employee_no": no, "password": "123456"})
    r.raise_for_status()
    return r.json()["access_token"]


def main() -> None:
    t1 = login("E001")
    h1 = {"Authorization": f"Bearer {t1}"}
    me = httpx.get(f"{base}/api/me", headers=h1)
    me.raise_for_status()
    print("me", me.json()["name"])

    with httpx.stream(
        "POST",
        f"{base}/api/chat",
        headers=h1,
        json={"message": "帮我约明天下午，8个人，要投影，大概一小时", "session_id": "demo"},
        timeout=30.0,
    ) as resp:
        resp.raise_for_status()
        body = "".join(resp.iter_text())
    print("chat_ok", "card" in body, "delta" in body)

    day = datetime.now(TZ) + timedelta(days=1)
    while day.weekday() >= 5:
        day += timedelta(days=1)
    date = day.date().isoformat()
    slots = httpx.get(
        f"{base}/api/availability",
        headers=h1,
        params={
            "date": date,
            "start_time": "14:00",
            "duration_min": 60,
            "people": 8,
            "need_projector": True,
        },
    )
    slots.raise_for_status()
    items = slots.json()
    print("slots", [(i["room_name"], i["start_at"]) for i in items])
    assert items, "no slots"
    item = items[0]

    booking = httpx.post(
        f"{base}/api/bookings",
        headers={**h1, "Idempotency-Key": "demo-key-1"},
        json={
            "room_id": item["room_id"],
            "start_at": item["start_at"],
            "end_at": item["end_at"],
            "people": 8,
            "title": "闭环测试",
            "source": "chat",
        },
    )
    print("booking_status", booking.status_code, booking.text)
    booking.raise_for_status()
    b = booking.json()
    print("created", b["id"], b["room_name"], b["status"])

    mine = httpx.get(f"{base}/api/bookings", headers=h1)
    mine.raise_for_status()
    print("my_count", len(mine.json()))

    t2 = login("E002")
    h2 = {"Authorization": f"Bearer {t2}"}
    conflict = httpx.post(
        f"{base}/api/bookings",
        headers={**h2, "Idempotency-Key": "demo-key-2"},
        json={
            "room_id": item["room_id"],
            "start_at": item["start_at"],
            "end_at": item["end_at"],
            "people": 8,
            "title": "冲突测试",
            "source": "form",
        },
    )
    print("conflict_status", conflict.status_code, conflict.text)
    assert conflict.status_code == 409
    print("LOOP_OK")


if __name__ == "__main__":
    main()
