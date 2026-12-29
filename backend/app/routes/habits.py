from datetime import date, timedelta
from flask import Blueprint, request, jsonify
from ..extensions import db, cache
from ..models import Goal, Habit, HabitLog, PURUSHARTHAS
from ..auth_utils import active_user_required, current_user, log_activity, user_today
from ..validators import parse_int, parse_iso_date

habits_bp = Blueprint("habits", __name__, url_prefix="/api/habits")


def _last_7_days(today: date) -> list[str]:
    return [(today - timedelta(days=i)).isoformat() for i in range(6, -1, -1)]


def _resolve_goal_id(raw_goal_id, user_id: int) -> int | None:
    if raw_goal_id in (None, "", 0, "0"):
        return None
    gid = parse_int(raw_goal_id, min_val=1)
    goal = db.session.get(Goal, gid)
    if not goal or goal.user_id != user_id:
        raise ValueError("Linked Sankalp goal not found.")
    return gid


@habits_bp.get("")
@active_user_required
def list_habits():
    user = current_user()
    today = user_today(user)
    days = _last_7_days(today)
    habits = Habit.query.filter_by(user_id=user.id).order_by(Habit.created_at.asc()).all()
    return jsonify({"days": days, "today": today.isoformat(), "habits": [h.to_dict(last_days=days, today=today) for h in habits]})


@habits_bp.get("/heatmap")
@active_user_required
def habit_heatmap():
    """Return 365-day aggregate Sadhana completion counts in a single grouped query."""
    from sqlalchemy import func

    user = current_user()
    today = user_today(user)
    start = today - timedelta(days=364)
    start_iso = start.isoformat()
    end_iso = today.isoformat()

    rows = (
        db.session.query(HabitLog.log_date, func.count(HabitLog.id))
        .join(Habit, Habit.id == HabitLog.habit_id)
        .filter(
            Habit.user_id == user.id,
            HabitLog.completed.is_(True),
            HabitLog.log_date >= start_iso,
            HabitLog.log_date <= end_iso,
        )
        .group_by(HabitLog.log_date)
        .all()
    )
    counts_map = {d: int(c) for d, c in rows}
    days = []
    max_count = 0
    total_checkins = 0
    active_days = 0
    for i in range(364, -1, -1):
        d = (today - timedelta(days=i)).isoformat()
        cnt = counts_map.get(d, 0)
        if cnt > 0:
            active_days += 1
            total_checkins += cnt
            if cnt > max_count:
                max_count = cnt
        days.append({"date": d, "count": cnt})

    return jsonify(
        {
            "days": days,
            "maxCount": max_count,
            "totalCheckins": total_checkins,
            "activeDays": active_days,
        }
    )


@habits_bp.post("")
@active_user_required
def create_habit():
    user = current_user()
    today = user_today(user)
    data = request.get_json(silent=True) or {}
    title = (data.get("title") or "").strip()
    if not title:
        return jsonify({"error": "Habit title is required."}), 400
    pillar = (data.get("pillar") or "dharma").lower()
    if pillar not in PURUSHARTHAS:
        pillar = "dharma"
    try:
        target_per_week = parse_int(data.get("targetPerWeek"), 7, min_val=1, max_val=7)
        grace_days = parse_int(data.get("graceDaysPerWeek"), 1, min_val=0, max_val=2)
        goal_id = _resolve_goal_id(data.get("goalId"), user.id)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    habit = Habit(
        user_id=user.id,
        title=title[:160],
        sanskrit_name=(data.get("sanskritName") or "").strip()[:120],
        pillar=pillar,
        time_of_day=(data.get("timeOfDay") or "Morning").strip()[:40] or "Morning",
        target_per_week=target_per_week,
        grace_days_per_week=grace_days,
        micro_version=(data.get("microVersion") or "").strip()[:160],
        stack_trigger=(data.get("stackTrigger") or "").strip()[:160],
        goal_id=goal_id,
    )
    db.session.add(habit)
    db.session.commit()
    cache.delete(f"analytics_user_{user.id}")
    log_activity("HABIT_CREATED", f"Added daily Sadhana: '{habit.title}'", user, "success")
    return jsonify({"habit": habit.to_dict(last_days=_last_7_days(today), today=today)}), 201


@habits_bp.put("/<int:habit_id>")
@active_user_required
def update_habit(habit_id: int):
    user = current_user()
    today = user_today(user)
    habit = db.session.get(Habit, habit_id)
    if not habit or habit.user_id != user.id:
        return jsonify({"error": "Habit not found."}), 404
    data = request.get_json(silent=True) or {}
    if "title" in data:
        clean_title = (data["title"] or "").strip()
        if not clean_title:
            return jsonify({"error": "Habit title cannot be empty."}), 400
        habit.title = clean_title[:160]
    if "sanskritName" in data:
        habit.sanskrit_name = (data["sanskritName"] or "").strip()[:120]
    if data.get("pillar") in PURUSHARTHAS:
        habit.pillar = data["pillar"]
    if "timeOfDay" in data:
        habit.time_of_day = (data["timeOfDay"] or "Morning").strip()[:40] or "Morning"
    if "targetPerWeek" in data:
        try:
            habit.target_per_week = parse_int(data["targetPerWeek"], min_val=1, max_val=7)
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400
    if "graceDaysPerWeek" in data:
        try:
            habit.grace_days_per_week = parse_int(data["graceDaysPerWeek"], min_val=0, max_val=2)
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400
    if "microVersion" in data:
        habit.micro_version = (data.get("microVersion") or "").strip()[:160]
    if "stackTrigger" in data:
        habit.stack_trigger = (data.get("stackTrigger") or "").strip()[:160]
    if "goalId" in data:
        try:
            habit.goal_id = _resolve_goal_id(data.get("goalId"), user.id)
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400
    db.session.commit()
    cache.delete(f"analytics_user_{user.id}")
    return jsonify({"habit": habit.to_dict(last_days=_last_7_days(today), today=today)})


@habits_bp.delete("/<int:habit_id>")
@active_user_required
def delete_habit(habit_id: int):
    user = current_user()
    habit = db.session.get(Habit, habit_id)
    if not habit or habit.user_id != user.id:
        return jsonify({"error": "Habit not found."}), 404
    db.session.delete(habit)
    db.session.commit()
    cache.delete(f"analytics_user_{user.id}")
    return jsonify({"message": "Habit removed."})


@habits_bp.post("/<int:habit_id>/toggle")
@active_user_required
def toggle_habit(habit_id: int):
    user = current_user()
    today = user_today(user)
    habit = db.session.get(Habit, habit_id)
    if not habit or habit.user_id != user.id:
        return jsonify({"error": "Habit not found."}), 404
    data = request.get_json(silent=True) or {}
    raw_date = data.get("date")
    if raw_date:
        try:
            log_date = parse_iso_date(raw_date)
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400
        if date.fromisoformat(log_date) > today + timedelta(days=1):
            return jsonify({"error": "Cannot log Sadhana for a future date."}), 400
    else:
        log_date = today.isoformat()

    existing = HabitLog.query.filter_by(habit_id=habit.id, log_date=log_date).first()
    if existing:
        existing.completed = not existing.completed
    else:
        db.session.add(HabitLog(habit_id=habit.id, log_date=log_date, completed=True))
    db.session.commit()
    cache.delete(f"analytics_user_{user.id}")
    return jsonify({"habit": habit.to_dict(last_days=_last_7_days(today), today=today)})
