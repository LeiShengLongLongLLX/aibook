from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models import User, UserRegistration, UserRoleChange


def get_by_employee_no(db: Session, employee_no: str) -> User | None:
    return db.scalar(select(User).where(User.employee_no == employee_no))


def get_by_id(db: Session, user_id: int) -> User | None:
    return db.get(User, user_id)


def create_user(db: Session, user: User) -> User:
    add_registered_user(db, user, source="registration")
    db.commit()
    db.refresh(user)
    return user


def add_registered_user(db: Session, user: User, *, source: str) -> None:
    db.add(user)
    db.flush()
    db.add(
        UserRegistration(
            user_id=user.id,
            employee_no=user.employee_no,
            name=user.name,
            created_at=user.created_at,
            source=source,
        )
    )


def save_user(db: Session, user: User) -> User:
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def update_password(db: Session, user: User, password_hash: str) -> bool:
    changed_id = db.scalar(
        update(User)
        .where(User.id == user.id, User.password_hash == user.password_hash)
        .values(password_hash=password_hash)
        .returning(User.id)
    )
    if changed_id is None:
        db.rollback()
        return False
    db.commit()
    return True


def list_users(db: Session) -> list[User]:
    return list(db.scalars(select(User).order_by(User.employee_no)))


def list_registrations(db: Session) -> list[UserRegistration]:
    query = select(UserRegistration).order_by(
        UserRegistration.created_at.desc(), UserRegistration.user_id.desc()
    )
    return list(db.scalars(query))


def list_role_changes(db: Session) -> list[UserRoleChange]:
    query = select(UserRoleChange).order_by(
        UserRoleChange.changed_at.desc(), UserRoleChange.id.desc()
    )
    return list(db.scalars(query))


def lock_user(db: Session, user_id: int) -> User | None:
    return db.scalar(
        select(User)
        .where(User.id == user_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )


def update_role(
    db: Session, target_id: int, expected_role: str, new_role: str
) -> str | None:
    return db.scalar(
        update(User)
        .where(User.id == target_id, User.role == expected_role)
        .values(role=new_role)
        .returning(User.employee_no)
    )
