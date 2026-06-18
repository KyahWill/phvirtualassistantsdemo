from typing import Optional

from fastapi import APIRouter, Query
from pydantic import BaseModel

from deps import CurrentBO, CurrentUser, CurrentVA, DbDep

router = APIRouter(prefix="/api", tags=["vas"])


# ── VA profile (self) ─────────────────────────────────────────────────────────

class VAProfileUpdate(BaseModel):
    title: Optional[str] = None
    rate_per_hour: Optional[float] = None
    skills: Optional[list[str]] = None
    availability: Optional[str] = None
    bio: Optional[str] = None
    portfolio: Optional[list] = None


@router.get("/va/profile")
def get_own_va_profile(user: CurrentVA, db: DbDep):
    profile = db.get_va_profile(user.id)
    if profile is None:
        return {}
    return {
        "title": profile.title,
        "rate_per_hour": profile.rate_per_hour,
        "skills": profile.skills,
        "availability": profile.availability,
        "bio": profile.bio,
        "portfolio": profile.portfolio,
        "profile_views": profile.profile_views,
    }


@router.patch("/va/profile")
def update_own_va_profile(body: VAProfileUpdate, user: CurrentVA, db: DbDep):
    updates = body.model_dump(exclude_none=True)
    profile = db.upsert_va_profile(user.id, **updates)
    return {
        "title": profile.title,
        "rate_per_hour": profile.rate_per_hour,
        "skills": profile.skills,
        "availability": profile.availability,
        "bio": profile.bio,
        "portfolio": profile.portfolio,
    }


@router.get("/va/dashboard")
def va_dashboard(user: CurrentVA, db: DbDep):
    return db.get_va_stats(user.id)


# ── Resume ────────────────────────────────────────────────────────────────────

class ResumeUpdate(BaseModel):
    basics: Optional[dict] = None
    experience: Optional[list] = None
    education: Optional[list] = None
    skills: Optional[list[str]] = None
    certifications: Optional[list] = None


@router.get("/va/resume")
def get_resume(user: CurrentVA, db: DbDep):
    resume = db.get_resume(user.id)
    if resume is None:
        return {"basics": {}, "experience": [], "education": [], "skills": [], "certifications": []}
    return {
        "basics": resume.basics,
        "experience": resume.experience,
        "education": resume.education,
        "skills": resume.skills,
        "certifications": resume.certifications,
        "updated_at": resume.updated_at,
    }


@router.put("/va/resume")
def save_resume(body: ResumeUpdate, user: CurrentVA, db: DbDep):
    updates = body.model_dump(exclude_none=True)
    resume = db.upsert_resume(user.id, **updates)
    return {
        "basics": resume.basics,
        "experience": resume.experience,
        "education": resume.education,
        "skills": resume.skills,
        "certifications": resume.certifications,
        "updated_at": resume.updated_at,
    }


# ── Browse VAs (BO) ───────────────────────────────────────────────────────────

@router.get("/vas")
def browse_vas(
    db: DbDep,
    user: CurrentUser,
    search: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    available_only: bool = Query(default=False),
):
    return db.list_va_profiles(search=search, category=category, available_only=available_only)


@router.get("/vas/{va_id}")
def get_va(va_id: str, db: DbDep, user: CurrentUser):
    from fastapi import HTTPException
    target = db.get_user_by_id(va_id)
    if not target or target.role != "va":
        raise HTTPException(status_code=404, detail="VA not found")
    profile = db.get_va_profile(va_id)
    resume = db.get_resume(va_id)

    if user.role == "bo":
        db.increment_profile_views(va_id)

    name = f"{target.first_name or ''} {target.last_name or ''}".strip() or target.full_name or "VA"
    return {
        "id": va_id,
        "name": name,
        "initials": "".join(p[0].upper() for p in name.split()[:2]),
        "profile": {
            "title": profile.title if profile else None,
            "rate_per_hour": profile.rate_per_hour if profile else None,
            "skills": profile.skills if profile else [],
            "availability": profile.availability if profile else "available",
            "bio": profile.bio if profile else None,
            "portfolio": profile.portfolio if profile else [],
        },
        "resume": {
            "basics": resume.basics if resume else {},
            "experience": resume.experience if resume else [],
            "education": resume.education if resume else [],
            "skills": resume.skills if resume else [],
            "certifications": resume.certifications if resume else [],
        } if resume else None,
    }
