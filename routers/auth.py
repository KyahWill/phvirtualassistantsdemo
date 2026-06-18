import os
from typing import Annotated, Optional
from urllib.parse import urlencode

import httpx
from fastapi import APIRouter, Cookie, HTTPException, Response, status
from fastapi.responses import RedirectResponse

from deps import CurrentUser, DbDep
from dotenv import load_dotenv

load_dotenv()

router = APIRouter(prefix="/api/auth", tags=["auth"])

_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID", "")
_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET", "")
_REDIRECT_URI = os.getenv("GOOGLE_REDIRECT_URI",
                          "http://localhost:5321/api/auth/google/callback")

_GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
_GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
_GOOGLE_USERINFO_URL = "https://www.googleapis.com/oauth2/v3/userinfo"


@router.get("/google")
def google_login():
    if not _CLIENT_ID:
        raise HTTPException(
            status_code=500, detail="GOOGLE_CLIENT_ID is not configured")
    params = {
        "client_id": _CLIENT_ID,
        "redirect_uri": _REDIRECT_URI,
        "response_type": "code",
        "scope": "openid email profile",
        "access_type": "offline",
        "prompt": "select_account",
    }
    return RedirectResponse(f"{_GOOGLE_AUTH_URL}?{urlencode(params)}")


@router.get("/google/callback")
async def google_callback(
    code: str,
    db: DbDep,
    error: Optional[str] = None,
):
    if error:
        return RedirectResponse("/login?error=google_denied", status_code=302)

    async with httpx.AsyncClient() as client:
        token_resp = await client.post(_GOOGLE_TOKEN_URL, data={
            "grant_type": "authorization_code",
            "code": code,
            "client_id": _CLIENT_ID,
            "client_secret": _CLIENT_SECRET,
            "redirect_uri": _REDIRECT_URI,
        })

    if token_resp.status_code != 200:
        raise HTTPException(
            status_code=400, detail="Failed to exchange authorization code with Google")

    access_token = token_resp.json().get("access_token")

    async with httpx.AsyncClient() as client:
        userinfo_resp = await client.get(
            _GOOGLE_USERINFO_URL,
            headers={"Authorization": f"Bearer {access_token}"},
        )

    if userinfo_resp.status_code != 200:
        raise HTTPException(
            status_code=400, detail="Failed to fetch user info from Google")

    info = userinfo_resp.json()
    google_id = info["sub"]
    email = info["email"]
    full_name = info.get("name", "")

    user = db.get_user_by_google_id(google_id)
    if not user:
        existing = db.get_user_by_email(email)
        if existing:
            db.update_user(existing.id, google_id=google_id)
            user = db.get_user_by_id(existing.id)
        else:
            user = db.create_google_user(email, full_name, google_id)

    session_token = db.create_session(user.id)
    redirect = RedirectResponse(url="/onboarding", status_code=302)
    redirect.set_cookie(
        key="session_token",
        value=session_token,
        httponly=True,
        samesite="lax",
        max_age=60 * 60 * 24 * 30,
    )
    return redirect


@router.post("/logout")
def logout(
    response: Response,
    db: DbDep,
    session_token: Annotated[Optional[str], Cookie()] = None,
):
    if session_token:
        db.delete_session(session_token)
    response.delete_cookie("session_token")
    return {"ok": True}


@router.get("/me")
def me(user: CurrentUser):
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
