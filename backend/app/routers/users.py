from typing import Any

from fastapi import APIRouter, Body, Depends

from app.deps import as_dict, current_user, get_auth, parse_id, require_admin
from app.services.auth import AuthService

router = APIRouter(prefix="/api/users", tags=["users"])


@router.get("/me")
def my_profile(user: dict = Depends(current_user), auth: AuthService = Depends(get_auth)):
    return auth.profile(user["id"])


@router.put("/me")
def update_profile(
    body: Any = Body(None),
    user: dict = Depends(current_user),
    auth: AuthService = Depends(get_auth),
):
    return auth.update_profile(user["id"], as_dict(body))


@router.get("")
def list_users(auth: AuthService = Depends(get_auth), _: dict = Depends(require_admin)):
    return auth.list_users()


@router.put("/{user_id}/role")
def set_role(
    user_id: str,
    body: Any = Body(None),
    auth: AuthService = Depends(get_auth),
    admin: dict = Depends(require_admin),
):
    data = as_dict(body)
    return auth.set_role(parse_id(user_id), data.get("role"), admin["id"])


@router.put("/{user_id}")
def update_user(
    user_id: str,
    body: Any = Body(None),
    auth: AuthService = Depends(get_auth),
    admin: dict = Depends(require_admin),
):
    return auth.update_user(parse_id(user_id), as_dict(body), admin["id"])


@router.delete("/{user_id}", status_code=204)
def delete_user(
    user_id: str,
    auth: AuthService = Depends(get_auth),
    admin: dict = Depends(require_admin),
):
    auth.delete_user(parse_id(user_id), admin["id"])
