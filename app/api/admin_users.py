from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import require_admin
from app.db import get_db
from app.models import User
from app.repositories import user_repo
from app.schemas import AdminUserOut, UserRegistrationOut, UserRoleChangeOut, UserRoleUpdate
from app.services import user_management

router = APIRouter(prefix="/api/admin/users", tags=["admin-users"])


@router.get("", response_model=list[AdminUserOut])
def users(db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    return [user_management.user_for_admin(user, admin) for user in user_repo.list_users(db)]


@router.get("/registrations", response_model=list[UserRegistrationOut])
def registrations(db: Session = Depends(get_db), _admin: User = Depends(require_admin)):
    return user_repo.list_registrations(db)


@router.get("/role-changes", response_model=list[UserRoleChangeOut])
def role_changes(db: Session = Depends(get_db), _admin: User = Depends(require_admin)):
    return user_repo.list_role_changes(db)


@router.patch("/{user_id}/role", response_model=UserRoleChangeOut)
def change_role(
    user_id: int,
    payload: UserRoleUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    try:
        return user_management.change_role(db, admin.id, user_id, payload.role)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except user_management.RoleChangeConflict as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
