from fastapi import APIRouter, Depends

from app.deps import current_user, get_bookings, parse_id
from app.services.bookings import BookingService

router = APIRouter(prefix="/api/bookings", tags=["bookings"], dependencies=[Depends(current_user)])


@router.get("/me")
def my_bookings(user: dict = Depends(current_user), svc: BookingService = Depends(get_bookings)):
    return svc.list_for_user(user["id"])


@router.post("/{booking_id}/cancel")
def cancel_booking(booking_id: str, user: dict = Depends(current_user),
                   svc: BookingService = Depends(get_bookings)):
    return svc.cancel(user["id"], parse_id(booking_id))
