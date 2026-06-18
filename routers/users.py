from typing import Annotated, Optional

from fastapi import APIRouter, Cookie, HTTPException, Response
from pydantic import BaseModel, EmailStr

from db.sqlite_adapter import hash_password, verify_password
from deps import CurrentUser, DbDep

router = APIRouter(prefix="/api/users", tags=["users"])


class UpdateProfileRequest(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    email: Optional[EmailStr] = None
    company: Optional[str] = None
    timezone: Optional[str] = None


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str


class NotificationPrefsRequest(BaseModel):
    new_matches: Optional[bool] = None
    new_messages: Optional[bool] = None
    profile_views: Optional[bool] = None
    weekly_digest: Optional[bool] = None


@router.get("/me")
def get_profile(user: CurrentUser):
    return {
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "first_name": user.first_name,
        "last_name": user.last_name,
        "role": user.role,
        "company": user.company,
        "timezone": user.timezone,
    }


@router.patch("/me")
def update_profile(body: UpdateProfileRequest, user: CurrentUser, db: DbDep):
    updates = body.model_dump(exclude_none=True)
    if "email" in updates:
        existing = db.get_user_by_email(updates["email"])
        if existing and existing.id != user.id:
            raise HTTPException(status_code=409, detail="That email is already in use.")
    updated = db.update_user(user.id, **updates)
    return {
        "id": updated.id,
        "email": updated.email,
        "first_name": updated.first_name,
        "last_name": updated.last_name,
        "company": updated.company,
        "timezone": updated.timezone,
    }


@router.patch("/me/password")
def change_password(body: ChangePasswordRequest, user: CurrentUser, db: DbDep):
    if not verify_password(body.current_password, user.password_hash):
        raise HTTPException(status_code=400, detail="Current password is incorrect.")
    if len(body.new_password) < 8:
        raise HTTPException(status_code=400, detail="New password must be at least 8 characters.")
    db.update_user(user.id, password_hash=hash_password(body.new_password))
    return {"ok": True}


@router.delete("/me", status_code=204)
def delete_account(
    user: CurrentUser,
    db: DbDep,
    response: Response,
    session_token: Annotated[Optional[str], Cookie()] = None,
):
    db.delete_user(user.id)
    response.delete_cookie("session_token")


@router.post("/me/logout-all")
def logout_all(
    user: CurrentUser,
    db: DbDep,
    response: Response,
):
    db.delete_all_sessions(user.id)
    response.delete_cookie("session_token")
    return {"ok": True}


@router.get("/me/notifications")
def get_notifications(user: CurrentUser, db: DbDep):
    prefs = db.get_notification_prefs(user.id)
    return {
        "new_matches": prefs.new_matches,
        "new_messages": prefs.new_messages,
        "profile_views": prefs.profile_views,
        "weekly_digest": prefs.weekly_digest,
    }


@router.patch("/me/notifications")
def update_notifications(body: NotificationPrefsRequest, user: CurrentUser, db: DbDep):
    updates = body.model_dump(exclude_none=True)
    prefs = db.update_notification_prefs(user.id, **updates)
    return {
        "new_matches": prefs.new_matches,
        "new_messages": prefs.new_messages,
        "profile_views": prefs.profile_views,
        "weekly_digest": prefs.weekly_digest,
    }
