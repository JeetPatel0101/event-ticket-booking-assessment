from typing import Any

from fastapi import APIRouter, Body, Depends, Request, Response

from app.deps import as_dict, current_user, get_bookings, get_events, get_features, parse_id, require_admin
from app.services.bookings import BookingService
from app.services.events import EventService
from app.services.features import FeatureService

router = APIRouter(prefix="/api/events", tags=["events"], dependencies=[Depends(current_user)])


@router.get("")
def list_events(svc: EventService = Depends(get_events)):
    return svc.list_upcoming()


# Declared before the "/{event_id}" routes so "search" is never read as an id.
@router.get("/search")
def search_events(request: Request, svc: EventService = Depends(get_events)):
    return svc.search(dict(request.query_params))


@router.post("", status_code=201, dependencies=[Depends(require_admin)])
def create_event(body: Any = Body(None), svc: EventService = Depends(get_events),
                 feature: FeatureService = Depends(get_features),
                 admin: dict = Depends(require_admin)):
    result = svc.create(as_dict(body))
    feature.audit(admin["id"], "event_created", "event", result["id"], {"code": result["code"]})
    return result


@router.put("/{event_id}", dependencies=[Depends(require_admin)])
def update_event(event_id: str, body: Any = Body(None), svc: EventService = Depends(get_events),
                 feature: FeatureService = Depends(get_features), admin: dict = Depends(require_admin)):
    result = svc.update(parse_id(event_id), as_dict(body))
    feature.audit(admin["id"], "event_updated", "event", result["id"])
    return result


@router.delete("/{event_id}", status_code=204, dependencies=[Depends(require_admin)])
def delete_event(event_id: str, svc: EventService = Depends(get_events),
                 feature: FeatureService = Depends(get_features), admin: dict = Depends(require_admin)):
    eid = parse_id(event_id)
    svc.remove(eid)
    feature.audit(admin["id"], "event_deleted", "event", eid)
    return Response(status_code=204)


@router.post("/{event_id}/add-seats", dependencies=[Depends(require_admin)])
def add_seats(event_id: str, body: Any = Body(None), svc: EventService = Depends(get_events),
              feature: FeatureService = Depends(get_features), admin: dict = Depends(require_admin)):
    result = svc.add_seats(parse_id(event_id), as_dict(body).get("seats"))
    feature.audit(admin["id"], "seats_added", "event", result["id"], {"seats": as_dict(body).get("seats")})
    return result


@router.post("/{event_id}/book", status_code=201)
def book(event_id: str, body: Any = Body(None), user: dict = Depends(current_user),
         svc: BookingService = Depends(get_bookings)):
    data = as_dict(body)
    return svc.book(user["id"], parse_id(event_id), data.get("tickets"), data.get("promoCode"))
