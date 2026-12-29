import json
import re
import secrets
from datetime import date, timedelta
from flask import Blueprint, jsonify, request
from ..extensions import db, cache, limiter
from ..models import WisdomQuote, GoalTemplate, Goal, Milestone, Notification, PURUSHARTHAS, GOAL_CATEGORIES, GOAL_PRIORITIES
from ..auth_utils import active_user_required, current_user, log_activity
from ..validators import parse_int

content_bp = Blueprint("content", __name__, url_prefix="/api")


def _slugify(title: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", (title or "blueprint").lower()).strip("-")[:54] or "blueprint"
    return f"{base}-{secrets.token_hex(3)}"


def _adopt_template_obj(tpl: GoalTemplate, user):
    target = (date.today() + timedelta(days=tpl.duration_days or 90)).isoformat()
    goal = Goal(
        user_id=user.id,
        title=tpl.title,
        description=tpl.description,
        intention=tpl.intention,
        pillar=tpl.pillar,
        category=tpl.category,
        priority=tpl.priority,
        status="active",
        progress=0,
        target_date=target,
        tags=f"blueprint,{tpl.pillar},{tpl.category}",
        notes=f"Adopted from blueprint by {tpl.author_name or 'Sankalp Curated'}.",
    )
    db.session.add(goal)
    db.session.flush()
    try:
        ms_list = json.loads(tpl.milestones_json or "[]")
    except Exception:
        ms_list = []
    for idx, m_title in enumerate(ms_list):
        if str(m_title).strip():
            db.session.add(
                Milestone(goal_id=goal.id, title=str(m_title).strip()[:220], completed=False, position=idx)
            )
    tpl.adopt_count = int(tpl.adopt_count or 0) + 1
    db.session.commit()
    cache.delete("public_goal_templates")
    cache.delete(f"analytics_user_{user.id}")
    log_activity("TEMPLATE_ADOPTED", f"Adopted blueprint: '{tpl.title}'", user, "success")
    return goal


@content_bp.get("/quotes")
@cache.cached(timeout=60, key_prefix="public_wisdom_quotes")
def get_quotes():
    quotes = WisdomQuote.query.filter_by(is_active=True).order_by(WisdomQuote.id.asc()).all()
    return jsonify({"quotes": [q.to_dict() for q in quotes]})


@content_bp.get("/templates")
@cache.cached(timeout=60, key_prefix="public_goal_templates")
def get_templates():
    templates = (
        GoalTemplate.query.filter(GoalTemplate.is_public.is_(True))
        .order_by(GoalTemplate.featured.desc(), GoalTemplate.adopt_count.desc(), GoalTemplate.id.asc())
        .all()
    )
    return jsonify({"templates": [t.to_dict() for t in templates]})


@content_bp.post("/templates/<int:template_id>/adopt")
@active_user_required
def adopt_template(template_id: int):
    user = current_user()
    tpl = db.session.get(GoalTemplate, template_id)
    if not tpl:
        return jsonify({"error": "Template not found."}), 404
    goal = _adopt_template_obj(tpl, user)
    return jsonify({"goal": goal.to_dict()}), 201


@content_bp.get("/blueprints/<string:slug>")
def get_public_blueprint(slug: str):
    tpl = GoalTemplate.query.filter_by(slug=slug, is_public=True).first()
    if not tpl:
        return jsonify({"error": "Public blueprint not found."}), 404
    return jsonify({"blueprint": tpl.to_dict()})


@content_bp.post("/blueprints")
@active_user_required
@limiter.limit("10 per minute")
def publish_blueprint():
    user = current_user()
    data = request.get_json(silent=True) or {}
    title = (data.get("title") or "").strip()[:200]
    if len(title) < 3:
        return jsonify({"error": "Blueprint title must be at least 3 characters."}), 400
    pillar = (data.get("pillar") or "dharma").strip().lower()
    if pillar not in PURUSHARTHAS:
        pillar = "dharma"
    category = (data.get("category") or "personal").strip().lower()
    if category not in GOAL_CATEGORIES:
        category = "personal"
    priority = (data.get("priority") or "medium").strip().lower()
    if priority not in GOAL_PRIORITIES:
        priority = "medium"
    try:
        duration_days = parse_int(data.get("durationDays"), 90, min_val=7, max_val=365)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    raw_ms = data.get("milestones") or []
    if isinstance(raw_ms, str):
        milestones = [line.strip()[:220] for line in raw_ms.splitlines() if line.strip()][:12]
    else:
        milestones = [str(m).strip()[:220] for m in raw_ms if str(m).strip()][:12]

    tpl = GoalTemplate(
        slug=_slugify(title),
        title=title,
        subtitle=(data.get("subtitle") or "").strip()[:240],
        description=(data.get("description") or "").strip()[:800],
        intention=(data.get("intention") or "").strip()[:400],
        pillar=pillar,
        category=category,
        priority=priority,
        duration_days=duration_days,
        milestones_json=json.dumps(milestones),
        featured=False,
        author_id=user.id,
        author_name=user.name or "Aspirant",
        is_public=True,
        adopt_count=0,
    )
    db.session.add(tpl)
    db.session.commit()
    cache.delete("public_goal_templates")
    log_activity("BLUEPRINT_PUBLISHED", f"Published public blueprint '{title}'", user, "success")
    return jsonify({"blueprint": tpl.to_dict()}), 201


@content_bp.post("/blueprints/<string:slug>/adopt")
@active_user_required
def adopt_public_blueprint(slug: str):
    user = current_user()
    tpl = GoalTemplate.query.filter_by(slug=slug, is_public=True).first()
    if not tpl:
        return jsonify({"error": "Public blueprint not found."}), 404
    goal = _adopt_template_obj(tpl, user)
    return jsonify({"goal": goal.to_dict(), "blueprint": tpl.to_dict()}), 201


@content_bp.delete("/blueprints/<int:blueprint_id>")
@active_user_required
def delete_blueprint(blueprint_id: int):
    user = current_user()
    tpl = db.session.get(GoalTemplate, blueprint_id)
    if not tpl:
        return jsonify({"error": "Blueprint not found."}), 404
    if tpl.author_id != user.id and not user.is_admin:
        return jsonify({"error": "Only the author or an admin can delete this blueprint."}), 403
    db.session.delete(tpl)
    db.session.commit()
    cache.delete("public_goal_templates")
    return jsonify({"message": "Blueprint deleted."})


@content_bp.get("/notifications")
@active_user_required
def get_notifications():
    user = current_user()
    items = (
        Notification.query.filter_by(user_id=user.id)
        .order_by(Notification.created_at.desc())
        .limit(20)
        .all()
    )
    unread = sum(1 for n in items if not n.read)
    return jsonify({"notifications": [n.to_dict() for n in items], "unreadCount": unread})


@content_bp.post("/notifications/read-all")
@active_user_required
def mark_all_read():
    user = current_user()
    Notification.query.filter_by(user_id=user.id, read=False).update({"read": True})
    db.session.commit()
    return jsonify({"message": "All notifications marked as read."})


@content_bp.get("/public/goals/<string:share_token>")
def get_public_shared_goal(share_token: str):
    token = (share_token or "").strip()
    if not token or len(token) < 16:
        return jsonify({"error": "Shared Sankalp not found."}), 404
    goal = Goal.query.filter_by(share_token=token).first()
    if not goal:
        return jsonify({"error": "Shared Sankalp not found or link was revoked."}), 404
    return jsonify({"goal": goal.to_public_dict()})


@content_bp.get("/public/users/<int:user_id>")
def get_public_profile(user_id: int):
    """Privacy-safe creator showcase: rank, streak, focus minutes, and published blueprints only."""
    from ..models import FocusSession, Habit, JournalEntry, User
    from ..auth_utils import user_today
    from .analytics import _compute_tapasya

    user = db.session.get(User, user_id)
    if not user or user.status != "active":
        return jsonify({"error": "Aspirant profile not found."}), 404

    today = user_today(user)
    habits = Habit.query.filter_by(user_id=user.id).all()
    habit_dates = [(h, h.completed_dates()) for h in habits]
    best_streak = max((h.calculate_streak(dates, today=today) for h, dates in habit_dates), default=0)
    total_checkins = sum(len(dates) for _h, dates in habit_dates)
    goals = Goal.query.filter_by(user_id=user.id).all()
    focus_sessions = FocusSession.query.filter_by(user_id=user.id).all()
    xp = (
        sum(1 for g in goals if g.status == "completed") * 100
        + sum(sum(1 for m in g.milestones if m.completed) for g in goals) * 25
        + total_checkins * 10
        + JournalEntry.query.filter_by(user_id=user.id).count() * 20
        + len(focus_sessions) * 15
        + best_streak * 5
    )
    rank = _compute_tapasya(xp)
    blueprints = (
        GoalTemplate.query.filter_by(author_id=user.id, is_public=True)
        .order_by(GoalTemplate.adopt_count.desc())
        .all()
    )
    return jsonify(
        {
            "profile": {
                "id": user.id,
                "name": user.name,
                "title": user.title,
                "motto": user.motto,
                "rankLevel": rank["level"],
                "rankTitle": rank["title"],
                "xp": xp,
                "bestStreak": best_streak,
                "totalFocusMinutes": sum(s.duration_minutes for s in focus_sessions),
                "completedGoals": sum(1 for g in goals if g.status == "completed"),
                "blueprints": [b.to_dict() for b in blueprints],
            }
        }
    )

