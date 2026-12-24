from celery import Celery, Task
from celery.schedules import crontab


def make_celery(app) -> Celery:
    class FlaskTask(Task):
        def __call__(self, *args, **kwargs):
            with app.app_context():
                return self.run(*args, **kwargs)

    celery = Celery(app.import_name, task_cls=FlaskTask)
    celery.conf.update(
        broker_url=app.config["CELERY_BROKER_URL"],
        result_backend=app.config["CELERY_RESULT_BACKEND"],
        task_always_eager=app.config["CELERY_TASK_ALWAYS_EAGER"],
        task_serializer="json",
        accept_content=["json"],
        result_serializer="json",
        timezone="Asia/Kolkata",
        enable_utc=True,
        broker_connection_retry_on_startup=True,
        beat_schedule={
            "morning-sadhana-digest": {
                "task": "app.tasks.send_daily_sadhana_digest",
                "schedule": crontab(hour=6, minute=0),
            },
            "overdue-goal-sweep": {
                "task": "app.tasks.sweep_overdue_goals",
                "schedule": crontab(hour=8, minute=30),
            },
            "analytics-cache-refresh": {
                "task": "app.tasks.refresh_platform_analytics",
                "schedule": crontab(minute="*/30"),
            },
            "purge-expired-tokens": {
                "task": "app.tasks.purge_expired_tokens",
                "schedule": crontab(hour=3, minute=30),
            },
        },
    )
    celery.set_default()
    app.extensions["celery"] = celery
    return celery
