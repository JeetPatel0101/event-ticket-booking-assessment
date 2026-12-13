import os
from typing import Any

from fastapi import APIRouter, Body, Depends, Request

from app.deps import as_dict, get_auth
from app.services.auth import AuthService

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/register", status_code=201)
def register(body: Any = Body(None), auth: AuthService = Depends(get_auth)):
    return auth.register(as_dict(body))


@router.post("/login")
def login(body: Any = Body(None), auth: AuthService = Depends(get_auth)):
    return auth.login(as_dict(body))


@router.post("/admin-link")
def admin_link(request: Request, body: Any = Body(None), auth: AuthService = Depends(get_auth)):
    data = as_dict(body)
    return auth.admin_login(
        data.get("secret"),
        request.app.state.admin_secret,
        data.get("email"),
        data.get("password"),
    )


@router.post("/forgot-password")
def forgot_password(request: Request, body: Any = Body(None), auth: AuthService = Depends(get_auth)):
    data = as_dict(body)
    base = os.environ.get("FRONTEND_URL", "http://localhost:5173").rstrip("/") + "/reset-password"
    auth.request_password_reset(data.get("email"), base)
    return {"message": "If an account exists for that email, a reset link has been sent."}


@router.post("/reset-password")
def reset_password(body: Any = Body(None), auth: AuthService = Depends(get_auth)):
    data = as_dict(body)
    auth.reset_password(data.get("token"), data.get("password"))
    return {"message": "Password updated successfully."}
