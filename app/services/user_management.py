from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import User, UserRoleChange
from app.repositories import user_repo
from app.schemas import AdminUserOut, UserRole


class RoleChangeConflict(Exception):
    pass


def _can_revoke(actor: User, target: User) -> bool:
    manager = get_settings().admin_role_manager_employee_no.strip()
    return bool(manager) and actor.employee_no == manager and actor.id != target.id


def user_for_admin(user: User, actor: User) -> AdminUserOut:
    return AdminUserOut(
        id=user.id,
        employee_no=user.employee_no,
        name=user.name,
        role=user.role,
        can_promote=user.role == "employee" and user.id != actor.id,
        can_revoke=user.role == "admin" and _can_revoke(actor, user),
    )


def change_role(db: Session, actor_id: int, target_id: int, new_role: UserRole) -> UserRoleChange:
    actor = user_repo.lock_user(db, actor_id)
    if actor is None or actor.role != "admin":
        raise PermissionError("需要管理员权限")
    if target_id == actor.id:
        raise PermissionError("不能修改自己的角色")

    target = user_repo.get_by_id(db, target_id)
    if target is None:
        raise LookupError("用户不存在")
    if new_role == "employee" and not _can_revoke(actor, target):
        raise PermissionError("只有指定的管理员可以撤销其他管理员的权限")

    previous_role = "employee" if new_role == "admin" else "admin"
    employee_no = user_repo.update_role(db, target_id, previous_role, new_role)
    if employee_no is None:
        raise RoleChangeConflict("该账号角色已变化，请刷新列表")

    change = UserRoleChange(
        actor_employee_no=actor.employee_no,
        target_employee_no=employee_no,
        previous_role=previous_role,
        new_role=new_role,
    )
    # The audit entry and the role update commit together.
    db.add(change)
    db.commit()
    db.refresh(change)
    return change
