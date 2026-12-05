import uuid
from datetime import date
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models.profile import Achievement, Experience, Skill, SkillEvidence
from app.database.models.project import Project


class ProfileService:
    """Service for managing skills, experience, and achievements."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def list_skills(self, user_id: uuid.UUID) -> list[Skill]:
        stmt = select(Skill).where(Skill.user_id == user_id).order_by(Skill.name.asc())
        return list((await self.db.execute(stmt)).scalars().all())

    async def recommend_skills_from_projects(self, user_id: uuid.UUID) -> list[Skill]:
        """Extract candidate skills from analyzed project evidence (never auto-verified)."""
        projects = list((await self.db.execute(select(Project))).scalars().all())
        existing_skills = {
            s.name.lower(): s for s in await self.list_skills(user_id)
        }
        created: list[Skill] = []

        for project in projects:
            payload = project.analysis_payload or {}
            technologies = payload.get("technologies", [])
            for tech in technologies:
                key = str(tech).strip()
                if not key or key.lower() in existing_skills:
                    continue
                skill = Skill(
                    user_id=user_id,
                    name=key,
                    category="Technology",
                    verification_status="needs_review",
                )
                self.db.add(skill)
                await self.db.flush()
                self.db.add(
                    SkillEvidence(
                        skill_id=skill.id,
                        repository_id=project.repository_id,
                        evidence=f"Observed in analyzed project '{project.title}'",
                    )
                )
                existing_skills[key.lower()] = skill
                created.append(skill)

        await self.db.commit()
        return created

    async def list_experience(self, user_id: uuid.UUID) -> list[Experience]:
        stmt = (
            select(Experience)
            .where(Experience.user_id == user_id)
            .order_by(Experience.start_date.desc())
        )
        return list((await self.db.execute(stmt)).scalars().all())

    async def add_experience(
        self,
        user_id: uuid.UUID,
        company: str,
        role: str,
        start_date: date,
        end_date: date | None = None,
        description: str = "",
    ) -> Experience:
        exp = Experience(
            user_id=user_id,
            company=company,
            role=role,
            start_date=start_date,
            end_date=end_date,
            description=description,
        )
        self.db.add(exp)
        await self.db.commit()
        await self.db.refresh(exp)
        return exp

    async def list_achievements(self, user_id: uuid.UUID) -> list[Achievement]:
        stmt = (
            select(Achievement)
            .where(Achievement.user_id == user_id)
            .order_by(Achievement.created_at.desc())
        )
        return list((await self.db.execute(stmt)).scalars().all())

    async def add_achievement(
        self,
        user_id: uuid.UUID,
        title: str,
        description: str = "",
        achieved_date: date | None = None,
    ) -> Achievement:
        ach = Achievement(
            user_id=user_id,
            title=title,
            description=description,
            achieved_date=achieved_date,
        )
        self.db.add(ach)
        await self.db.commit()
        await self.db.refresh(ach)
        return ach
