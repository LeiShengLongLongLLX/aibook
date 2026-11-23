from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db import get_db
from app.schemas import BookingCreate, BookingOut
from app.services.booking_service import (
    BookingConflictError,
    cancel_booking,
    create_booking,
    list_my_bookings,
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
