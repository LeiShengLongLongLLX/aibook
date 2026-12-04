from datetime import datetime, timezone
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator

from app.domain.equipment import DEFAULT_EQUIPMENT, normalize_equipment


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


class LoginIn(BaseModel):
    employee_no: str
    password: str


class RegisterIn(BaseModel):
    employee_no: str = Field(min_length=3, max_length=32)
    name: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=6, max_length=64)
    department: str = Field(default="集成电路学院", max_length=64)


class ChangePasswordIn(BaseModel):
    model_config = {"extra": "forbid"}

    current_password: str = Field(min_length=1, max_length=64)
    new_password: str = Field(min_length=6, max_length=64)


class UserOut(BaseModel):
    id: int
    employee_no: str
    name: str
    role: str
    department: str = ""
    phone: str = ""
    email: str = ""
    avatar_url: str | None = None

    model_config = {"from_attributes": True}

    @field_validator("department", "phone", "email", mode="before")
    @classmethod
    def _blank(cls, value: Any) -> str:
        return "" if value is None else str(value)


UserRole = Literal["employee", "admin"]


class AdminUserOut(BaseModel):
    id: int
    employee_no: str
    name: str
    role: UserRole
    can_promote: bool
    can_revoke: bool


class UserRoleUpdate(BaseModel):
    role: UserRole


class UserRegistrationOut(BaseModel):
    user_id: int
    employee_no: str
    name: str
    created_at: datetime
    source: Literal["registration", "seed", "existing"]

    model_config = {"from_attributes": True}

    @field_validator("created_at")
    @classmethod
    def _timezone(cls, value: datetime) -> datetime:
        return value if value.tzinfo is not None else value.replace(tzinfo=timezone.utc)


class UserRoleChangeOut(BaseModel):
    id: int
    actor_employee_no: str
    target_employee_no: str
    previous_role: UserRole
    new_role: UserRole
    changed_at: datetime

    model_config = {"from_attributes": True}

    @field_validator("changed_at")
    @classmethod
    def _timezone(cls, value: datetime) -> datetime:
        return value if value.tzinfo is not None else value.replace(tzinfo=timezone.utc)


class ProfileUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=64)
    department: str | None = Field(default=None, max_length=64)
    phone: str | None = Field(default=None, max_length=32)
    email: str | None = Field(default=None, max_length=128)

    @field_validator("department", "phone", "email")
    @classmethod
    def _optional_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return value.strip()

    @field_validator("email")
    @classmethod
    def _email(cls, value: str | None) -> str | None:
        if not value:
            return value
        if "@" not in value or "." not in value.split("@")[-1]:
            raise ValueError("邮箱格式不正确")
        return value

    @field_validator("phone")
    @classmethod
    def _phone(cls, value: str | None) -> str | None:
        if not value:
            return value
        if not value.replace("+", "").replace("-", "").replace(" ", "").isdigit():
            raise ValueError("电话只能包含数字、空格、+ 或 -")
        return value


class EquipmentConfig(BaseModel):
    projector: bool = False
    video: bool = False
    whiteboard: bool = False
    microphone: bool = False


class RoomOut(BaseModel):
    id: int
    name: str
    capacity: int
    campus: str
    building: str
    floor: str
    address: str = ""
    department: str = ""
    image_url: str | None = None
    equipment: EquipmentConfig
    is_active: bool
    description: str = ""

    model_config = {"from_attributes": True}

    @field_validator("equipment", mode="before")
    @classmethod
    def _norm_equipment(cls, value: Any) -> dict[str, bool]:
        if isinstance(value, EquipmentConfig):
            return value.model_dump()
        return normalize_equipment(value)


class RoomCreate(BaseModel):
    name: str
    capacity: int = Field(ge=1, le=200)
    campus: str = "将军路校区"
    building: str = "集成电路学院楼"
    floor: str = "2F"
    address: str = ""
    department: str = "集成电路学院"
    equipment: EquipmentConfig = Field(default_factory=EquipmentConfig)
    description: str = ""

    @field_validator("equipment", mode="before")
    @classmethod
    def _norm_equipment(cls, value: Any) -> dict[str, bool]:
        if value is None:
            return dict(DEFAULT_EQUIPMENT)
        if isinstance(value, EquipmentConfig):
            return value.model_dump()
        return normalize_equipment(value)


class RoomDraft(BaseModel):
    """文档解析或批量写入用的会议室字段。"""

    name: str = Field(min_length=1, max_length=64)
    capacity: int = Field(default=8, ge=1, le=500)
    campus: str = Field(default="将军路校区", max_length=64)
    building: str = Field(default="集成电路学院楼", max_length=64)
    floor: str = Field(default="2F", max_length=16)
    address: str = Field(default="", max_length=255)
    department: str = Field(default="集成电路学院", max_length=64)
    equipment: EquipmentConfig = Field(default_factory=EquipmentConfig)
    description: str = Field(default="", max_length=2000)
    is_active: bool = True

    @field_validator("equipment", mode="before")
    @classmethod
    def _norm_equipment(cls, value: Any) -> dict[str, bool]:
        if value is None:
            return dict(DEFAULT_EQUIPMENT)
        if isinstance(value, EquipmentConfig):
            return value.model_dump()
        return normalize_equipment(value)


class RoomImportPreview(BaseModel):
    filename: str
    rooms: list[RoomDraft]


class RoomImportResult(BaseModel):
    created: int
    updated: int


class RoomUpdate(BaseModel):
    name: str | None = None
    capacity: int | None = Field(default=None, ge=1, le=200)
    campus: str | None = None
    building: str | None = None
    floor: str | None = None
    address: str | None = None
    department: str | None = None
    equipment: EquipmentConfig | None = None
    is_active: bool | None = None
    description: str | None = None

    @field_validator("equipment", mode="before")
    @classmethod
    def _norm_equipment(cls, value: Any) -> dict[str, bool] | None:
        if value is None:
            return None
        if isinstance(value, EquipmentConfig):
            return value.model_dump()
        return normalize_equipment(value)


class SlotOut(BaseModel):
    room_id: int
    room_name: str
    capacity: int
    campus: str
    building: str
    floor: str
    address: str = ""
    equipment: EquipmentConfig
    start_at: datetime
    end_at: datetime
    score: float
    reason: str


class BookingCreate(BaseModel):
    room_id: int
    start_at: datetime
    end_at: datetime
    people: int = Field(ge=1, le=200)
    title: str = "会议"
    source: str = "form"


class BookingOut(BaseModel):
    id: int
    room_id: int
    room_name: str
    user_id: int
    user_name: str
    title: str
    people: int
    start_at: datetime
    end_at: datetime
    status: str
    source: str

    model_config = {"from_attributes": True}


class BookingReschedule(BaseModel):
    start_at: datetime
    end_at: datetime


class WaitlistCreate(BaseModel):
    room_id: int
    start_at: datetime
    end_at: datetime
    people: int = Field(ge=1, le=200)


class WaitlistOut(BaseModel):
    id: int
    room_id: int
    room_name: str
    user_id: int
    user_name: str
    people: int
    start_at: datetime
    end_at: datetime
    status: str
    offer_expires_at: datetime | None = None
    created_at: datetime


class UtilizationRow(BaseModel):
    room_id: int
    room_name: str
    booked_minutes: int
    open_minutes: int
    rate: float


class NoShowRoom(BaseModel):
    room_id: int
    room_name: str
    total: int
    no_show: int
    rate: float


class NoShowReport(BaseModel):
    days: int
    total: int
    no_show: int
    rate: float
    rooms: list[NoShowRoom]


class ChatIn(BaseModel):
    message: str
    session_id: str = "default"
    provider: str = "deepseek"
    conversation_id: int | None = None


class ChatMessageOut(BaseModel):
    id: int
    role: str
    text: str = ""
    cards: list[Any] = Field(default_factory=list)
    created_at: datetime

    model_config = {"from_attributes": True}

    @field_validator("text", mode="before")
    @classmethod
    def _text(cls, value: Any) -> str:
        return "" if value is None else str(value)

    @field_validator("cards", mode="before")
    @classmethod
    def _cards(cls, value: Any) -> list[Any]:
        return list(value or [])


class ChatSessionOut(BaseModel):
    id: int
    title: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ChatSessionDetail(ChatSessionOut):
    messages: list[ChatMessageOut] = Field(default_factory=list)


class HandoffOut(BaseModel):
    id: int
    employee_no: str
    user_name: str
    message: str
    reason: str
    summary: str
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}


class RiskOut(BaseModel):
    employee_no: str
    user_name: str
    cancel_count: int
    level: str
    note: str


class CalendarBlock(BaseModel):
    room_id: int
    room_name: str
    booking_id: int | None = None
    title: str
    start_at: datetime
    end_at: datetime
    status: str
