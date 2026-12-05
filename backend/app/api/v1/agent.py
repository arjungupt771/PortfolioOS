import uuid
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.orchestrator import UserIntent, build_portfolio_graph, classify_user_intent
from app.database.connection import get_db
from app.database.models.project import Project
from app.database.models.workflow import AgentEvent, AgentRun, ContentVersion
from app.services.profile_service import ProfileService
from app.services.user_service import get_or_create_default_user

router = APIRouter(tags=["agent"])


class StartRunRequest(BaseModel):
    workflow_type: str = "portfolio_sync"


class ChatRequest(BaseModel):
    message: str


@router.post("/agent/run")
async def start_agent_run(payload: StartRunRequest, db: AsyncSession = Depends(get_db)):
    user = await get_or_create_default_user(db)
    run = AgentRun(
        user_id=user.id,
        workflow_type=payload.workflow_type,
        status="awaiting_approval",
    )
    db.add(run)
    await db.flush()

    graph = build_portfolio_graph()
    config = {"configurable": {"thread_id": str(run.id)}}
    state = graph.invoke(
        {"trigger_type": payload.workflow_type, "user_id": str(user.id)},
        config=config,
    )

    db.add(
        AgentEvent(
            agent_run_id=run.id,
            event_type="graph_paused_for_approval",
            payload={"execution_status": state.get("execution_status")},
        )
    )
    await db.commit()
    await db.refresh(run)
    return {"id": str(run.id), "workflow_type": run.workflow_type, "status": run.status}


@router.get("/agent/runs")
async def list_agent_runs(db: AsyncSession = Depends(get_db)):
    stmt = select(AgentRun).order_by(AgentRun.started_at.desc()).limit(50)
    runs = list((await db.execute(stmt)).scalars().all())
    return [
        {
            "id": str(r.id),
            "workflow_type": r.workflow_type,
            "status": r.status,
            "started_at": r.started_at,
            "completed_at": r.completed_at,
        }
        for r in runs
    ]


@router.get("/agent/runs/{run_id}")
async def get_agent_run(run_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    run = (await db.execute(select(AgentRun).where(AgentRun.id == run_id))).scalar_one_or_none()
    if not run:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Agent run not found")
    events = list(
        (
            await db.execute(
                select(AgentEvent)
                .where(AgentEvent.agent_run_id == run.id)
                .order_by(AgentEvent.created_at.asc())
            )
        )
        .scalars()
        .all()
    )
    return {
        "id": str(run.id),
        "workflow_type": run.workflow_type,
        "status": run.status,
        "started_at": run.started_at,
        "completed_at": run.completed_at,
        "events": [
            {"id": str(e.id), "event_type": e.event_type, "payload": e.payload, "created_at": e.created_at}
            for e in events
        ],
    }


@router.post("/agent/chat")
async def chat_with_agent(payload: ChatRequest, db: AsyncSession = Depends(get_db)):
    user = await get_or_create_default_user(db)
    intent, reply = await classify_user_intent(payload.message)

    action_result: dict = {}
    if intent == UserIntent.RECOMMEND_SKILLS:
        created = await ProfileService(db).recommend_skills_from_projects(user.id)
        action_result = {"recommended_skills": [s.name for s in created]}
    elif intent == UserIntent.AUDIT_PORTFOLIO:
        projects = list((await db.execute(select(Project))).scalars().all())
        pending_updates = list(
            (
                await db.execute(
                    select(ContentVersion).where(ContentVersion.status == "pending_review")
                )
            )
            .scalars()
            .all()
        )
        action_result = {
            "total_projects": len(projects),
            "featured_projects": sum(1 for p in projects if p.featured),
            "pending_approvals": len(pending_updates),
        }

    run = AgentRun(
        user_id=user.id,
        workflow_type=f"chat:{intent}",
        status="completed",
        completed_at=datetime.now(timezone.utc),
    )
    db.add(run)
    await db.commit()

    return {
        "intent": intent,
        "reply": reply,
        "data": action_result,
    }
