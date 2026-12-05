import uuid
from datetime import date
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.connection import get_db
from app.database.models.profile import Experience, Skill
from app.services.profile_service import ProfileService
from app.services.user_service import get_or_create_default_user

router = APIRouter(tags=["profile"])


class SkillUpdateRequest(BaseModel):
    verification_status: str | None = None
    category: str | None = None


class ExperienceCreateRequest(BaseModel):
    company: str
    role: str
    start_date: date
    end_date: date | None = None
    description: str = ""


class ExperienceUpdateRequest(BaseModel):
    role: str | None = None
    end_date: date | None = None
    description: str | None = None


class AchievementCreateRequest(BaseModel):
    title: str
    description: str = ""
    achieved_date: date | None = None


@router.get("/profile")
async def get_profile(db: AsyncSession = Depends(get_db)):
    user = await get_or_create_default_user(db)
    service = ProfileService(db)
    skills = await service.list_skills(user.id)
    experience = await service.list_experience(user.id)
    achievements = await service.list_achievements(user.id)
    return {
        "user": {"id": str(user.id), "email": user.email, "name": user.name},
        "skills_count": len(skills),
        "experience_count": len(experience),
        "achievements_count": len(achievements),
    }


@router.get("/skills")
async def list_skills(db: AsyncSession = Depends(get_db)):
    user = await get_or_create_default_user(db)
    skills = await ProfileService(db).list_skills(user.id)
    return [
        {
            "id": str(s.id),
            "name": s.name,
            "category": s.category,
            "verification_status": s.verification_status,
        }
        for s in skills
    ]


@router.post("/skills/recommend")
async def recommend_skills(db: AsyncSession = Depends(get_db)):
    user = await get_or_create_default_user(db)
    created = await ProfileService(db).recommend_skills_from_projects(user.id)
    return {"recommended_count": len(created), "skills": [s.name for s in created]}


@router.patch("/skills/{skill_id}")
async def update_skill(
    skill_id: uuid.UUID, payload: SkillUpdateRequest, db: AsyncSession = Depends(get_db)
):
    skill = (await db.execute(select(Skill).where(Skill.id == skill_id))).scalar_one_or_none()
    if not skill:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Skill not found")
    if payload.verification_status is not None:
        skill.verification_status = payload.verification_status
    if payload.category is not None:
        skill.category = payload.category
    await db.commit()
    return {"id": str(skill.id), "verification_status": skill.verification_status}


@router.get("/experience")
async def list_experience(db: AsyncSession = Depends(get_db)):
    user = await get_or_create_default_user(db)
    items = await ProfileService(db).list_experience(user.id)
    return [
        {
            "id": str(e.id),
            "company": e.company,
            "role": e.role,
            "start_date": e.start_date,
            "end_date": e.end_date,
            "description": e.description,
        }
        for e in items
    ]


@router.post("/experience")
async def create_experience(
    payload: ExperienceCreateRequest, db: AsyncSession = Depends(get_db)
):
    user = await get_or_create_default_user(db)
    exp = await ProfileService(db).add_experience(
        user_id=user.id,
        company=payload.company,
        role=payload.role,
        start_date=payload.start_date,
        end_date=payload.end_date,
        description=payload.description,
    )
    return {"id": str(exp.id), "company": exp.company, "role": exp.role}


@router.patch("/experience/{exp_id}")
async def update_experience(
    exp_id: uuid.UUID, payload: ExperienceUpdateRequest, db: AsyncSession = Depends(get_db)
):
    exp = (
        await db.execute(select(Experience).where(Experience.id == exp_id))
    ).scalar_one_or_none()
    if not exp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Experience not found")
    if payload.role is not None:
        exp.role = payload.role
    if payload.end_date is not None:
        exp.end_date = payload.end_date
    if payload.description is not None:
        exp.description = payload.description
    await db.commit()
    return {"id": str(exp.id), "role": exp.role, "end_date": exp.end_date}


@router.get("/achievements")
async def list_achievements(db: AsyncSession = Depends(get_db)):
    user = await get_or_create_default_user(db)
    items = await ProfileService(db).list_achievements(user.id)
    return [
        {
            "id": str(a.id),
            "title": a.title,
            "description": a.description,
            "achieved_date": a.achieved_date,
        }
        for a in items
    ]


@router.post("/achievements")
async def create_achievement(
    payload: AchievementCreateRequest, db: AsyncSession = Depends(get_db)
):
    user = await get_or_create_default_user(db)
    ach = await ProfileService(db).add_achievement(
        user_id=user.id,
        title=payload.title,
        description=payload.description,
        achieved_date=payload.achieved_date,
    )
    return {"id": str(ach.id), "title": ach.title}
