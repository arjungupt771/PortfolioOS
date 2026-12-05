import json
from typing import Any

from app.integrations.llm.base import LLMTaskType
from app.integrations.llm.router import LLMRouter
from app.schemas.portfolio_content import ProjectContentItem


CONTENT_WRITER_PROMPT = """You are the PortfolioOS Content Writer Agent.
Convert verified project analysis into concise, recruiter-readable portfolio JSON.
Rules:
- Never fabricate metrics, users, or deployments.
- Avoid buzzwords; be technically accurate.
- Return valid JSON matching:
{
  "title": "string",
  "slug": "string",
  "short_description": "string",
  "full_description": "string",
  "problem": "string",
  "solution": "string",
  "features": ["string"],
  "tech_stack": ["string"]
}"""


class ContentWriterAgent:
    """Generates versioned portfolio content proposals from verified project data."""

    def __init__(self, llm_router: LLMRouter | None = None) -> None:
        self.llm_router = llm_router or LLMRouter()

    async def draft_project_content(
        self,
        title: str,
        slug: str,
        analysis_payload: dict[str, Any],
        github_url: str | None = None,
        featured: bool = False,
    ) -> ProjectContentItem:
        prompt = f"Title: {title}\nSlug: {slug}\nAnalysis:\n{json.dumps(analysis_payload, indent=2)}"
        try:
            res = await self.llm_router.generate(
                prompt=prompt,
                system_prompt=CONTENT_WRITER_PROMPT,
                task_type=LLMTaskType.CONTENT_GENERATION,
                json_mode=True,
            )
            data = json.loads(res.content)
            return ProjectContentItem.model_validate(
                {
                    **data,
                    "slug": slug,
                    "github_url": github_url,
                    "featured": featured,
                    "visibility": "public",
                    "status": "pending_review",
                }
            )
        except Exception:
            return ProjectContentItem(
                title=title,
                slug=slug,
                short_description=analysis_payload.get("problem_statement", title)[:180],
                full_description=analysis_payload.get("solution", ""),
                problem=analysis_payload.get("problem_statement", ""),
                solution=analysis_payload.get("solution", ""),
                features=analysis_payload.get("features", []),
                tech_stack=analysis_payload.get("technologies", []),
                github_url=github_url,
                featured=featured,
                visibility="public",
                status="pending_review",
            )
