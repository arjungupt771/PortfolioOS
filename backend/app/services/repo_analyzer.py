import json
import re
from typing import Any
from pydantic import BaseModel, Field


ENTRY_POINT_CANDIDATES = {
    "main.py",
    "app.py",
    "app/main.py",
    "src/main.py",
    "src/index.ts",
    "src/index.tsx",
    "src/App.tsx",
    "index.js",
    "server.js",
    "manage.py",
}

CONFIG_CANDIDATES = {
    "pyproject.toml",
    "requirements.txt",
    "package.json",
    "Dockerfile",
    "docker-compose.yml",
    "tsconfig.json",
    ".github/workflows",
}


class DeterministicRepoSignals(BaseModel):
    """Structured deterministic signals extracted from a repository snapshot."""

    file_count: int = 0
    has_readme: bool = False
    readme_length: int = 0
    has_tests: bool = False
    has_ci: bool = False
    has_docker: bool = False
    entry_points: list[str] = Field(default_factory=list)
    config_files: list[str] = Field(default_factory=list)
    languages: list[str] = Field(default_factory=list)
    detected_dependencies: list[str] = Field(default_factory=list)
    is_fork: bool = False
    quality_score: float = 0.0
    recommendation: str = "INCLUDE"


def sanitize_untrusted_text(text: str, max_chars: int = 6000) -> str:
    """Wrap untrusted repository text so LLMs treat it strictly as data."""
    cleaned = text.replace("</untrusted_repo_data>", "[/untrusted_repo_data]")
    return f"<untrusted_repo_data>\n{cleaned[:max_chars]}\n</untrusted_repo_data>"


def parse_dependencies(
    package_json_raw: str | None = None,
    pyproject_raw: str | None = None,
    requirements_raw: str | None = None,
) -> list[str]:
    """Extract dependency names from common manifest files."""
    deps: set[str] = set()

    if package_json_raw:
        try:
            data = json.loads(package_json_raw)
            for section in ("dependencies", "devDependencies"):
                if isinstance(data.get(section), dict):
                    deps.update(data[section].keys())
        except json.JSONDecodeError:
            pass

    if requirements_raw:
        for line in requirements_raw.splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                pkg = re.split(r"[=<>!~\[]", line)[0].strip()
                if pkg:
                    deps.add(pkg)

    if pyproject_raw:
        for match in re.findall(r'"([a-zA-Z0-9_.-]+)(?:[=<>!~\[].*)?"', pyproject_raw):
            deps.add(match)

    return sorted(deps)


def score_repository(signals: DeterministicRepoSignals) -> tuple[float, str]:
    """Compute weighted project quality score (0-100) and recommendation."""
    if signals.is_fork:
        return 25.0, "EXCLUDE"

    complexity = min(100.0, len(signals.languages) * 20.0 + len(signals.detected_dependencies) * 4.0)
    completeness = (
        (35.0 if signals.entry_points else 0.0)
        + (35.0 if signals.has_tests else 0.0)
        + (30.0 if signals.has_ci else 0.0)
    )
    documentation = min(100.0, (signals.readme_length / 1500.0) * 100.0) if signals.has_readme else 0.0
    originality = 80.0 if not signals.is_fork else 10.0
    demonstrable = (50.0 if signals.has_docker else 0.0) + (50.0 if signals.entry_points else 0.0)
    relevance = 85.0 if any(
        lang.lower() in {"python", "typescript", "javascript", "go", "rust"}
        for lang in signals.languages
    ) else 55.0

    total = (
        0.25 * complexity
        + 0.20 * completeness
        + 0.15 * documentation
        + 0.15 * originality
        + 0.15 * demonstrable
        + 0.10 * relevance
    )
    rounded = round(total, 1)
    if rounded >= 70.0:
        rec = "FEATURE"
    elif rounded >= 40.0:
        rec = "INCLUDE"
    else:
        rec = "EXCLUDE"
    return rounded, rec


def analyze_snapshot_deterministically(
    snapshot: dict[str, Any], is_fork: bool = False
) -> DeterministicRepoSignals:
    """Extract deterministic signals and quality score from a RepositoryScan snapshot."""
    file_tree: list[str] = snapshot.get("file_tree", [])
    readme: str = snapshot.get("readme", "")
    languages = list((snapshot.get("languages") or {}).keys())

    entry_points = [p for p in file_tree if p in ENTRY_POINT_CANDIDATES or p.endswith("main.py")]
    config_files = [
        p for p in file_tree if p in CONFIG_CANDIDATES or p.startswith(".github/workflows/")
    ]
    has_tests = any("test" in p.lower() for p in file_tree)
    has_ci = any(p.startswith(".github/workflows/") for p in file_tree)
    has_docker = any("dockerfile" in p.lower() or "docker-compose" in p.lower() for p in file_tree)

    signals = DeterministicRepoSignals(
        file_count=len(file_tree),
        has_readme=bool(readme.strip()),
        readme_length=len(readme.strip()),
        has_tests=has_tests,
        has_ci=has_ci,
        has_docker=has_docker,
        entry_points=entry_points[:10],
        config_files=config_files[:10],
        languages=languages,
        detected_dependencies=snapshot.get("dependencies", []),
        is_fork=is_fork,
    )
    score, rec = score_repository(signals)
    signals.quality_score = score
    signals.recommendation = rec
    return signals
