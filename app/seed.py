from sqlalchemy import select

from app.db import SessionLocal, init_db
from app.domain.equipment import normalize_equipment
from app.models import Room, User
from app.repositories.user_repo import add_registered_user
from app.services.security import hash_password

# 集成电路学院会议室（讨论室）— 将军路校区
IC_ROOMS = [
    {
        "name": "集成电路馆",
        "capacity": 20,
        "floor": "2F",
        "address": "将军路校区集成电路学院楼二楼208",
        "equipment": {"projector": True, "video": True, "microphone": True},
        "description": "集成电路馆会议室，适合中型会议",
    },
    {
        "name": "二楼203-2讨论室",
        "capacity": 8,
        "floor": "2F",
        "address": "将军路校区集成电路学院楼二楼203-2",
        "equipment": {"projector": True, "video": True, "microphone": True},
        "description": "小讨论室",
    },
    {
        "name": "二楼204-2讨论室",
        "capacity": 8,
        "floor": "2F",
        "address": "将军路校区集成电路学院楼二楼204-2",
        "equipment": {"projector": True, "video": True, "microphone": True},
        "description": "小讨论室",
    },
    {
        "name": "二楼8212-11会议室",
        "capacity": 8,
        "floor": "2F",
        "address": "将军路校区集成电路学院楼二楼8212-11",
        "equipment": {"projector": True},
        "description": "仅投影，无视频会议/话筒，不适合远程会议",
    },
    {
        "name": "三楼303-2讨论室",
        "capacity": 8,
        "floor": "3F",
        "address": "将军路校区集成电路学院楼三楼303-2",
        "equipment": {"projector": True, "video": True, "microphone": True},
        "description": "小讨论室",
    },
    {
        "name": "四楼8402多功能室",
        "capacity": 70,
        "floor": "4F",
        "address": "将军路校区集成电路学院楼四楼8402",
        "equipment": {"projector": True, "video": True, "microphone": True},
        "description": "学院容量最大的多功能室",
    },
    {
        "name": "四楼8418会议室",
        "capacity": 32,
        "floor": "4F",
        "address": "将军路校区集成电路学院楼四楼8418",
        "equipment": {"projector": True, "video": True, "microphone": True},
        "description": "中大型会议室",
    },
    {
        "name": "四楼8420讨论室",
        "capacity": 8,
        "floor": "4F",
        "address": "将军路校区集成电路学院楼四楼8420",
        "equipment": {"projector": True},
        "description": "仅投影，无视频会议/话筒，不适合远程会议",
    },
    {
        "name": "四楼8433会议室",
        "capacity": 48,
        "floor": "4F",
        "address": "将军路校区集成电路学院楼四楼8433",
        "equipment": {"projector": True, "video": True, "microphone": True},
        "description": "大型会议室，使用频率较高",
    },
]


def seed() -> None:
    init_db()
    db = SessionLocal()
    try:
        users = [
            # 普通账户（初始演示账号）
            ("SE2622006", "演示用户", "employee", "集成电路学院"),
            # 管理员账户：可维护会议室本地知识库
            ("ADMIN001", "系统管理员", "admin", "集成电路学院"),
            ("Administrator", "Administrator", "admin", "集成电路学院"),
        ]
        for employee_no, name, role, department in users:
            exists = db.scalar(select(User).where(User.employee_no == employee_no))
            if not exists:
                add_registered_user(
                    db,
                    User(
                        employee_no=employee_no,
                        name=name,
                        password_hash=hash_password("123456"),
                        role=role,
                        department=department,
                    ),
                    source="seed",
                )

        keep_names = {item["name"] for item in IC_ROOMS}
        # 清掉旧演示会议室，保留/更新学院真实清单
        for old in db.scalars(select(Room)).all():
            if old.name not in keep_names:
                db.delete(old)

        for item in IC_ROOMS:
            equipment = normalize_equipment(item["equipment"])
            exists = db.scalar(select(Room).where(Room.name == item["name"]))
            payload = {
                "capacity": item["capacity"],
                "campus": "将军路校区",
                "building": "集成电路学院楼",
                "floor": item["floor"],
                "address": item["address"],
                "department": "集成电路学院",
                "equipment": equipment,
                "is_active": True,
                "description": item["description"],
            }
            if exists:
                for key, value in payload.items():
                    setattr(exists, key, value)
            else:
                db.add(Room(name=item["name"], **payload))

        db.commit()
        print("Seed completed.")
        print("  employee: SE2622006 / 123456")
        print("  admin:    ADMIN001 / 123456")
        print("  admin:    Administrator / 123456")
        print(f"Rooms: {len(IC_ROOMS)} @ 将军路校区 / 集成电路学院楼")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
