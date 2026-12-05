import re
import uuid
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.project_analyst.agent import ProjectAnalystAgent
from app.database.models.project import Project, ProjectEvidence
from app.database.models.repository import Repository, RepositoryScan
from app.services.repo_analyzer import analyze_snapshot_deterministically


def slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug or "project"


class ProjectService:
    """Service for analyzing repositories and managing curated portfolio projects."""

    def __init__(self, db: AsyncSession, analyst: ProjectAnalystAgent | None = None) -> None:
        self.db = db
        self.analyst = analyst or ProjectAnalystAgent()

    async def list_projects(self) -> list[Project]:
        stmt = select(Project).order_by(Project.quality_score.desc(), Project.created_at.desc())
        return list((await self.db.execute(stmt)).scalars().all())

    async def get_project(self, project_id: uuid.UUID) -> Project | None:
        stmt = select(Project).where(Project.id == project_id)
        return (await self.db.execute(stmt)).scalar_one_or_none()

    async def analyze_repository(self, repository_id: uuid.UUID) -> Project:
        repo = (
            await self.db.execute(select(Repository).where(Repository.id == repository_id))
        ).scalar_one_or_none()
        if not repo:
            raise ValueError(f"Repository {repository_id} not found.")

        scan = (
            await self.db.execute(
                select(RepositoryScan)
                .where(RepositoryScan.repository_id == repo.id)
                .order_by(RepositoryScan.created_at.desc())
                .limit(1)
            )
        ).scalar_one_or_none()
        snapshot = scan.metadata_snapshot if scan else {}

        signals = analyze_snapshot_deterministically(snapshot, is_fork=repo.is_fork)
        analysis = await self.analyst.analyze(repo.name, snapshot, signals)

        project = (
            await self.db.execute(select(Project).where(Project.repository_id == repo.id))
        ).scalar_one_or_none()

        if not project:
            project = Project(
                repository_id=repo.id,
                title=analysis.project_name,
                slug=slugify(repo.name),
                description=analysis.problem_statement,
                quality_score=analysis.quality_score,
                confidence=analysis.confidence,
                featured=analysis.recommendation == "FEATURE",
                status="pending_review",
                analysis_payload=analysis.model_dump(mode="json"),
            )
            self.db.add(project)
            await self.db.flush()
        else:
            project.title = analysis.project_name
            project.description = analysis.problem_statement
            project.quality_score = analysis.quality_score
            project.confidence = analysis.confidence
            project.analysis_payload = analysis.model_dump(mode="json")

        # Replace evidence with latest verified claims
        existing_ev = (
            await self.db.execute(
                select(ProjectEvidence).where(ProjectEvidence.project_id == project.id)
            )
        ).scalars().all()
        for ev in existing_ev:
            await self.db.delete(ev)

        for ev in analysis.evidence:
            self.db.add(
                ProjectEvidence(
                    project_id=project.id,
                    source_path=ev.source_path,
                    claim=ev.claim,
                    evidence_type=ev.evidence_type,
                )
            )

        await self.db.commit()
        await self.db.refresh(project)
        return project
