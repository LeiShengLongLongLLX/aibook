from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db import get_db
from app.models import User
from app.repositories import user_repo
from app.schemas import ChangePasswordIn, LoginIn, RegisterIn, TokenOut, UserOut
from app.services.security import create_access_token, hash_password, verify_password

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/login", response_model=TokenOut)
def login(payload: LoginIn, db: Session = Depends(get_db)) -> TokenOut:
    user = user_repo.get_by_employee_no(db, payload.employee_no.strip())
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="账号或密码错误")
    return TokenOut(access_token=create_access_token(user.employee_no))


@router.post("/register", response_model=UserOut, status_code=201)
def register(payload: RegisterIn, db: Session = Depends(get_db)) -> UserOut:
    employee_no = payload.employee_no.strip()
    if user_repo.get_by_employee_no(db, employee_no):
        raise HTTPException(status_code=400, detail="该账号已存在")
    user = User(
        employee_no=employee_no,
        name=payload.name.strip(),
        password_hash=hash_password(payload.password),
        role="employee",  # 注册只能创建普通账户
        department=payload.department.strip() or "集成电路学院",
    )
    return UserOut.model_validate(user_repo.create_user(db, user))


@router.post("/change-password")
def change_password(payload: ChangePasswordIn, db: Session = Depends(get_db)) -> dict:
    user = user_repo.get_by_employee_no(db, payload.employee_no.strip())
    if not user or not verify_password(payload.old_password, user.password_hash):
        raise HTTPException(status_code=400, detail="账号或原密码错误")
    if payload.old_password == payload.new_password:
        raise HTTPException(status_code=400, detail="新密码不能与原密码相同")
    user_repo.update_password(db, user, hash_password(payload.new_password))
    return {"ok": True, "message": "密码已修改，请使用新密码登录"}


@router.get("/me", response_model=UserOut)
def me(user=Depends(get_current_user)) -> UserOut:
    return UserOut.model_validate(user)
