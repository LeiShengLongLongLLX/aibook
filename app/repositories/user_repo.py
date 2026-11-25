from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import User


def get_by_employee_no(db: Session, employee_no: str) -> User | None:
    return db.scalar(select(User).where(User.employee_no == employee_no))


def get_by_id(db: Session, user_id: int) -> User | None:
    return db.get(User, user_id)


def create_user(db: Session, user: User) -> User:
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def save_user(db: Session, user: User) -> User:
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def update_password(db: Session, user: User, password_hash: str) -> User:
    user.password_hash = password_hash
    db.add(user)
    db.commit()
    db.refresh(user)
    return user
