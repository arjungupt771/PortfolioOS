import datetime
from typing import Literal
from pydantic import BaseModel, Field


class ProjectContentItem(BaseModel):
    """Canonical project entry for the public portfolio content layer."""

    title: str
    slug: str
    short_description: str
    full_description: str = ""
    problem: str = ""
    solution: str = ""
    features: list[str] = Field(default_factory=list)
    tech_stack: list[str] = Field(default_factory=list)
    github_url: str | None = None
    demo_url: str | None = None
    featured: bool = False
    visibility: Literal["public", "private"] = "public"
    status: str = "pending_review"


class SkillContentItem(BaseModel):
    """Canonical skill entry for the public portfolio."""

    name: str
    category: str
    proficiency: str | None = None


class ExperienceContentItem(BaseModel):
    """Canonical experience entry for the public portfolio."""

    company: str
    role: str
    start_date: datetime.date
    end_date: datetime.date | None = None
    description: str = ""


class AchievementContentItem(BaseModel):
    """Canonical achievement entry for the public portfolio."""

    title: str
    description: str = ""
    date: datetime.date | None = None


class PortfolioBundle(BaseModel):
    """Complete structured portfolio content bundle."""

    schema_version: str = "1.0.0"
    projects: list[ProjectContentItem] = Field(default_factory=list)
    skills: list[SkillContentItem] = Field(default_factory=list)
    experience: list[ExperienceContentItem] = Field(default_factory=list)
    achievements: list[AchievementContentItem] = Field(default_factory=list)
