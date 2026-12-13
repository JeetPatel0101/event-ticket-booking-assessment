"""Application factory and error handling."""
import os
from pathlib import Path

from fastapi import FastAPI, Request 
from fastapi.exceptions import RequestValidationError  
from fastapi.middleware.cors import CORSMiddleware  
from fastapi.responses import JSONResponse  
from starlette.exceptions import HTTPException as StarletteHTTPException  

from app.clock import Clock, system_clock
from app.db import init_db
from app.errors import HttpError
from app.email import EmailNotifier
from app.routers import auth, bookings, events, features, users


def create_app(db_path: str, jwt_secret: str, clock: Clock = system_clock,
               admin_secret: str | None = None) -> FastAPI:
    """Dependencies (DB path, secret, clock) are injected so tests can control them."""
    init_db(db_path)
    app = FastAPI(title="Admit One – Event Ticket Booking API", docs_url="/api/docs", openapi_url="/api/openapi.json")
    app.state.db_path, app.state.jwt_secret, app.state.clock = db_path, jwt_secret, clock
    app.state.email = EmailNotifier()
    app.state.admin_secret = admin_secret

    app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
    for module in (auth, events, bookings, users, features):
        app.include_router(module.router)

    @app.get("/api/health")
    def health():
        return {"status": "ok"}

    # All errors share one shape: {"error": "message"}.
    @app.exception_handler(HttpError)
    async def _http_error(_: Request, exc: HttpError):
        return JSONResponse({"error": exc.message}, status_code=exc.status)

    @app.exception_handler(RequestValidationError)
    async def _bad_body(_: Request, __: RequestValidationError):
        return JSONResponse({"error": "Malformed JSON body"}, status_code=400)

    @app.exception_handler(StarletteHTTPException)
    async def _starlette(_: Request, exc: StarletteHTTPException):
        message = "Route not found" if exc.status_code == 404 else str(exc.detail)
        return JSONResponse({"error": message}, status_code=exc.status_code)

    return app


def get_app() -> FastAPI:
    """Entry point for uvicorn: `uvicorn app.main:get_app --factory`."""
    from app.seed import seed

    db_path = os.environ.get("DB_PATH", str(Path(__file__).resolve().parent.parent / "data" / "tickets.db"))
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    secret = os.environ.get("JWT_SECRET")
    if not secret:
        print("JWT_SECRET not set; using an insecure development secret.")
        secret = "dev-only-secret-change-me-32-bytes-min"
    app = create_app(db_path, secret, admin_secret=os.environ.get("ADMIN_SECRET"))
    seed(db_path, secret)
    return app
