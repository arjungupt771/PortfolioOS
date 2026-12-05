import uuid
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.content_writer.agent import ContentWriterAgent
from app.agents.update_executor.agent import UpdateExecutorAgent
from app.config import get_settings
from app.core.security import decrypt_secret
from app.database.connection import get_db
from app.database.models.project import Project
from app.database.models.user import GitHubConnection
from app.database.models.workflow import Approval, ContentVersion
from app.integrations.github.client import GitHubClient
from app.services.user_service import get_or_create_default_user

router = APIRouter(tags=["updates"])


class ProposeUpdateRequest(BaseModel):
    project_id: uuid.UUID


class ApprovalDecisionRequest(BaseModel):
    reviewer: str = "owner"


@router.get("/updates")
async def list_updates(db: AsyncSession = Depends(get_db)):
    stmt = select(ContentVersion).order_by(ContentVersion.created_at.desc())
    items = list((await db.execute(stmt)).scalars().all())
    return [
        {
            "id": str(v.id),
            "content_type": v.content_type,
            "old_content": v.old_content,
            "new_content": v.new_content,
            "status": v.status,
            "created_at": v.created_at,
        }
        for v in items
    ]


@router.post("/updates/propose")
async def propose_project_update(
    payload: ProposeUpdateRequest, db: AsyncSession = Depends(get_db)
):
    user = await get_or_create_default_user(db)
    project = (
        await db.execute(select(Project).where(Project.id == payload.project_id))
    ).scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

    writer = ContentWriterAgent()
    draft = await writer.draft_project_content(
        title=project.title,
        slug=project.slug,
        analysis_payload=project.analysis_payload or {},
        featured=project.featured,
    )

    version = ContentVersion(
        user_id=user.id,
        content_type="content/projects.json",
        old_content={"title": project.title, "description": project.description},
        new_content=draft.model_dump(mode="json"),
        status="pending_review",
    )
    db.add(version)
    await db.commit()
    await db.refresh(version)
    return {
        "id": str(version.id),
        "status": version.status,
        "new_content": version.new_content,
    }


@router.post("/updates/{version_id}/approve")
async def approve_update(
    version_id: uuid.UUID,
    payload: ApprovalDecisionRequest | None = None,
    db: AsyncSession = Depends(get_db),
):
    version = (
        await db.execute(select(ContentVersion).where(ContentVersion.id == version_id))
    ).scalar_one_or_none()
    if not version:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Update not found")
    if version.status == "approved":
        return {"id": str(version.id), "status": "approved"}

    version.status = "approved"
    db.add(
        Approval(
            content_version_id=version.id,
            decision="approved",
            reviewer=(payload.reviewer if payload else "owner"),
        )
    )
    await db.commit()
    return {"id": str(version.id), "status": "approved"}


@router.post("/updates/{version_id}/reject")
async def reject_update(
    version_id: uuid.UUID,
    payload: ApprovalDecisionRequest | None = None,
    db: AsyncSession = Depends(get_db),
):
    version = (
        await db.execute(select(ContentVersion).where(ContentVersion.id == version_id))
    ).scalar_one_or_none()
    if not version:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Update not found")

    version.status = "rejected"
    db.add(
        Approval(
            content_version_id=version.id,
            decision="rejected",
            reviewer=(payload.reviewer if payload else "owner"),
        )
    )
    await db.commit()
    return {"id": str(version.id), "status": "rejected"}


@router.post("/updates/{version_id}/execute")
async def execute_update(version_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    version = (
        await db.execute(select(ContentVersion).where(ContentVersion.id == version_id))
    ).scalar_one_or_none()
    if not version:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Update not found")
    if version.status != "approved":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only approved updates can be executed.",
        )

    settings = get_settings()
    conn = (
        await db.execute(
            select(GitHubConnection).where(GitHubConnection.connection_type == "portfolio")
        )
    ).scalar_one_or_none()
    token = (
        decrypt_secret(conn.encrypted_credentials)
        if conn and conn.encrypted_credentials
        else settings.github_personal_access_token
    )
    if not token or not settings.portfolio_repo_full_name:
        version.status = "published_dry_run"
        await db.commit()
        return {
            "id": str(version.id),
            "status": version.status,
            "message": "Portfolio GitHub repo/token not configured; validated in dry-run mode.",
        }

    client = GitHubClient(access_token=token)
    executor = UpdateExecutorAgent()
    result = await executor.execute_github_pr(
        client=client,
        portfolio_repo=settings.portfolio_repo_full_name,
        target_path=version.content_type,
        new_item=version.new_content,
    )
    version.status = "pr_opened"
    await db.commit()
    return {"id": str(version.id), "status": version.status, **result}


@router.post("/updates/{version_id}/rollback")
async def rollback_update(version_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    version = (
        await db.execute(select(ContentVersion).where(ContentVersion.id == version_id))
    ).scalar_one_or_none()
    if not version:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Update not found")
    version.status = "rolled_back"
    await db.commit()
    return {"id": str(version.id), "status": "rolled_back"}
