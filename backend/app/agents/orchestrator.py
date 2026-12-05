import json
from enum import StrEnum
from typing import Any

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph

from app.agents.state import PortfolioState
from app.integrations.llm.base import LLMTaskType
from app.integrations.llm.router import LLMRouter


class UserIntent(StrEnum):
    """Supported conversational commands in PortfolioOS."""

    SYNC_REPOS = "sync_repos"
    ANALYZE_PROJECTS = "analyze_projects"
    RECOMMEND_SKILLS = "recommend_skills"
    AUDIT_PORTFOLIO = "audit_portfolio"
    PUBLISH_UPDATES = "publish_updates"
    GENERAL_HELP = "general_help"


INTENT_PROMPT = """Classify the user's PortfolioOS command into exactly one intent:
- sync_repos
- analyze_projects
- recommend_skills
- audit_portfolio
- publish_updates
- general_help
Return JSON: {"intent": "<intent>", "reply": "<concise 1-sentence acknowledgment>"}"""


async def classify_user_intent(
    message: str, llm_router: LLMRouter | None = None
) -> tuple[UserIntent, str]:
    """Classify natural-language commands using Groq fast triage with deterministic fallback."""
    router = llm_router or LLMRouter()
    try:
        res = await router.generate(
            prompt=message,
            system_prompt=INTENT_PROMPT,
            task_type=LLMTaskType.FAST_TRIAGE,
            json_mode=True,
        )
        data = json.loads(res.content)
        intent = UserIntent(data.get("intent", UserIntent.GENERAL_HELP))
        reply = data.get("reply", "On it.")
        return intent, reply
    except Exception:
        lowered = message.lower()
        if "skill" in lowered:
            return UserIntent.RECOMMEND_SKILLS, "I will scan your analyzed projects for skill recommendations."
        if "audit" in lowered:
            return UserIntent.AUDIT_PORTFOLIO, "Running a portfolio quality and completeness audit."
        if "publish" in lowered or "deploy" in lowered:
            return UserIntent.PUBLISH_UPDATES, "Checking approved updates ready to publish."
        if "sync" in lowered or "github" in lowered:
            return UserIntent.SYNC_REPOS, "Triggering GitHub repository synchronization."
        if "project" in lowered or "analyze" in lowered:
            return UserIntent.ANALYZE_PROJECTS, "Reviewing repositories for project analysis."
        return (
            UserIntent.GENERAL_HELP,
            "You can ask me to sync GitHub repos, analyze projects, recommend skills, audit your portfolio, or publish approved updates.",
        )


def _node_discover(state: PortfolioState) -> dict[str, Any]:
    return {"execution_status": "discovered"}


def _node_analyze(state: PortfolioState) -> dict[str, Any]:
    return {"execution_status": "analyzed"}


def _node_propose_content(state: PortfolioState) -> dict[str, Any]:
    return {"pending_approval": True, "execution_status": "awaiting_approval"}


def _node_execute_update(state: PortfolioState) -> dict[str, Any]:
    if not state.get("approved", False):
        return {"execution_status": "rejected"}
    return {"execution_status": "executed"}


def build_portfolio_graph():
    """Build the stateful LangGraph orchestration graph with human-approval interruption."""
    builder = StateGraph(PortfolioState)
    builder.add_node("discover", _node_discover)
    builder.add_node("analyze", _node_analyze)
    builder.add_node("propose_content", _node_propose_content)
    builder.add_node("execute_update", _node_execute_update)

    builder.add_edge(START, "discover")
    builder.add_edge("discover", "analyze")
    builder.add_edge("analyze", "propose_content")
    builder.add_edge("propose_content", "execute_update")
    builder.add_edge("execute_update", END)

    return builder.compile(
        checkpointer=MemorySaver(),
        interrupt_before=["execute_update"],
    )
