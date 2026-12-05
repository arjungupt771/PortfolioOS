import json
import uuid
from typing import Any

from app.core.exceptions import PortfolioOSError
from app.integrations.github.client import GitHubClient
from app.integrations.portfolio.content_writer import (
    validate_allowlisted_path,
    validate_content_payload,
)


class UpdateExecutorAgent:
    """Executes approved content updates against an allowlisted portfolio repository."""

    async def execute_github_pr(
        self,
        client: GitHubClient,
        portfolio_repo: str,
        target_path: str,
        new_item: dict[str, Any],
        base_branch: str = "main",
    ) -> dict[str, Any]:
        normalized = validate_allowlisted_path(target_path)

        existing_raw = await client.get_file_content(portfolio_repo, normalized)
        existing_items: list[dict[str, Any]] = []
        if existing_raw.strip():
            parsed = json.loads(existing_raw)
            if not isinstance(parsed, list):
                raise PortfolioOSError(f"Expected JSON array in {normalized}")
            existing_items = parsed

        # Deduplicate or update by slug/name/title
        item_key = new_item.get("slug") or new_item.get("name") or new_item.get("title")
        updated_items: list[dict[str, Any]] = []
        replaced = False
        for existing in existing_items:
            existing_key = existing.get("slug") or existing.get("name") or existing.get("title")
            if item_key and existing_key == item_key:
                updated_items.append(new_item)
                replaced = True
            else:
                updated_items.append(existing)
        if not replaced:
            updated_items.append(new_item)

        validated = validate_content_payload(normalized, updated_items)
        branch_name = f"portfolioos/update-{uuid.uuid4().hex[:8]}"

        await client.create_branch(portfolio_repo, branch_name, from_branch=base_branch)
        await client.upsert_file(
            full_name=portfolio_repo,
            path=normalized,
            content=json.dumps(validated, indent=2) + "\n",
            message=f"chore(portfolio): update {normalized} via PortfolioOS",
            branch=branch_name,
        )
        pr = await client.create_pull_request(
            full_name=portfolio_repo,
            title=f"PortfolioOS: Update {normalized}",
            body=f"Automated portfolio content update for `{normalized}` approved in PortfolioOS.",
            head=branch_name,
            base=base_branch,
        )
        return {
            "branch": branch_name,
            "pull_request_url": pr.get("html_url"),
            "pull_request_number": pr.get("number"),
            "target_path": normalized,
        }
