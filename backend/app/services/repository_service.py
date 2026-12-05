import hashlib
import json
import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models.repository import Repository, RepositoryScan
from app.integrations.github.client import GitHubClient


def compute_content_hash(payload: dict[str, Any]) -> str:
    """Compute a deterministic SHA-256 hash for change detection."""
    serialized = json.dumps(payload, sort_keys=True, default=str).encode("utf-8")
    return hashlib.sha256(serialized).hexdigest()


class RepositoryService:
    """Deterministic service for discovering and incrementally syncing GitHub repositories."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def list_repositories(self, user_id: uuid.UUID) -> list[Repository]:
        stmt = (
            select(Repository)
            .where(Repository.user_id == user_id)
            .order_by(Repository.created_at.desc())
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def sync_repositories(
        self, user_id: uuid.UUID, client: GitHubClient
    ) -> dict[str, Any]:
        """Fetch repos from GitHub and store only new or changed snapshots."""
        remote_repos = await client.list_repositories()
        synced_count = 0
        skipped_count = 0
        changed_repo_ids: list[str] = []

        for remote in remote_repos:
            github_id = remote["id"]
            full_name = remote["full_name"]
            default_branch = remote.get("default_branch", "main")

            stmt = select(Repository).where(Repository.github_id == github_id)
            existing = (await self.db.execute(stmt)).scalar_one_or_none()

            if not existing:
                existing = Repository(
                    user_id=user_id,
                    github_id=github_id,
                    name=remote["name"],
                    full_name=full_name,
                    default_branch=default_branch,
                    is_private=remote.get("private", False),
                    is_fork=remote.get("fork", False),
                )
                self.db.add(existing)
                await self.db.flush()

            commits = await client.get_recent_commits(full_name, per_page=5)
            latest_sha = commits[0]["sha"] if commits else "empty"

            last_scan_stmt = (
                select(RepositoryScan)
                .where(RepositoryScan.repository_id == existing.id)
                .order_by(RepositoryScan.created_at.desc())
                .limit(1)
            )
            last_scan = (await self.db.execute(last_scan_stmt)).scalar_one_or_none()

            if last_scan and last_scan.commit_sha == latest_sha:
                skipped_count += 1
                continue

            readme = await client.get_readme(full_name)
            languages = await client.get_languages(full_name)
            file_tree = await client.get_tree(full_name, default_branch)

            snapshot = {
                "description": remote.get("description") or "",
                "topics": remote.get("topics", []),
                "languages": languages,
                "readme": readme[:15000],
                "file_tree": file_tree[:500],
                "latest_commits": [
                    {
                        "sha": c["sha"],
                        "message": c.get("commit", {}).get("message", ""),
                    }
                    for c in commits
                ],
                "html_url": remote.get("html_url"),
                "stargazers_count": remote.get("stargazers_count", 0),
            }
            content_hash = compute_content_hash(snapshot)

            scan = RepositoryScan(
                repository_id=existing.id,
                commit_sha=latest_sha,
                content_hash=content_hash,
                scan_status="completed",
                metadata_snapshot=snapshot,
            )
            existing.last_scanned_at = datetime.now(timezone.utc)
            self.db.add(scan)
            synced_count += 1
            changed_repo_ids.append(str(existing.id))

        await self.db.commit()
        return {
            "total_remote": len(remote_repos),
            "synced": synced_count,
            "skipped_unchanged": skipped_count,
            "changed_repository_ids": changed_repo_ids,
        }
