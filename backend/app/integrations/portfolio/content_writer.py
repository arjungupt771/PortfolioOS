import json
from pathlib import Path
from typing import Any

from app.core.exceptions import PortfolioOSError
from app.schemas.portfolio_content import (
    AchievementContentItem,
    ExperienceContentItem,
    ProjectContentItem,
    SkillContentItem,
)

ALLOWLISTED_CONTENT_FILES = {
    "content/projects.json": ProjectContentItem,
    "content/skills.json": SkillContentItem,
    "content/experience.json": ExperienceContentItem,
    "content/achievements.json": AchievementContentItem,
}


def validate_allowlisted_path(relative_path: str) -> str:
    """Ensure only allowlisted portfolio content files can be modified."""
    normalized = relative_path.replace("\\", "/").lstrip("/")
    if normalized not in ALLOWLISTED_CONTENT_FILES:
        raise PortfolioOSError(
            f"Unauthorized content path '{relative_path}'. "
            f"Allowed paths: {sorted(ALLOWLISTED_CONTENT_FILES.keys())}"
        )
    return normalized


def validate_content_payload(relative_path: str, items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Validate content items against the canonical Pydantic schema."""
    normalized = validate_allowlisted_path(relative_path)
    model_cls = ALLOWLISTED_CONTENT_FILES[normalized]
    validated = [model_cls.model_validate(item).model_dump(mode="json") for item in items]
    return validated


def write_allowlisted_content_file(
    repo_root: Path, relative_path: str, items: list[dict[str, Any]]
) -> Path:
    """Safely write validated JSON content to an allowlisted path inside repo_root."""
    normalized = validate_allowlisted_path(relative_path)
    validated_items = validate_content_payload(normalized, items)

    target_path = (repo_root / normalized).resolve()
    if not str(target_path).startswith(str(repo_root.resolve())):
        raise PortfolioOSError("Path traversal detected.")

    target_path.parent.mkdir(parents=True, exist_ok=True)
    target_path.write_text(json.dumps(validated_items, indent=2) + "\n", encoding="utf-8")
    return target_path


def load_content_file(repo_root: Path, relative_path: str) -> list[dict[str, Any]]:
    """Load and validate an existing allowlisted JSON content file."""
    normalized = validate_allowlisted_path(relative_path)
    target_path = (repo_root / normalized).resolve()
    if not target_path.exists():
        return []
    raw = json.loads(target_path.read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        raise PortfolioOSError(f"Expected JSON array in {normalized}")
    return validate_content_payload(normalized, raw)
