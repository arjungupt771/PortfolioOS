from typing import Any, TypedDict


class PortfolioState(TypedDict, total=False):
    """Lightweight LangGraph workflow state storing IDs and status flags."""

    trigger_type: str
    user_id: str
    repository_ids: list[str]
    changed_repositories: list[str]
    project_ids: list[str]
    content_version_ids: list[str]
    pending_approval: bool
    approved: bool
    github_branch: str | None
    pull_request_url: str | None
    execution_status: str
    errors: list[str]
    summary: dict[str, Any]
