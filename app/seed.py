from sqlalchemy import select

from app.db import SessionLocal, init_db
from app.models import Room, User
from app.services.security import hash_password


def seed() -> None:
    init_db()
    db = SessionLocal()
    try:
        users = [
            ("E001", "张三", "employee", "产品部"),
            ("E002", "李四", "employee", "研发部"),
            ("A001", "王行政", "admin", "行政部"),
        ]
        for employee_no, name, role, department in users:
            exists = db.scalar(select(User).where(User.employee_no == employee_no))
            if not exists:
                db.add(
                    User(
                        employee_no=employee_no,
                        name=name,
                        password_hash=hash_password("123456"),
                        role=role,
                        department=department,
                    )
                )

        rooms = [
            ("A301", 8, "A栋", "3F", True, True, True, "适合小团队周会"),
            ("A302", 12, "A栋", "3F", True, False, True, "有投影，适合评审"),
            ("B201", 6, "B栋", "2F", False, False, True, "安静小会议室"),
            ("C101", 20, "C栋", "1F", True, True, True, "大型培训室"),
            ("B205", 10, "B栋", "2F", True, True, False, "视频会议常用"),
        ]
        for name, capacity, building, floor, projector, video, board, desc in rooms:
            exists = db.scalar(select(Room).where(Room.name == name))
            if not exists:
                db.add(
                    Room(
                        name=name,
                        capacity=capacity,
                        building=building,
                        floor=floor,
                        has_projector=projector,
                        has_video=video,
                        has_whiteboard=board,
                        description=desc,
                    )
                )
        db.commit()
        print("Seed completed. Demo accounts: E001/E002/A001 password=123456")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
