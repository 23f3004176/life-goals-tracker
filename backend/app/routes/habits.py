from datetime import date, timedelta
from flask import Blueprint, request, jsonify
from ..extensions import db, cache
from ..models import Habit, HabitLog, PURUSHARTHAS
from ..auth_utils import active_user_required, current_user, log_activity

habits_bp = Blueprint("habits", __name__, url_prefix="/api/habits")


def _last_7_days() -> list[str]:
    today = date.today()
    return [(today - timedelta(days=i)).isoformat() for i in range(6, -1, -1)]


@habits_bp.get("")
@active_user_required
def list_habits():
    user = current_user()
    days = _last_7_days()
    habits = Habit.query.filter_by(user_id=user.id).order_by(Habit.created_at.asc()).all()
    return jsonify({"days": days, "habits": [h.to_dict(last_days=days) for h in habits]})


@habits_bp.post("")
@active_user_required
def create_habit():
    user = current_user()
    data = request.get_json(silent=True) or {}
    title = (data.get("title") or "").strip()
    if not title:
        return jsonify({"error": "Habit title is required."}), 400
    pillar = (data.get("pillar") or "dharma").lower()
    if pillar not in PURUSHARTHAS:
        pillar = "dharma"
    habit = Habit(
        user_id=user.id,
        title=title[:160],
        sanskrit_name=(data.get("sanskritName") or "").strip()[:120],
        pillar=pillar,
        time_of_day=(data.get("timeOfDay") or "Morning").strip()[:40],
        target_per_week=max(1, min(7, int(data.get("targetPerWeek") or 7))),
    )
    db.session.add(habit)
    db.session.commit()
    cache.delete(f"analytics_user_{user.id}")
    log_activity("HABIT_CREATED", f"Added daily Sadhana: '{habit.title}'", user, "success")
    return jsonify({"habit": habit.to_dict(last_days=_last_7_days())}), 201


@habits_bp.put("/<int:habit_id>")
@active_user_required
def update_habit(habit_id: int):
    user = current_user()
    habit = db.session.get(Habit, habit_id)
    if not habit or habit.user_id != user.id:
        return jsonify({"error": "Habit not found."}), 404
    data = request.get_json(silent=True) or {}
    if "title" in data and (data["title"] or "").strip():
        habit.title = data["title"].strip()[:160]
    if "sanskritName" in data:
        habit.sanskrit_name = (data["sanskritName"] or "").strip()[:120]
    if data.get("pillar") in PURUSHARTHAS:
        habit.pillar = data["pillar"]
    if "timeOfDay" in data:
        habit.time_of_day = (data["timeOfDay"] or "Morning").strip()[:40]
    if "targetPerWeek" in data:
        habit.target_per_week = max(1, min(7, int(data["targetPerWeek"])))
    db.session.commit()
    return jsonify({"habit": habit.to_dict(last_days=_last_7_days())})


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
    habit = db.session.get(Habit, habit_id)
    if not habit or habit.user_id != user.id:
        return jsonify({"error": "Habit not found."}), 404
    data = request.get_json(silent=True) or {}
    log_date = (data.get("date") or date.today().isoformat()).strip()
    existing = HabitLog.query.filter_by(habit_id=habit.id, log_date=log_date).first()
    if existing:
        existing.completed = not existing.completed
    else:
        db.session.add(HabitLog(habit_id=habit.id, log_date=log_date, completed=True))
    db.session.commit()
    cache.delete(f"analytics_user_{user.id}")
    return jsonify({"habit": habit.to_dict(last_days=_last_7_days())})
