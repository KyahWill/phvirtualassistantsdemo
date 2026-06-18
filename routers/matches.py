from typing import Literal, Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from deps import CurrentUser, CurrentVA, DbDep

router = APIRouter(prefix="/api/matches", tags=["matches"])


class CreateMatchRequest(BaseModel):
    va_id: str
    role_title: Optional[str] = None
    note: Optional[str] = None


class UpdateMatchRequest(BaseModel):
    status: Literal["accepted", "declined"]


@router.get("")
def list_matches(
    user: CurrentUser,
    db: DbDep,
    status: Optional[str] = Query(default=None, pattern="^(pending|accepted|declined)$"),
):
    return db.get_matches_for_user(user.id, status=status)


@router.post("", status_code=201)
def create_match(body: CreateMatchRequest, user: CurrentUser, db: DbDep):
    if user.role != "bo":
        raise HTTPException(status_code=403, detail="Only business owners can send match requests.")
    va = db.get_user_by_id(body.va_id)
    if not va or va.role != "va":
        raise HTTPException(status_code=404, detail="VA not found.")
    match = db.create_match(
        va_id=body.va_id,
        bo_id=user.id,
        role_title=body.role_title,
        note=body.note,
    )
    return {
        "id": match.id,
        "va_id": match.va_id,
        "bo_id": match.bo_id,
        "role_title": match.role_title,
        "note": match.note,
        "status": match.status,
        "created_at": match.created_at,
    }


@router.patch("/{match_id}")
def update_match(match_id: str, body: UpdateMatchRequest, user: CurrentVA, db: DbDep):
    match = db.get_match(match_id)
    if not match:
        raise HTTPException(status_code=404, detail="Match not found.")
    if match.va_id != user.id:
        raise HTTPException(status_code=403, detail="You can only update your own match requests.")
    if match.status != "pending":
        raise HTTPException(status_code=409, detail=f"Match is already {match.status}.")
    updated = db.update_match_status(match_id, body.status)
    return {
        "id": updated.id,
        "status": updated.status,
        "updated_at": updated.updated_at,
    }
