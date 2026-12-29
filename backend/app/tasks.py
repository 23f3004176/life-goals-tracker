import csv
import io
import os
from datetime import date, timedelta
from celery import shared_task
from flask import current_app
from sqlalchemy import func
from .extensions import db, cache
from .models import ExportJob, Goal, User, Habit, Notification, RevokedToken, ActionToken, utcnow
from .auth_utils import log_activity
from .email_service import send_email
from .validators import sanitize_csv_cell


def execute_goals_csv_export(job_id: int) -> dict:
    """Core logic callable both by Celery worker and synchronous graceful fallback."""
    job = db.session.get(ExportJob, job_id)
    if not job:
        return {"status": "failed", "message": "Export job not found"}

    try:
        goals = Goal.query.filter_by(user_id=job.user_id).order_by(Goal.created_at.desc()).all()
        buf = io.StringIO()
        writer = csv.writer(buf)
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

        csv_text = buf.getvalue()
        job.csv_content = csv_text
        # Optional local disk mirror for single-volume Docker deployments
        try:
            exports_dir = current_app.config["EXPORTS_DIR"]
            os.makedirs(exports_dir, exist_ok=True)
            filename = f"sankalp_goals_u{job.user_id}_job{job.id}.csv"
            filepath = os.path.join(exports_dir, filename)
            with open(filepath, "w", newline="", encoding="utf-8") as csvfile:
                csvfile.write(csv_text)
            job.file_path = filepath
        except OSError:
            job.file_path = None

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
    from .auth_utils import user_today

    candidates = (
        Goal.query.filter(
            Goal.status != "completed",
            Goal.target_date.isnot(None),
            Goal.target_date != "",
        ).all()
    )
    users_by_id = {u.id: u for u in User.query.all()}
    overdue_goals = []
    for g in candidates:
        u_today = user_today(users_by_id.get(g.user_id)).isoformat()
        if g.target_date < u_today:
            overdue_goals.append((g, u_today))

    notified_users = set()
    existing_pairs = {
        (uid, key)
        for uid, key in db.session.query(Notification.user_id, Notification.dedupe_key)
        .filter(Notification.dedupe_key.like("overdue:%"))
        .all()
    }
    for g, u_today in overdue_goals:
        dedupe_key = f"overdue:{u_today}"
        if g.user_id not in notified_users and (g.user_id, dedupe_key) not in existing_pairs:
            db.session.add(
                Notification(
                    user_id=g.user_id,
                    title="Gentle Sankalp Reminder",
                    message=f"'{g.title}' has passed its target date ({g.target_date}). Renew your pledge or adjust the timeline.",
                    kind="warning",
                    dedupe_key=dedupe_key,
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


def _matches_digest_window(daily_focus_time: str, window: str | None) -> bool:
    if not window:
        return True
    label = (daily_focus_time or "").upper()
    is_evening = "PM" in label or "EVENING" in label or "NIGHT" in label
    if window == "evening":
        return is_evening
    if window == "morning":
        return not is_evening
    return True


def execute_sadhana_digest(window: str | None = None) -> dict:
    today = date.today().isoformat()
    dedupe_key = f"digest:{today}"

    normalized_window = (window or "").strip().lower() or None
    if normalized_window not in (None, "morning", "evening"):
        normalized_window = None

    users = [
        u
        for u in User.query.filter_by(status="active", role="user", digest_enabled=True).all()
        if _matches_digest_window(u.daily_focus_time, normalized_window)
    ]
    if not users:
        return {"digestsSent": 0, "emailsSent": 0, "window": normalized_window or "all"}

    # Batch counts with grouped queries to avoid N+1 per user
    habit_counts = dict(
        db.session.query(Habit.user_id, func.count(Habit.id)).group_by(Habit.user_id).all()
    )
    goal_counts = dict(
        db.session.query(Goal.user_id, func.count(Goal.id))
        .filter(Goal.status.in_(["active", "in_progress"]))
        .group_by(Goal.user_id)
        .all()
    )
    already_sent = {
        uid
        for (uid,) in db.session.query(Notification.user_id)
        .filter(Notification.dedupe_key == dedupe_key)
        .all()
    }

    count = 0
    emails_sent = 0
    pushes_sent = 0
    app_url = current_app.config.get("APP_BASE_URL", "")
    for u in users:
        if u.id in already_sent:
            continue
        habits_count = habit_counts.get(u.id, 0)
        active_goals = goal_counts.get(u.id, 0)
        if habits_count > 0 or active_goals > 0:
            msg = (
                f"You have {active_goals} active Sankalps and {habits_count} daily Sadhana rituals "
                f"waiting for your {u.daily_focus_time} window."
            )
            db.session.add(
                Notification(
                    user_id=u.id,
                    title="Suprabhat — Daily Sadhana Digest",
                    message=msg,
                    kind="wisdom",
                    dedupe_key=dedupe_key,
                )
            )
            count += 1
            res = send_email(
                u.email,
                "Suprabhat — Your Daily Sadhana Digest",
                f"<p>Namaste {u.name},</p><p>{msg}</p><p><a href='{app_url}/app/sadhana'>Open Daily Sadhana</a></p>",
                f"Namaste {u.name},\n\n{msg}\n\n{app_url}/app/sadhana",
            )
            if res.get("sent"):
                emails_sent += 1
            from .push_service import send_web_push_to_user

            pushes_sent += send_web_push_to_user(
                u.id,
                "Sankalp — Daily Sadhana",
                msg,
                "/app/sadhana",
            )

    db.session.commit()
    label = normalized_window or "daily"
    log_activity(
        "SADHANA_DIGEST",
        f"Dispatched {label} digest to {count} aspirants ({emails_sent} emails, {pushes_sent} pushes).",
        level="success",
    )
    return {
        "digestsSent": count,
        "emailsSent": emails_sent,
        "pushesSent": pushes_sent,
        "window": normalized_window or "all",
    }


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


def execute_purge_expired_tokens() -> dict:
    """Prune expired JWT blocklist rows, stale action tokens, and old CSV blobs."""
    now = utcnow()
    stale_export_cutoff = now - timedelta(days=30)

    revoked_deleted = RevokedToken.query.filter(
        RevokedToken.expires_at.isnot(None), RevokedToken.expires_at < now
    ).delete(synchronize_session=False)
    action_deleted = ActionToken.query.filter(
        (ActionToken.expires_at < now) | (ActionToken.used_at.isnot(None))
    ).delete(synchronize_session=False)
    exports_cleared = ExportJob.query.filter(
        ExportJob.created_at < stale_export_cutoff,
        ExportJob.csv_content.isnot(None),
    ).update({"csv_content": None}, synchronize_session=False)
    db.session.commit()
    summary = {
        "revokedTokensPurged": revoked_deleted,
        "actionTokensPurged": action_deleted,
        "exportBlobsCleared": exports_cleared,
    }
    log_activity("TOKEN_CLEANUP", f"Maintenance cleanup completed: {summary}", level="info")
    return summary


@shared_task(name="app.tasks.purge_expired_tokens")
def purge_expired_tokens():
    return execute_purge_expired_tokens()
