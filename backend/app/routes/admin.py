import csv
import io
import json
from flask import Blueprint, request, jsonify, Response, current_app
from sqlalchemy import func
from ..extensions import db, cache, check_redis_connection
from ..models import (
    User,
    Goal,
    Habit,
    JournalEntry,
    WisdomQuote,
    GoalTemplate,
    ActivityLog,
    ExportJob,
    PURUSHARTHAS,
    GOAL_CATEGORIES,
    GOAL_PRIORITIES,
    utcnow,
)
from ..auth_utils import admin_required, current_user, log_activity
from ..tasks import (
    execute_overdue_sweep,
    execute_sadhana_digest,
    execute_platform_analytics_refresh,
    execute_purge_expired_tokens,
)
from ..validators import parse_int, sanitize_csv_cell, paginate_list

admin_bp = Blueprint("admin", __name__, url_prefix="/api/admin")


def _clear_content_cache():
    cache.delete("public_wisdom_quotes")
    cache.delete("public_goal_templates")
    cache.delete("admin_overview_stats")


@admin_bp.get("/overview")
@admin_required
def overview():
    total_users = db.session.query(func.count(User.id)).scalar() or 0
    active_users = db.session.query(func.count(User.id)).filter(User.status == "active").scalar() or 0
    admin_users = db.session.query(func.count(User.id)).filter(User.role == "admin").scalar() or 0

    total_goals = db.session.query(func.count(Goal.id)).scalar() or 0
    completed_goals = db.session.query(func.count(Goal.id)).filter(Goal.status == "completed").scalar() or 0
    flagged_goals = db.session.query(func.count(Goal.id)).filter(Goal.flagged.is_(True)).scalar() or 0
    avg_raw = db.session.query(func.avg(Goal.progress)).scalar()
    avg_completion = round(float(avg_raw)) if avg_raw is not None else 0

    pillar_distribution = {p: 0 for p in PURUSHARTHAS}
    for pillar_key, cnt in db.session.query(Goal.pillar, func.count(Goal.id)).group_by(Goal.pillar).all():
        if pillar_key in pillar_distribution:
            pillar_distribution[pillar_key] = cnt

    redis_ok, redis_msg = check_redis_connection(current_app.config["REDIS_URL"])
    return jsonify(
        {
            "metrics": {
                "totalUsers": total_users,
                "activeUsers": active_users,
                "adminUsers": admin_users,
                "totalGoals": total_goals,
                "completedGoals": completed_goals,
                "avgCompletion": avg_completion,
                "flaggedGoals": flagged_goals,
                "habitsCount": db.session.query(func.count(Habit.id)).scalar() or 0,
                "journalCount": db.session.query(func.count(JournalEntry.id)).scalar() or 0,
                "quotesCount": db.session.query(func.count(WisdomQuote.id)).scalar() or 0,
                "templatesCount": db.session.query(func.count(GoalTemplate.id)).scalar() or 0,
                "exportJobsCount": db.session.query(func.count(ExportJob.id)).scalar() or 0,
            },
            "pillarDistribution": pillar_distribution,
            "system": {
                "redis": "connected" if redis_ok else "fallback",
                "redisDetail": redis_msg,
                "celeryMode": (
                    "eager"
                    if current_app.config.get("CELERY_TASK_ALWAYS_EAGER")
                    else ("redis-broker" if redis_ok else "sync-fallback")
                ),
                "cacheType": current_app.config["CACHE_TYPE"],
                "database": current_app.config["SQLALCHEMY_DATABASE_URI"].split("://")[0],
            },
        }
    )


@admin_bp.get("/users")
@admin_required
def list_users():
    search = (request.args.get("search") or "").strip().lower()
    users = User.query.order_by(User.created_at.desc()).all()
    if search:
        users = [u for u in users if search in u.name.lower() or search in u.email.lower()]
    try:
        page_items, meta = paginate_list(users, request.args, default_per_page=25)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    return jsonify({"users": [u.to_dict(include_stats=True) for u in page_items], "pagination": meta})


@admin_bp.patch("/users/<int:user_id>")
@admin_required
def update_user(user_id: int):
    actor = current_user()
    target = db.session.get(User, user_id)
    if not target:
        return jsonify({"error": "User not found."}), 404
    data = request.get_json(silent=True) or {}

    if target.id == actor.id and data.get("status") == "suspended":
        return jsonify({"error": "You cannot suspend your own admin account."}), 400
    if target.id == actor.id and data.get("role") == "user":
        return jsonify({"error": "You cannot demote your own admin account."}), 400

    changes = []
    if data.get("role") in ("user", "admin") and data["role"] != target.role:
        target.role = data["role"]
        changes.append(f"role -> {target.role}")
    if data.get("status") in ("active", "suspended") and data["status"] != target.status:
        target.status = data["status"]
        changes.append(f"status -> {target.status}")
    db.session.commit()
    cache.delete("admin_overview_stats")
    if changes:
        log_activity(
            "ADMIN_USER_UPDATED",
            f"Updated {target.email}: {', '.join(changes)}",
            actor,
            "admin",
        )
    return jsonify({"user": target.to_dict(include_stats=True)})


@admin_bp.delete("/users/<int:user_id>")
@admin_required
def delete_user(user_id: int):
    actor = current_user()
    target = db.session.get(User, user_id)
    if not target:
        return jsonify({"error": "User not found."}), 404
    if target.id == actor.id:
        return jsonify({"error": "You cannot delete your own active admin account."}), 400
    email = target.email
    target_id = target.id
    ActivityLog.query.filter_by(user_id=target_id).update({"user_id": None})
    db.session.delete(target)
    db.session.commit()
    cache.delete(f"analytics_user_{target_id}")
    cache.delete("admin_overview_stats")
    log_activity("ADMIN_USER_DELETED", f"Removed user account: {email}", actor, "warning")
    return jsonify({"message": f"User {email} removed."})


@admin_bp.get("/goals")
@admin_required
def list_all_goals():
    search = (request.args.get("search") or "").strip().lower()
    pillar = (request.args.get("pillar") or "").strip().lower()
    flagged = request.args.get("flagged")

    query = Goal.query
    if pillar in PURUSHARTHAS:
        query = query.filter_by(pillar=pillar)
    if flagged == "true":
        query = query.filter_by(flagged=True)
    goals = query.order_by(Goal.updated_at.desc()).all()
    if search:
        goals = [
            g
            for g in goals
            if search in g.title.lower() or (g.owner and search in g.owner.email.lower())
        ]
    try:
        page_items, meta = paginate_list(goals, request.args, default_per_page=25)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    return jsonify({"goals": [g.to_dict(include_owner=True) for g in page_items], "pagination": meta})


@admin_bp.patch("/goals/<int:goal_id>/flag")
@admin_required
def toggle_goal_flag(goal_id: int):
    actor = current_user()
    goal = db.session.get(Goal, goal_id)
    if not goal:
        return jsonify({"error": "Goal not found."}), 404
    goal.flagged = not goal.flagged
    db.session.commit()
    log_activity(
        "ADMIN_GOAL_FLAGGED",
        f"{'Flagged' if goal.flagged else 'Unflagged'} goal #{goal.id} ('{goal.title}')",
        actor,
        "admin",
    )
    return jsonify({"goal": goal.to_dict(include_owner=True)})


@admin_bp.delete("/goals/<int:goal_id>")
@admin_required
def admin_delete_goal(goal_id: int):
    actor = current_user()
    goal = db.session.get(Goal, goal_id)
    if not goal:
        return jsonify({"error": "Goal not found."}), 404
    title = goal.title
    owner_id = goal.user_id
    from ..models import FocusSession, Habit

    JournalEntry.query.filter_by(goal_id=goal.id).update({"goal_id": None})
    Habit.query.filter_by(goal_id=goal.id).update({"goal_id": None})
    FocusSession.query.filter_by(goal_id=goal.id).update({"goal_id": None})
    db.session.delete(goal)
    db.session.commit()
    cache.delete(f"analytics_user_{owner_id}")
    cache.delete("admin_overview_stats")
    log_activity("ADMIN_GOAL_REMOVED", f"Removed goal '{title}'", actor, "warning")
    return jsonify({"message": "Goal removed."})


@admin_bp.get("/quotes")
@admin_required
def admin_list_quotes():
    quotes = WisdomQuote.query.order_by(WisdomQuote.id.desc()).all()
    return jsonify({"quotes": [q.to_dict() for q in quotes]})


@admin_bp.post("/quotes")
@admin_required
def admin_create_quote():
    actor = current_user()
    data = request.get_json(silent=True) or {}
    if not (data.get("sanskrit") or "").strip() or not (data.get("meaning") or "").strip():
        return jsonify({"error": "Sanskrit verse and English meaning are required."}), 400
    quote = WisdomQuote(
        sanskrit=data["sanskrit"].strip(),
        transliteration=(data.get("transliteration") or "").strip(),
        meaning=data["meaning"].strip(),
        source=(data.get("source") or "Subhashita").strip()[:120],
        pillar=data.get("pillar", "dharma") if data.get("pillar") in PURUSHARTHAS else "dharma",
        is_active=True,
    )
    db.session.add(quote)
    db.session.commit()
    _clear_content_cache()
    log_activity("QUOTE_ADDED", f"Added Subhashita from {quote.source}", actor, "admin")
    return jsonify({"quote": quote.to_dict()}), 201


@admin_bp.delete("/quotes/<int:quote_id>")
@admin_required
def admin_delete_quote(quote_id: int):
    actor = current_user()
    q = db.session.get(WisdomQuote, quote_id)
    if not q:
        return jsonify({"error": "Quote not found."}), 404
    db.session.delete(q)
    db.session.commit()
    _clear_content_cache()
    log_activity("QUOTE_DELETED", f"Removed quote #{quote_id}", actor, "warning")
    return jsonify({"message": "Quote deleted."})


@admin_bp.get("/templates")
@admin_required
def admin_list_templates():
    templates = GoalTemplate.query.order_by(GoalTemplate.id.desc()).all()
    return jsonify({"templates": [t.to_dict() for t in templates]})


@admin_bp.post("/templates")
@admin_required
def admin_create_template():
    actor = current_user()
    data = request.get_json(silent=True) or {}
    title = (data.get("title") or "").strip()
    if not title:
        return jsonify({"error": "Template title is required."}), 400
    milestones = data.get("milestones") or []
    if isinstance(milestones, str):
        milestones = [m.strip() for m in milestones.splitlines() if m.strip()]
    elif not isinstance(milestones, list):
        return jsonify({"error": "Milestones must be a list or newline-separated text."}), 400

    try:
        duration_days = parse_int(data.get("durationDays"), 90, min_val=7, max_val=3650)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    category = (data.get("category") or "personal").strip().lower()
    if category not in GOAL_CATEGORIES:
        category = "personal"
    priority = (data.get("priority") or "medium").strip().lower()
    if priority not in GOAL_PRIORITIES:
        priority = "medium"

    tpl = GoalTemplate(
        title=title[:200],
        subtitle=(data.get("subtitle") or "").strip()[:240],
        description=(data.get("description") or "").strip(),
        intention=(data.get("intention") or "").strip(),
        pillar=data.get("pillar", "dharma") if data.get("pillar") in PURUSHARTHAS else "dharma",
        category=category,
        priority=priority,
        duration_days=duration_days,
        milestones_json=json.dumps(milestones),
        featured=True,
    )
    db.session.add(tpl)
    db.session.commit()
    _clear_content_cache()
    log_activity("TEMPLATE_CREATED", f"Created blueprint '{tpl.title}'", actor, "admin")
    return jsonify({"template": tpl.to_dict()}), 201


@admin_bp.delete("/templates/<int:template_id>")
@admin_required
def admin_delete_template(template_id: int):
    actor = current_user()
    tpl = db.session.get(GoalTemplate, template_id)
    if not tpl:
        return jsonify({"error": "Template not found."}), 404
    db.session.delete(tpl)
    db.session.commit()
    _clear_content_cache()
    log_activity("TEMPLATE_DELETED", f"Removed blueprint #{template_id}", actor, "warning")
    return jsonify({"message": "Template deleted."})


@admin_bp.get("/logs")
@admin_required
def list_logs():
    level = (request.args.get("level") or "").strip().lower()
    query = ActivityLog.query
    if level in ("info", "success", "warning", "admin"):
        query = query.filter_by(level=level)
    try:
        logs_all = query.order_by(ActivityLog.created_at.desc()).limit(500).all()
        page_items, meta = paginate_list(logs_all, request.args, default_per_page=50)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    return jsonify({"logs": [l.to_dict() for l in page_items], "pagination": meta})


@admin_bp.post("/jobs/run/<string:job_name>")
def trigger_job(job_name: str):
    import hmac
    from flask_jwt_extended import verify_jwt_in_request

    expected_secret = current_app.config.get("CRON_JOB_SECRET") or ""
    provided_secret = (request.headers.get("X-Cron-Secret") or "").strip()
    cron_authed = bool(
        expected_secret
        and provided_secret
        and hmac.compare_digest(expected_secret, provided_secret)
    )

    actor = None
    if not cron_authed:
        verify_jwt_in_request()
        actor = current_user()
        if not actor:
            return jsonify({"error": "Authentication required."}), 401
        if actor.status != "active":
            return jsonify({"error": "Account is suspended."}), 403
        if not actor.is_admin:
            return jsonify({"error": "Admin privileges required."}), 403

    if job_name == "overdue_sweep":
        res = execute_overdue_sweep()
    elif job_name == "sadhana_digest":
        res = execute_sadhana_digest(window=request.args.get("window"))
    elif job_name == "analytics_refresh":
        res = execute_platform_analytics_refresh()
    elif job_name == "purge_expired_tokens":
        res = execute_purge_expired_tokens()
    else:
        return jsonify({"error": "Unknown background job."}), 400

    source_label = "cron" if cron_authed else "admin"
    log_activity("ADMIN_JOB_TRIGGERED", f"Ran job '{job_name}' ({source_label}) -> {res}", actor, "admin")
    return jsonify({"job": job_name, "result": res, "executedAt": utcnow().isoformat()})


@admin_bp.get("/export/platform-csv")
@admin_required
def export_platform_csv():
    goals = Goal.query.order_by(Goal.created_at.desc()).all()
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["ID", "Owner", "Title", "Pillar", "Category", "Priority", "Status", "Progress", "Flagged"])
    for g in goals:
        writer.writerow(
            [
                g.id,
                sanitize_csv_cell(g.owner.email if g.owner else ""),
                sanitize_csv_cell(g.title),
                g.pillar,
                g.category,
                g.priority,
                g.status,
                g.progress,
                g.flagged,
            ]
        )
    return Response(
        buf.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=sankalp_platform_goals.csv"},
    )


@admin_bp.get("/cohorts")
@admin_required
def founder_cohorts():
    """Founder retention, adoption, push opt-in, and referral funnel metrics."""
    from datetime import timedelta, timezone
    from ..models import FunnelEvent, PushSubscription

    def _to_utc(dt):
        if not dt:
            return None
        return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt

    now = utcnow()
    users = User.query.all()
    total = len(users)
    d1_active = sum(1 for u in users if _to_utc(u.last_login_at) and _to_utc(u.last_login_at) >= now - timedelta(days=1))
    d7_active = sum(1 for u in users if _to_utc(u.last_login_at) and _to_utc(u.last_login_at) >= now - timedelta(days=7))
    d30_active = sum(1 for u in users if _to_utc(u.last_login_at) and _to_utc(u.last_login_at) >= now - timedelta(days=30))
    referred_count = sum(1 for u in users if u.referred_by_id is not None)
    push_users = db.session.query(func.count(func.distinct(PushSubscription.user_id))).scalar() or 0
    top_bps = (
        GoalTemplate.query.order_by(GoalTemplate.adopt_count.desc())
        .limit(5)
        .all()
    )
    funnel_rows = (
        db.session.query(FunnelEvent.event_name, func.count(FunnelEvent.id))
        .group_by(FunnelEvent.event_name)
        .all()
    )
    funnel_events = {name: int(cnt) for name, cnt in funnel_rows}
    return jsonify(
        {
            "totalUsers": total,
            "active1d": d1_active,
            "active7d": d7_active,
            "active30d": d30_active,
            "retention7dPct": round((d7_active / total) * 100) if total else 0,
            "retention30dPct": round((d30_active / total) * 100) if total else 0,
            "referredSignups": referred_count,
            "pushOptInUsers": push_users,
            "pushOptInPct": round((push_users / total) * 100) if total else 0,
            "topBlueprints": [
                {"slug": b.slug, "title": b.title, "pillar": b.pillar, "adoptCount": int(b.adopt_count or 0)}
                for b in top_bps
            ],
            "funnelEvents": funnel_events,
        }
    )


@admin_bp.get("/moderation")
@admin_required
def list_moderation_reports():
    from ..models import BlueprintReport

    reports = BlueprintReport.query.order_by(BlueprintReport.created_at.desc()).limit(100).all()
    return jsonify({"reports": [r.to_dict() for r in reports]})


@admin_bp.patch("/moderation/<int:report_id>")
@admin_required
def resolve_moderation_report(report_id: int):
    from ..models import BlueprintReport

    rep = db.session.get(BlueprintReport, report_id)
    if not rep:
        return jsonify({"error": "Report not found."}), 404
    data = request.get_json(silent=True) or {}
    action = (data.get("action") or "dismiss").strip().lower()
    if action == "unpublish" and rep.template:
        rep.template.is_public = False
        rep.status = "resolved"
        cache.delete("public_goal_templates")
    elif action == "resolve":
        rep.status = "resolved"
    else:
        rep.status = "dismissed"
    db.session.commit()
    log_activity("MODERATION_ACTION", f"Report #{rep.id} -> {rep.status} ({action})", current_user(), "admin")
    return jsonify({"report": rep.to_dict()})

