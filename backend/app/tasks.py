import csv
import os
from datetime import date
from celery import shared_task
from flask import current_app
from .extensions import db, cache
from .models import ExportJob, Goal, User, Habit, Notification, utcnow
from .auth_utils import log_activity
from .validators import sanitize_csv_cell


def execute_goals_csv_export(job_id: int) -> dict:
    """Core logic callable both by Celery worker and synchronous graceful fallback."""
    job = db.session.get(ExportJob, job_id)
    if not job:
        return {"status": "failed", "message": "Export job not found"}

    try:
        goals = Goal.query.filter_by(user_id=job.user_id).order_by(Goal.created_at.desc()).all()
        exports_dir = current_app.config["EXPORTS_DIR"]
        os.makedirs(exports_dir, exist_ok=True)
        filename = f"sankalp_goals_u{job.user_id}_job{job.id}.csv"
        filepath = os.path.join(exports_dir, filename)

        with open(filepath, "w", newline="", encoding="utf-8") as csvfile:
            writer = csv.writer(csvfile)
            writer.writerow(
                [
                    "ID",
                    "Title",
                    "Pillar (Purushartha)",
                    "Category",
                    "Priority",
                    "Status",
                    "Progress %",
                    "Target Date",
                    "Milestones Done",
                    "Milestones Total",
                    "Tags",
                    "Intention",
                    "Description",
                ]
            )
            for g in goals:
                done = sum(1 for m in g.milestones if m.completed)
                writer.writerow(
                    [
                        g.id,
                        sanitize_csv_cell(g.title),
                        g.pillar,
                        g.category,
                        g.priority,
                        g.status,
                        g.progress,
                        g.target_date or "",
                        done,
                        len(g.milestones),
                        sanitize_csv_cell(g.tags),
                        sanitize_csv_cell(g.intention),
                        sanitize_csv_cell(g.description),
                    ]
                )

        job.file_path = filepath
        job.rows_count = len(goals)
        job.status = "completed"
        job.completed_at = utcnow()
        job.message = f"Exported {len(goals)} Sankalp goals successfully."
        db.session.add(
            Notification(
                user_id=job.user_id,
                title="Sankalp CSV Export Ready",
                message=f"Your background export containing {len(goals)} goals is ready to download.",
                kind="success",
            )
        )
        db.session.commit()
        user = db.session.get(User, job.user_id)
        log_activity("EXPORT_COMPLETED", f"CSV export job #{job.id} ({len(goals)} goals)", user, "success")
        return {"status": "completed", "rows": len(goals), "jobId": job.id}
    except Exception as exc:
        db.session.rollback()
        job = db.session.get(ExportJob, job_id)
        if job:
            job.status = "failed"
            job.message = str(exc)
            db.session.commit()
        return {"status": "failed", "message": str(exc)}


@shared_task(name="app.tasks.generate_goals_csv_export")
def generate_goals_csv_export(job_id: int):
    return execute_goals_csv_export(job_id)


def execute_overdue_sweep() -> dict:
    today = date.today().isoformat()
    overdue_goals = (
        Goal.query.filter(
            Goal.status != "completed",
            Goal.target_date.isnot(None),
            Goal.target_date != "",
            Goal.target_date < today,
        ).all()
    )
    notified_users = set()
    for g in overdue_goals:
        if g.user_id not in notified_users:
            db.session.add(
                Notification(
                    user_id=g.user_id,
                    title="Gentle Sankalp Reminder",
                    message=f"'{g.title}' has passed its target date ({g.target_date}). Renew your pledge or adjust the timeline.",
                    kind="warning",
                )
            )
            notified_users.add(g.user_id)
    db.session.commit()
    log_activity(
        "OVERDUE_SWEEP",
        f"Checked overdue goals: {len(overdue_goals)} found, {len(notified_users)} users notified.",
        level="info",
    )
    return {"overdueCount": len(overdue_goals), "usersNotified": len(notified_users)}


@shared_task(name="app.tasks.sweep_overdue_goals")
def sweep_overdue_goals():
    return execute_overdue_sweep()


def execute_sadhana_digest() -> dict:
    users = User.query.filter_by(status="active", role="user").all()
    count = 0
    for u in users:
        habits_count = Habit.query.filter_by(user_id=u.id).count()
        active_goals = Goal.query.filter(
            Goal.user_id == u.id, Goal.status.in_(["active", "in_progress"])
        ).count()
        if habits_count > 0 or active_goals > 0:
            db.session.add(
                Notification(
                    user_id=u.id,
                    title="Suprabhat — Daily Sadhana Digest",
                    message=f"You have {active_goals} active Sankalps and {habits_count} daily Sadhana rituals waiting today.",
                    kind="wisdom",
                )
            )
            count += 1
    db.session.commit()
    log_activity("SADHANA_DIGEST", f"Dispatched morning digest to {count} aspirants.", level="success")
    return {"digestsSent": count}


@shared_task(name="app.tasks.send_daily_sadhana_digest")
def send_daily_sadhana_digest():
    return execute_sadhana_digest()


def execute_platform_analytics_refresh() -> dict:
    summary = {
        "totalUsers": User.query.count(),
        "totalGoals": Goal.query.count(),
        "completedGoals": Goal.query.filter_by(status="completed").count(),
        "refreshedAt": utcnow().isoformat(),
    }
    cache.set("platform_analytics_snapshot", summary, timeout=1800)
    log_activity("ANALYTICS_REFRESH", "Platform analytics cache snapshot refreshed.", level="info")
    return summary


@shared_task(name="app.tasks.refresh_platform_analytics")
def refresh_platform_analytics():
    return execute_platform_analytics_refresh()
