from typing import Any

from fastapi import APIRouter, Body, Depends

from app.deps import as_dict, current_user, get_features, parse_id, require_admin
from app.services.features import FeatureService

router = APIRouter(tags=["features"])


@router.get("/api/admin/analytics", dependencies=[Depends(require_admin)])
def analytics(svc: FeatureService = Depends(get_features)):
    return svc.analytics()


@router.get("/api/admin/audit", dependencies=[Depends(require_admin)])
def audit(svc: FeatureService = Depends(get_features)):
    return svc.audit_list()


@router.get("/api/admin/promos", dependencies=[Depends(require_admin)])
def promos(svc: FeatureService = Depends(get_features)):
    return svc.list_promos()


@router.post("/api/admin/promos", status_code=201, dependencies=[Depends(require_admin)])
def create_promo(body: Any = Body(None), svc: FeatureService = Depends(get_features)):
    return svc.create_promo(as_dict(body))


@router.post("/api/promos/validate")
def validate_promo(body: Any = Body(None), svc: FeatureService = Depends(get_features)):
    data = as_dict(body)
    return svc.validate_promo(data.get("code"), float(data.get("subtotal", 0)))


@router.post("/api/tickets/verify", dependencies=[Depends(require_admin)])
def verify_ticket(body: Any = Body(None), svc: FeatureService = Depends(get_features)):
    code = as_dict(body).get("code")
    row = svc.conn.execute(
        "SELECT b.*,e.name,e.venue,e.date_time,tc.seat_code,tc.ticket_number "
        "FROM ticket_codes tc "
        "JOIN bookings b ON b.id=tc.booking_id "
        "JOIN events e ON e.id=b.event_id "
        "WHERE tc.ticket_code=?", (code,)
    ).fetchone()
    if row is None:
        row = svc.conn.execute(
            "SELECT b.*,e.name,e.venue,e.date_time,NULL AS seat_code,NULL AS ticket_number "
            "FROM bookings b JOIN events e ON e.id=b.event_id "
            "WHERE b.ticket_code=?", (code,)
        ).fetchone()
    if row is None:
        from app.errors import not_found
        raise not_found("Ticket not found")
    return {
        "valid": row["status"] == "confirmed",
        "status": row["status"], "ticketCode": code,
        "bookingId": row["id"], "tickets": row["tickets"],
        "seatCode": row["seat_code"], "ticketNumber": row["ticket_number"],
        "event": {"name": row["name"], "venue": row["venue"], "dateTime": row["date_time"]},
    }


@router.get("/api/events/{event_id}/reviews")
def event_reviews(event_id: str, svc: FeatureService = Depends(get_features)):
    return svc.reviews(parse_id(event_id))


@router.post("/api/events/{event_id}/reviews")
def add_review(
    event_id: str,
    body: Any = Body(None),
    user: dict = Depends(current_user),
    svc: FeatureService = Depends(get_features),
):
    return svc.review(parse_id(event_id), user["id"], as_dict(body))
