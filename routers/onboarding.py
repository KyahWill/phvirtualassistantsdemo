from typing import Literal, Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from deps import CurrentUser, DbDep

router = APIRouter(prefix="/api", tags=["onboarding"])


class OnboardingRequest(BaseModel):
    role: Literal["va", "bo"]
    first_name: str
    last_name: str
    company: Optional[str] = None


@router.post("/onboarding")
def onboarding(body: OnboardingRequest, user: CurrentUser, db: DbDep):
    if not body.first_name.strip() or not body.last_name.strip():
        raise HTTPException(status_code=400, detail="First and last name are required.")
    if body.role == "bo" and not (body.company or "").strip():
        raise HTTPException(status_code=400, detail="Company name is required for business owner accounts.")

    updated = db.update_user(
        user.id,
        role=body.role,
        first_name=body.first_name.strip(),
        last_name=body.last_name.strip(),
        company=(body.company or "").strip() or None,
    )
    # Create an empty VA profile so the dashboard has a row to work from
    if body.role == "va":
        db.upsert_va_profile(updated.id)

    return {
        "id": updated.id,
        "role": updated.role,
        "first_name": updated.first_name,
        "last_name": updated.last_name,
    }
