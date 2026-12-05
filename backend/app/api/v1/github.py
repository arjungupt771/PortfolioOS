from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.core.security import (
    decrypt_secret,
    encrypt_secret,
    verify_github_webhook_signature,
)
from app.database.connection import get_db
from app.database.models.user import GitHubConnection
from app.integrations.github.client import GitHubClient
from app.services.repository_service import RepositoryService
from app.services.user_service import get_or_create_default_user

router = APIRouter(tags=["github"])


class GitHubConnectRequest(BaseModel):
    """Connect a GitHub account using an OAuth/App token or PAT."""

    access_token: str
    connection_type: str = "source"
    installation_id: str | None = None


@router.get("/github/connection")
async def get_github_connection(db: AsyncSession = Depends(get_db)):
    user = await get_or_create_default_user(db)
    stmt = select(GitHubConnection).where(GitHubConnection.user_id == user.id)
    connections = list((await db.execute(stmt)).scalars().all())
    return {
        "connected": len(connections) > 0,
        "connections": [
            {
                "id": str(c.id),
                "connection_type": c.connection_type,
                "installation_id": c.installation_id,
                "status": c.status,
                "created_at": c.created_at,
            }
            for c in connections
        ],
    }


@router.post("/github/connection")
async def connect_github(
    payload: GitHubConnectRequest, db: AsyncSession = Depends(get_db)
):
    user = await get_or_create_default_user(db)
    stmt = select(GitHubConnection).where(
        GitHubConnection.user_id == user.id,
        GitHubConnection.connection_type == payload.connection_type,
    )
    conn = (await db.execute(stmt)).scalar_one_or_none()
    encrypted = encrypt_secret(payload.access_token)

    if conn:
        conn.encrypted_credentials = encrypted
        conn.installation_id = payload.installation_id
        conn.status = "active"
    else:
        conn = GitHubConnection(
            user_id=user.id,
            connection_type=payload.connection_type,
            installation_id=payload.installation_id,
            encrypted_credentials=encrypted,
            status="active",
        )
        db.add(conn)

    await db.commit()
    return {"status": "connected", "connection_type": payload.connection_type}


@router.delete("/github/connection")
async def disconnect_github(
    connection_type: str = "source", db: AsyncSession = Depends(get_db)
):
    user = await get_or_create_default_user(db)
    stmt = select(GitHubConnection).where(
        GitHubConnection.user_id == user.id,
        GitHubConnection.connection_type == connection_type,
    )
    conn = (await db.execute(stmt)).scalar_one_or_none()
    if conn:
        await db.delete(conn)
        await db.commit()
    return {"status": "disconnected", "connection_type": connection_type}


@router.get("/github/repositories")
async def list_repositories(db: AsyncSession = Depends(get_db)):
    user = await get_or_create_default_user(db)
    service = RepositoryService(db)
    repos = await service.list_repositories(user.id)
    return [
        {
            "id": str(r.id),
            "github_id": r.github_id,
            "name": r.name,
            "full_name": r.full_name,
            "default_branch": r.default_branch,
            "is_private": r.is_private,
            "is_fork": r.is_fork,
            "last_scanned_at": r.last_scanned_at,
        }
        for r in repos
    ]


@router.post("/github/sync")
async def sync_github_repositories(db: AsyncSession = Depends(get_db)):
    user = await get_or_create_default_user(db)
    stmt = select(GitHubConnection).where(
        GitHubConnection.user_id == user.id,
        GitHubConnection.connection_type == "source",
    )
    conn = (await db.execute(stmt)).scalar_one_or_none()
    settings = get_settings()
    token = (
        decrypt_secret(conn.encrypted_credentials)
        if conn and conn.encrypted_credentials
        else settings.github_personal_access_token
    )
    if not token:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No GitHub source connection configured.",
        )

    client = GitHubClient(access_token=token)
    service = RepositoryService(db)
    return await service.sync_repositories(user.id, client)


@router.post("/webhooks/github")
async def github_webhook(
    request: Request,
    x_hub_signature_256: str | None = Header(default=None),
    x_github_event: str = Header(default="ping"),
):
    settings = get_settings()
    body = await request.body()
    if not verify_github_webhook_signature(
        body, x_hub_signature_256, settings.github_webhook_secret
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid GitHub webhook signature.",
        )
    return {"accepted": True, "event": x_github_event}
