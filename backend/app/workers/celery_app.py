from celery import Celery
from celery.schedules import crontab

from app.config import get_settings

settings = get_settings()

celery_app = Celery(
    "portfolioos",
    broker=settings.redis_url,
    backend=settings.redis_url,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    beat_schedule={
        "daily-repo-sync": {
            "task": "portfolioos.scheduled_repo_sync",
            "schedule": crontab(hour=2, minute=0),
        },
        "weekly-skill-recommendations": {
            "task": "portfolioos.weekly_skill_recommendations",
            "schedule": crontab(day_of_week="sunday", hour=3, minute=0),
        },
        "monthly-portfolio-audit": {
            "task": "portfolioos.monthly_portfolio_audit",
            "schedule": crontab(day_of_month=1, hour=4, minute=0),
        },
    },
)


@celery_app.task(name="portfolioos.scheduled_repo_sync")
def scheduled_repo_sync() -> dict[str, str]:
    """Scheduled daily repository synchronization task."""
    return {"status": "queued", "task": "scheduled_repo_sync"}


@celery_app.task(name="portfolioos.weekly_skill_recommendations")
def weekly_skill_recommendations() -> dict[str, str]:
    """Weekly skill evidence extraction task."""
    return {"status": "queued", "task": "weekly_skill_recommendations"}


@celery_app.task(name="portfolioos.monthly_portfolio_audit")
def monthly_portfolio_audit() -> dict[str, str]:
    """Monthly portfolio freshness and completeness audit."""
    return {"status": "queued", "task": "monthly_portfolio_audit"}
