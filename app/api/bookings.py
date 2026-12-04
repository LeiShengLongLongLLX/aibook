from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db import get_db
from app.schemas import BookingCreate, BookingOut, BookingReschedule, WaitlistCreate, WaitlistOut
from app.services.booking_service import (
    BookingConflictError,
    cancel_booking,
    create_booking,
    list_my_bookings,
)
from app.services.room_ops import (
    check_in,
    confirm_waitlist,
    join_waitlist,
    list_my_waitlist,
    reschedule_booking,
    to_waitlist_out,
)

router = APIRouter(prefix="/api/bookings", tags=["bookings"])


@router.get("", response_model=list[BookingOut])
def my_bookings(db: Session = Depends(get_db), user=Depends(get_current_user)) -> list[BookingOut]:
    return list_my_bookings(db, user.id)


@router.post("", response_model=BookingOut, status_code=201)
def create(
    payload: BookingCreate,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
) -> BookingOut:
    try:
        return create_booking(db, user, payload, idempotency_key=idempotency_key)
    except BookingConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=exc.message) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/{booking_id}/reschedule", response_model=BookingOut)
def reschedule(
    booking_id: int,
    payload: BookingReschedule,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
) -> BookingOut:
    try:
        return reschedule_booking(db, user, booking_id, payload.start_at, payload.end_at)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except BookingConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=exc.message) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/{booking_id}/check-in", response_model=BookingOut)
def check_in_booking(
    booking_id: int,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
) -> BookingOut:
    try:
        return check_in(db, user, booking_id)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/waitlist", response_model=list[WaitlistOut])
def my_waitlist(db: Session = Depends(get_db), user=Depends(get_current_user)) -> list[WaitlistOut]:
    return [to_waitlist_out(item) for item in list_my_waitlist(db, user.id)]


@router.post("/waitlist", response_model=WaitlistOut, status_code=201)
def create_waitlist(
    payload: WaitlistCreate,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
) -> WaitlistOut:
    try:
        entry = join_waitlist(
            db,
            user,
            room_id=payload.room_id,
            start_at=payload.start_at,
            end_at=payload.end_at,
            people=payload.people,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return to_waitlist_out(entry)


@router.post("/waitlist/{entry_id}/confirm", response_model=BookingOut)
def accept_waitlist(
    entry_id: int,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
) -> BookingOut:
    try:
        return confirm_waitlist(db, user, entry_id)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except BookingConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=exc.message) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/{booking_id}/cancel", response_model=BookingOut)
def cancel(
    booking_id: int,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
) -> BookingOut:
    try:
        return cancel_booking(db, user, booking_id)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
