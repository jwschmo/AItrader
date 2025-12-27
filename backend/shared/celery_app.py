"""
Celery application configuration for HedgeFundFlow.
"""
from celery import Celery
from celery.schedules import crontab

from shared.config import settings

# Create Celery app
celery_app = Celery(
    "hedgefundflow",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
    include=[
        "services.data-ingestion.tasks",
        "services.macro-engine.tasks",
        "services.rrg-service.tasks",
        "services.volsurface-service.tasks",
    ],
)

# Celery configuration
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=3600,  # 1 hour max
    task_soft_time_limit=3300,  # 55 minutes soft limit
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=100,
)

# Scheduled tasks (Celery Beat)
celery_app.conf.beat_schedule = {
    # Fetch VIX complex data every 15 minutes during market hours
    "fetch-vix-complex-15min": {
        "task": "services.data-ingestion.tasks.fetch_vix_complex_task",
        "schedule": crontab(minute="*/15", hour="9-16", day_of_week="mon-fri"),
    },
    # Fetch daily prices after market close (5:30 PM ET)
    "fetch-daily-prices": {
        "task": "services.data-ingestion.tasks.fetch_daily_prices_task",
        "schedule": crontab(minute=30, hour=17, day_of_week="mon-fri"),
    },
    # Classify volatility regime every 30 minutes
    "classify-regime-30min": {
        "task": "services.macro-engine.tasks.classify_regime_task",
        "schedule": crontab(minute="*/30"),
    },
    # Calculate RRG daily after prices are fetched (6:00 PM ET)
    "calculate-rrg-daily": {
        "task": "services.rrg-service.tasks.calculate_rrg_task",
        "schedule": crontab(minute=0, hour=18, day_of_week="mon-fri"),
    },
    # Calculate IV Rank daily after market close (6:30 PM ET)
    "calculate-iv-rank-daily": {
        "task": "services.volsurface-service.tasks.calculate_iv_rank_task",
        "schedule": crontab(minute=30, hour=18, day_of_week="mon-fri"),
    },
    # Weekly backfill on Sunday at 2 AM
    "weekly-backfill": {
        "task": "services.data-ingestion.tasks.backfill_historical_data_task",
        "schedule": crontab(minute=0, hour=2, day_of_week="sun"),
    },
}

# Task routes
celery_app.conf.task_routes = {
    "services.data-ingestion.tasks.*": {"queue": "data-ingestion"},
    "services.macro-engine.tasks.*": {"queue": "macro-engine"},
    "services.rrg-service.tasks.*": {"queue": "rrg-service"},
    "services.volsurface-service.tasks.*": {"queue": "volsurface-service"},
}

if __name__ == "__main__":
    celery_app.start()
