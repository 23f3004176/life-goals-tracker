import json
from datetime import date, timedelta
from flask import Blueprint, jsonify
from ..extensions import db, cache
from ..models import WisdomQuote, GoalTemplate, Goal, Milestone, Notification
from ..auth_utils import active_user_required, current_user, log_activity

content_bp = Blueprint("content", __name__, url_prefix="/api")


@content_bp.get("/quotes")
@cache.cached(timeout=60, key_prefix="public_wisdom_quotes")
def get_quotes():
    quotes = WisdomQuote.query.filter_by(is_active=True).order_by(WisdomQuote.id.asc()).all()
    return jsonify({"quotes": [q.to_dict() for q in quotes]})


@content_bp.get("/templates")
@cache.cached(timeout=60, key_prefix="public_goal_templates")
def get_templates():
    templates = GoalTemplate.query.order_by(GoalTemplate.featured.desc(), GoalTemplate.id.asc()).all()
    return jsonify({"templates": [t.to_dict() for t in templates]})


@content_bp.post("/templates/<int:template_id>/adopt")
@active_user_required
def adopt_template(template_id: int):
    user = current_user()
    tpl = db.session.get(GoalTemplate, template_id)
    if not tpl:
        return jsonify({"error": "Template not found."}), 404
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
        notes="Adopted from curated Sankalp Blueprints.",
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
    db.session.commit()
    cache.delete(f"analytics_user_{user.id}")
    log_activity("TEMPLATE_ADOPTED", f"Adopted blueprint: '{tpl.title}'", user, "success")
    return jsonify({"goal": goal.to_dict()}), 201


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
