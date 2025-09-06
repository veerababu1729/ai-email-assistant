"""
Celery configuration and task definitions for background processing.
"""
from celery import Celery
from app.core.config import settings

# Create Celery instance
celery_app = Celery(
    "ai_email_assistant",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=[
        "app.tasks.email_tasks",
        "app.tasks.llm_tasks",
        "app.tasks.analytics_tasks"
    ]
)

# Configure Celery
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=30 * 60,  # 30 minutes
    task_soft_time_limit=25 * 60,  # 25 minutes
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=1000,
)

# Periodic tasks
celery_app.conf.beat_schedule = {
    "fetch-emails": {
        "task": "app.tasks.email_tasks.fetch_and_process_emails",
        "schedule": settings.email_polling_interval,  # seconds
    },
    "update-analytics": {
        "task": "app.tasks.analytics_tasks.update_daily_analytics",
        "schedule": 3600.0,  # 1 hour
    },
    "cleanup-old-emails": {
        "task": "app.tasks.email_tasks.cleanup_old_emails",
        "schedule": 86400.0,  # 24 hours
    },
}

# Task routing
celery_app.conf.task_routes = {
    "app.tasks.email_tasks.*": {"queue": "email_processing"},
    "app.tasks.llm_tasks.*": {"queue": "llm_processing"},
    "app.tasks.analytics_tasks.*": {"queue": "analytics"},
}
