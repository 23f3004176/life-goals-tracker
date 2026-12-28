from datetime import timedelta
from flask import Blueprint, jsonify, request
from ..extensions import db, cache
from ..models import FocusSession, Goal, Habit
from ..auth_utils import active_user_required, current_user, log_activity, user_today
from ..validators import parse_int

focus_bp = Blueprint("focus", __name__, url_prefix="/api/focus")


@focus_bp.get("/sessions")
@active_user_required
def list_focus_sessions():
    """Return focus duration totals (today, 7d, 30d, total) plus recent sessions."""
    user = current_user()
    today = user_today(user)
    today_iso = today.isoformat()
    week_start = (today - timedelta(days=6)).isoformat()
    month_start = (today - timedelta(days=29)).isoformat()

    sessions = (
        FocusSession.query.filter_by(user_id=user.id)
        .order_by(FocusSession.completed_at.desc())
        .all()
    )

    today_mins = sum(s.duration_minutes for s in sessions if s.session_date == today_iso)
    week_mins = sum(s.duration_minutes for s in sessions if s.session_date >= week_start)
    month_mins = sum(s.duration_minutes for s in sessions if s.session_date >= month_start)
    total_mins = sum(s.duration_minutes for s in sessions)

    return jsonify(
        {
            "summary": {
                "totalSessions": len(sessions),
                "totalMinutes": total_mins,
                "todayMinutes": today_mins,
                "weekMinutes": week_mins,
                "monthMinutes": month_mins,
            },
            "sessions": [s.to_dict() for s in sessions[:15]],
        }
    )


@focus_bp.post("/sessions")
@active_user_required
def log_focus_session():
    """Persist a completed Dhyana Focus Timer block and refresh analytics/XP."""
    user = current_user()
    data = request.get_json(silent=True) or {}
    try:
        duration_minutes = parse_int(data.get("durationMinutes"), 25, min_val=1, max_val=240)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    goal_id = None
    if data.get("goalId"):
        try:
            gid = parse_int(data["goalId"], min_val=1)
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400
        goal = db.session.get(Goal, gid)
        if not goal or goal.user_id != user.id:
            return jsonify({"error": "Linked Sankalp goal not found."}), 404
        goal_id = goal.id

    habit_id = None
    if data.get("habitId"):
        try:
            hid = parse_int(data["habitId"], min_val=1)
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400
        habit = db.session.get(Habit, hid)
        if not habit or habit.user_id != user.id:
            return jsonify({"error": "Linked Sadhana habit not found."}), 404
        habit_id = habit.id

    label = (data.get("label") or "").strip()[:180] or "Dhyana Focus Session"
    session = FocusSession(
        user_id=user.id,
        goal_id=goal_id,
        habit_id=habit_id,
        label=label,
        duration_minutes=duration_minutes,
        session_date=user_today(user).isoformat(),
    )
    db.session.add(session)
    db.session.commit()
    cache.delete(f"analytics_user_{user.id}")
    log_activity(
        "FOCUS_COMPLETED",
        f"Completed {duration_minutes}m focus session: '{label}'",
        user,
        "success",
    )
    return jsonify({"session": session.to_dict()}), 201
