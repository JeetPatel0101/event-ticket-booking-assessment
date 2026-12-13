"""FastAPI dependencies: per-request DB connection, services and authentication."""
import sqlite3
from typing import Any, Iterator

from fastapi import Depends, Request

from app.clock import Clock
from app.db import connect
from app.errors import HttpError, bad_request, forbidden, unauthorized
from app.services.auth import AuthService
from app.services.bookings import BookingService
from app.services.events import EventService
from app.services.features import FeatureService


def get_conn(request: Request) -> Iterator[sqlite3.Connection]:
    conn = connect(request.app.state.db_path)
    try:
        yield conn
    finally:
        conn.close()


def get_clock(request: Request) -> Clock:
    return request.app.state.clock


def get_auth(request: Request, conn=Depends(get_conn), clock=Depends(get_clock)) -> AuthService:
    return AuthService(conn, request.app.state.jwt_secret, clock, request.app.state.email)


def get_events(conn=Depends(get_conn), clock=Depends(get_clock)) -> EventService:
    return EventService(conn, clock)


def get_bookings(request: Request, conn=Depends(get_conn), clock=Depends(get_clock)) -> BookingService:
    return BookingService(conn, clock, request.app.state.email)


def get_features(conn=Depends(get_conn), clock=Depends(get_clock)) -> FeatureService:
    return FeatureService(conn, clock)


def current_user(request: Request, auth: AuthService = Depends(get_auth)) -> dict:
    """Requires 'Authorization: Bearer <jwt>'."""
    scheme, _, token = request.headers.get("authorization", "").partition(" ")
    if scheme != "Bearer" or not token:
        raise unauthorized("Authentication required")
    return auth.verify(token)


def require_admin(user: dict = Depends(current_user)) -> dict:
    if user["role"] != "admin":
        raise forbidden("Admin access required")
    return user


def as_dict(body: Any) -> dict:
    return body if isinstance(body, dict) else {}


def parse_id(raw: str) -> int:
    if not raw.isdigit() or int(raw) < 1:
        raise bad_request("id must be a positive integer")
    return int(raw)
