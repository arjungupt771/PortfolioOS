import uuid
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.connection import get_db
from app.services.project_service import ProjectService

router = APIRouter(tags=["projects"])


class AnalyzeProjectRequest(BaseModel):
    repository_id: uuid.UUID


class UpdateProjectRequest(BaseModel):
    title: str | None = None
    description: str | None = None
    featured: bool | None = None
    status: str | None = None


def _serialize_project(p) -> dict:
    return {
        "id": str(p.id),
        "repository_id": str(p.repository_id),
        "title": p.title,
        "slug": p.slug,
        "description": p.description,
        "quality_score": p.quality_score,
        "confidence": p.confidence,
        "featured": p.featured,
        "status": p.status,
        "analysis_payload": p.analysis_payload,
        "created_at": p.created_at,
        "updated_at": p.updated_at,
    }


@router.get("/projects")
async def list_projects(db: AsyncSession = Depends(get_db)):
    service = ProjectService(db)
    projects = await service.list_projects()
    return [_serialize_project(p) for p in projects]


@router.get("/projects/{project_id}")
async def get_project(project_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    service = ProjectService(db)
    project = await service.get_project(project_id)
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    return _serialize_project(project)


@router.post("/projects/analyze")
async def analyze_project(payload: AnalyzeProjectRequest, db: AsyncSession = Depends(get_db)):
    service = ProjectService(db)
    try:
        project = await service.analyze_repository(payload.repository_id)
        return _serialize_project(project)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.patch("/projects/{project_id}")
async def update_project(
    project_id: uuid.UUID, payload: UpdateProjectRequest, db: AsyncSession = Depends(get_db)
):
    service = ProjectService(db)
    project = await service.get_project(project_id)
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

    if payload.title is not None:
        project.title = payload.title
    if payload.description is not None:
        project.description = payload.description
    if payload.featured is not None:
        project.featured = payload.featured
    if payload.status is not None:
        project.status = payload.status

    await db.commit()
    await db.refresh(project)
    return _serialize_project(project)


@router.post("/projects/{project_id}/feature")
async def feature_project(project_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    service = ProjectService(db)
    project = await service.get_project(project_id)
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    project.featured = True
    await db.commit()
    return {"id": str(project.id), "featured": True}


@router.post("/projects/{project_id}/exclude")
async def exclude_project(project_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    service = ProjectService(db)
    project = await service.get_project(project_id)
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    project.featured = False
    project.status = "excluded"
    await db.commit()
    return {"id": str(project.id), "status": "excluded"}
