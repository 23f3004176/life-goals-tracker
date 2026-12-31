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
def get_templates():
    pillar = (request.args.get("pillar") or "").strip().lower()
    category = (request.args.get("category") or "").strip().lower()
    search = (request.args.get("search") or "").strip().lower()
    sort = (request.args.get("sort") or "trending").strip().lower()

    if not pillar and not category and not search and sort == "trending":
        cached = cache.get("public_goal_templates")
        if cached is not None:
            return jsonify({"templates": cached})

    q = GoalTemplate.query.filter(GoalTemplate.is_public.is_(True))
    if pillar in PURUSHARTHAS:
        q = q.filter(GoalTemplate.pillar == pillar)
    if category in GOAL_CATEGORIES:
        q = q.filter(GoalTemplate.category == category)
    if sort == "newest":
        q = q.order_by(GoalTemplate.created_at.desc(), GoalTemplate.id.desc())
    else:
        q = q.order_by(GoalTemplate.featured.desc(), GoalTemplate.adopt_count.desc(), GoalTemplate.id.asc())
    templates = q.all()
    if search:
        templates = [
            t
            for t in templates
            if search in (t.title or "").lower()
            or search in (t.description or "").lower()
            or search in (t.author_name or "").lower()
            or search in (t.category or "").lower()
        ]
    serialized = [t.to_dict() for t in templates]
    if not pillar and not category and not search and sort == "trending":
        cache.set("public_goal_templates", serialized, timeout=60)
    return jsonify({"templates": serialized})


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

    from ..moderation import contains_abuse

    abuse_err = contains_abuse(f"{title} {data.get('subtitle') or ''} {data.get('description') or ''}")
    if abuse_err:
        return jsonify({"error": f"Blueprint blocked by safety filter: {abuse_err}"}), 400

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


def _render_og_svg(kicker: str, title: str, subtitle: str, badge: str, progress: int | None = None) -> str:
    from xml.sax.saxutils import escape

    k_esc = escape((kicker or "SANKALP").upper()[:40])
    t_esc = escape((title or "Sankalp")[:68])
    s_esc = escape((subtitle or "Calm Life OS · Dharma · Artha · Kama · Moksha")[:90])
    b_esc = escape((badge or "Sankalp")[:28])
    bar = ""
    if progress is not None:
        pct = max(0, min(100, int(progress)))
        fill_w = int(9.2 * pct)
        bar = (
            f'<rect x="140" y="455" width="920" height="18" rx="9" fill="rgba(255,246,229,0.18)"/>'
            f'<rect x="140" y="455" width="{fill_w}" height="18" rx="9" fill="#d9aa4e"/>'
            f'<text x="1060" y="470" text-anchor="end" fill="#f0ca72" font-family="Georgia,serif" font-size="22" font-weight="700">{pct}%</text>'
        )
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="630" viewBox="0 0 1200 630">'
        '<defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0%" stop-color="#143b40"/><stop offset="100%" stop-color="#0b2226"/>'
        '</linearGradient></defs>'
        '<rect width="1200" height="630" fill="url(#bg)"/>'
        '<rect x="42" y="42" width="1116" height="546" rx="28" fill="none" stroke="#d9aa4e" stroke-width="2.5" stroke-opacity="0.55"/>'
        f'<text x="140" y="150" fill="#f0ca72" font-family="Georgia,serif" font-size="24" letter-spacing="4">{k_esc}</text>'
        f'<text x="140" y="255" fill="#fff6e5" font-family="Georgia,serif" font-size="52" font-weight="700">{t_esc}</text>'
        f'<text x="140" y="330" fill="#d9ceba" font-family="sans-serif" font-size="26">{s_esc}</text>'
        f'<rect x="140" y="382" width="{max(160, len(b_esc) * 14 + 44)}" height="42" rx="21" fill="rgba(217,170,78,0.22)" stroke="#d9aa4e" stroke-width="1"/>'
        f'<text x="162" y="410" fill="#fff6e5" font-family="sans-serif" font-size="20" font-weight="600">{b_esc}</text>'
        f'{bar}'
        '<text x="140" y="542" fill="#c9bfa9" font-family="Georgia,serif" font-size="22">ॐ संकल्प · Sankalp Calm Life OS</text>'
        '</svg>'
    )


@content_bp.get("/og/share/<share_token>.svg")
def og_shared_goal(share_token: str):
    """Dynamic 1200x630 SVG social preview card for a public shared goal."""
    from flask import Response

    token = (share_token or "").strip()
    goal = Goal.query.filter_by(share_token=token).first() if len(token) >= 16 else None
    if not goal:
        return jsonify({"error": "Shared Sankalp not found."}), 404
    pub = goal.to_public_dict()
    svg = _render_og_svg(
        "Shared Sankalp",
        pub.get("title", "Sankalp"),
        f"Shared by {pub.get('ownerName', 'Aspirant')} · {pub.get('pillar', '').title()}",
        pub.get("status", "active").replace("_", " ").title(),
        progress=int(pub.get("progress", 0) or 0),
    )
    return Response(svg, mimetype="image/svg+xml", headers={"Cache-Control": "public, max-age=300"})


@content_bp.get("/og/blueprint/<slug>.svg")
def og_public_blueprint(slug: str):
    """Dynamic 1200x630 SVG social preview card for a public creator blueprint."""
    from flask import Response

    bp = GoalTemplate.query.filter_by(slug=(slug or "").strip(), is_public=True).first()
    if not bp:
        return jsonify({"error": "Blueprint not found."}), 404
    d = bp.to_dict()
    svg = _render_og_svg(
        "Creator Blueprint",
        d.get("title", "Blueprint"),
        f"{d.get('durationDays', 30)} Days · Crafted by {d.get('authorName', 'Sankalp')}",
        f"{d.get('adoptCount', 0)} adopted",
    )
    return Response(svg, mimetype="image/svg+xml", headers={"Cache-Control": "public, max-age=300"})


@content_bp.get("/og/share/<share_token>.png")
def og_shared_goal_png(share_token: str):
    """Raster 1200x630 PNG social card for WhatsApp, X, LinkedIn, Telegram & Discord crawlers."""
    from flask import Response
    from ..og_png import render_heritage_png

    token = (share_token or "").strip()
    goal = Goal.query.filter_by(share_token=token).first() if len(token) >= 16 else None
    if not goal:
        return jsonify({"error": "Shared Sankalp not found."}), 404
    png = render_heritage_png(
        progress=int(goal.progress or 0),
        pillar=goal.pillar,
        title=goal.title,
        subtitle=f"PROGRESS {int(goal.progress or 0)}% - SANKALP",
    )
    return Response(png, mimetype="image/png", headers={"Cache-Control": "public, max-age=300"})


@content_bp.get("/og/blueprint/<slug>.png")
def og_public_blueprint_png(slug: str):
    """Raster 1200x630 PNG social card for a public creator blueprint."""
    from flask import Response
    from ..og_png import render_heritage_png

    bp = GoalTemplate.query.filter_by(slug=(slug or "").strip(), is_public=True).first()
    if not bp:
        return jsonify({"error": "Blueprint not found."}), 404
    png = render_heritage_png(
        progress=None,
        pillar=bp.pillar,
        title=bp.title,
        subtitle=f"{int(bp.duration_days or 90)} DAY BLUEPRINT",
    )
    return Response(png, mimetype="image/png", headers={"Cache-Control": "public, max-age=300"})


@content_bp.post("/blueprints/<string:slug>/report")
@limiter.limit("10 per minute")
def report_public_blueprint(slug: str):
    """Submit a moderation report against a public creator blueprint."""
    from flask_jwt_extended import verify_jwt_in_request
    from ..models import BlueprintReport

    bp = GoalTemplate.query.filter_by(slug=(slug or "").strip(), is_public=True).first()
    if not bp:
        return jsonify({"error": "Public blueprint not found."}), 404
    reporter_id = None
    try:
        verify_jwt_in_request(optional=True)
        u = current_user()
        reporter_id = u.id if u else None
    except Exception:
        reporter_id = None
    data = request.get_json(silent=True) or {}
    reason = (data.get("reason") or "Reported for review").strip()[:240] or "Reported for review"
    rep = BlueprintReport(template_id=bp.id, reporter_id=reporter_id, reason=reason, status="open")
    db.session.add(rep)
    db.session.commit()
    return jsonify({"message": "Thank you — reported for Sabha moderation review.", "reportId": rep.id}), 201



