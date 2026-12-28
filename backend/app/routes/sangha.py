import secrets
from flask import Blueprint, jsonify, request
from ..extensions import db, limiter
from ..models import FocusSession, Goal, Habit, JournalEntry, Notification, SanghaCircle, SanghaMember
from ..auth_utils import active_user_required, current_user, log_activity, user_today
from .analytics import _compute_tapasya

sangha_bp = Blueprint("sangha", __name__, url_prefix="/api/sangha")

_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def _generate_invite_code() -> str:
    for _ in range(10):
        code = "".join(secrets.choice(_ALPHABET) for _ in range(8))
        if not SanghaCircle.query.filter_by(invite_code=code).first():
            return code
    return secrets.token_hex(4).upper()


def _member_summary(member: SanghaMember, viewer_id: int) -> dict:
    """Privacy-safe snapshot: display name, rank, today's ritual progress, and streak only."""
    u = member.user
    today = user_today(u)
    today_iso = today.isoformat()
    habits = Habit.query.filter_by(user_id=u.id).all()
    habit_dates = [(h, h.completed_dates()) for h in habits]
    today_total = len(habits)
    today_done = sum(1 for _h, dates in habit_dates if today_iso in dates)
    today_pct = round((today_done / today_total) * 100) if today_total else 0
    best_streak = max((h.calculate_streak(dates, today=today) for h, dates in habit_dates), default=0)
    total_checkins = sum(len(dates) for _h, dates in habit_dates)

    goals = Goal.query.filter_by(user_id=u.id).all()
    completed_goals = sum(1 for g in goals if g.status == "completed")
    done_milestones = sum(sum(1 for m in g.milestones if m.completed) for g in goals)
    journal_count = JournalEntry.query.filter_by(user_id=u.id).count()
    focus_count = FocusSession.query.filter_by(user_id=u.id).count()
    xp = (
        completed_goals * 100
        + done_milestones * 25
        + total_checkins * 10
        + journal_count * 20
        + focus_count * 15
        + best_streak * 5
    )
    rank = _compute_tapasya(xp)

    return {
        "userId": u.id,
        "name": u.name,
        "title": u.title,
        "rankLevel": rank["level"],
        "rankTitle": rank["title"],
        "streak": best_streak,
        "todayDone": today_done,
        "todayTotal": today_total,
        "todayPct": today_pct,
        "isSelf": u.id == viewer_id,
    }


def _circle_dict(circle: SanghaCircle, viewer_id: int) -> dict:
    members = [
        _member_summary(m, viewer_id)
        for m in circle.members.order_by(SanghaMember.joined_at.asc()).all()
        if m.user is not None
    ]
    members.sort(key=lambda m: (m["todayPct"], m["streak"], m["rankLevel"]), reverse=True)
    return {
        "id": circle.id,
        "name": circle.name,
        "inviteCode": circle.invite_code,
        "membersCount": len(members),
        "members": members,
        "createdAt": circle.created_at.isoformat() if circle.created_at else None,
    }


@sangha_bp.get("/circles")
@active_user_required
def list_circles():
    user = current_user()
    memberships = SanghaMember.query.filter_by(user_id=user.id).all()
    circles = [_circle_dict(m.circle, user.id) for m in memberships if m.circle is not None]
    return jsonify({"circles": circles})


@sangha_bp.post("/circles")
@active_user_required
@limiter.limit("10 per minute")
def create_circle():
    user = current_user()
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()[:120]
    if len(name) < 2:
        return jsonify({"error": "Please give your Sangha circle a name (at least 2 characters)."}), 400

    circle = SanghaCircle(
        name=name,
        invite_code=_generate_invite_code(),
        created_by=user.id,
    )
    db.session.add(circle)
    db.session.flush()
    db.session.add(SanghaMember(circle_id=circle.id, user_id=user.id))
    db.session.commit()
    log_activity("SANGHA_CREATED", f"Created Sangha circle '{name}'", user, "success")
    return jsonify({"circle": _circle_dict(circle, user.id)}), 201


@sangha_bp.post("/join")
@active_user_required
@limiter.limit("15 per minute")
def join_circle():
    user = current_user()
    data = request.get_json(silent=True) or {}
    code = (data.get("inviteCode") or "").strip().upper().replace(" ", "")
    if not code:
        return jsonify({"error": "Please enter an 8-character invite code."}), 400

    circle = SanghaCircle.query.filter_by(invite_code=code).first()
    if not circle:
        return jsonify({"error": "No Sangha circle found with that invite code."}), 404

    existing = SanghaMember.query.filter_by(circle_id=circle.id, user_id=user.id).first()
    if not existing:
        db.session.add(SanghaMember(circle_id=circle.id, user_id=user.id))
        db.session.commit()
        log_activity("SANGHA_JOINED", f"Joined Sangha circle '{circle.name}'", user, "info")

    return jsonify({"circle": _circle_dict(circle, user.id), "message": f"Joined '{circle.name}'!"})


@sangha_bp.delete("/circles/<int:circle_id>/leave")
@active_user_required
def leave_circle(circle_id: int):
    user = current_user()
    membership = SanghaMember.query.filter_by(circle_id=circle_id, user_id=user.id).first()
    if not membership:
        return jsonify({"error": "You are not a member of this Sangha circle."}), 404

    circle = membership.circle
    db.session.delete(membership)
    db.session.flush()
    if circle and circle.members.count() == 0:
        db.session.delete(circle)
    db.session.commit()
    return jsonify({"message": "Left Sangha circle."})


@sangha_bp.post("/circles/<int:circle_id>/nudge/<int:member_id>")
@active_user_required
@limiter.limit("20 per minute")
def nudge_member(circle_id: int, member_id: int):
    user = current_user()
    if member_id == user.id:
        return jsonify({"error": "You cannot nudge yourself."}), 400

    sender_mem = SanghaMember.query.filter_by(circle_id=circle_id, user_id=user.id).first()
    target_mem = SanghaMember.query.filter_by(circle_id=circle_id, user_id=member_id).first()
    if not sender_mem or not target_mem:
        return jsonify({"error": "Both aspirants must belong to this Sangha circle."}), 404

    today_iso = user_today(user).isoformat()
    dedupe_key = f"sangha_nudge_{circle_id}_{user.id}_{member_id}_{today_iso}"
    already = Notification.query.filter_by(user_id=member_id, dedupe_key=dedupe_key).first()
    if already:
        return jsonify({"message": f"You already sent Shubhkamna to {target_mem.user.name} today."})

    circle_name = sender_mem.circle.name if sender_mem.circle else "Sangha"
    db.session.add(
        Notification(
            user_id=member_id,
            title=f"Shubhkamna from {user.name}",
            message=f"{user.name} sent you warm encouragement in '{circle_name}'. Keep your flame steady today!",
            kind="wisdom",
            dedupe_key=dedupe_key,
        )
    )
    db.session.commit()
    return jsonify({"message": f"Shubhkamna sent to {target_mem.user.name}!"})
