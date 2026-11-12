from datetime import datetime

from pydantic import BaseModel, Field


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


class LoginIn(BaseModel):
    employee_no: str
    password: str


class UserOut(BaseModel):
    id: int
    employee_no: str
    name: str
    role: str
    department: str

    model_config = {"from_attributes": True}


class RoomOut(BaseModel):
    id: int
    name: str
    capacity: int
    building: str
    floor: str
    has_projector: bool
    has_video: bool
    has_whiteboard: bool
    is_active: bool
    description: str = ""

    model_config = {"from_attributes": True}


class RoomCreate(BaseModel):
    name: str
    capacity: int = Field(ge=1, le=200)
    building: str = "A栋"
    floor: str = "3F"
    has_projector: bool = False
    has_video: bool = False
    has_whiteboard: bool = True
    description: str = ""


class RoomUpdate(BaseModel):
    name: str | None = None
    capacity: int | None = Field(default=None, ge=1, le=200)
    building: str | None = None
    floor: str | None = None
    has_projector: bool | None = None
    has_video: bool | None = None
    has_whiteboard: bool | None = None
    is_active: bool | None = None
    description: str | None = None


class SlotOut(BaseModel):
    room_id: int
    room_name: str
    capacity: int
    building: str
    floor: str
    has_projector: bool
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


class ChatIn(BaseModel):
    message: str
    session_id: str = "default"


class CalendarBlock(BaseModel):
    room_id: int
    room_name: str
    booking_id: int | None = None
    title: str
    start_at: datetime
    end_at: datetime
    status: str
