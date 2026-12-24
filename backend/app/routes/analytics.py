from datetime import date, timedelta
from flask import Blueprint, jsonify
from ..extensions import cache
from ..models import Goal, Habit, JournalEntry, PURUSHARTHAS
from ..auth_utils import active_user_required, current_user

analytics_bp = Blueprint("analytics", __name__, url_prefix="/api/analytics")


@analytics_bp.get("/me")
@active_user_required
def my_analytics():
    user = current_user()
    cache_key = f"analytics_user_{user.id}"
    cached = cache.get(cache_key)
    if cached:
        return jsonify({**cached, "cached": True})

    goals = Goal.query.filter_by(user_id=user.id).all()
    habits = Habit.query.filter_by(user_id=user.id).all()
    journal_count = JournalEntry.query.filter_by(user_id=user.id).count()

    total_goals = len(goals)
    completed_goals = sum(1 for g in goals if g.status == "completed")
    in_progress = sum(1 for g in goals if g.status == "in_progress")
    active = sum(1 for g in goals if g.status == "active")
    paused = sum(1 for g in goals if g.status == "paused")
    overdue = sum(1 for g in goals if g.is_overdue)
    avg_progress = round(sum(g.progress for g in goals) / total_goals) if total_goals else 0
    total_milestones = sum(len(g.milestones) for g in goals)
    done_milestones = sum(sum(1 for m in g.milestones if m.completed) for g in goals)

    pillar_stats = {p: {"count": 0, "completed": 0, "avgProgress": 0, "_sum": 0} for p in PURUSHARTHAS}
    category_counts = {}
    priority_counts = {"high": 0, "medium": 0, "low": 0}

    for g in goals:
        p = pillar_stats.setdefault(g.pillar, {"count": 0, "completed": 0, "avgProgress": 0, "_sum": 0})
        p["count"] += 1
        p["_sum"] += g.progress
        if g.status == "completed":
            p["completed"] += 1
        category_counts[g.category] = category_counts.get(g.category, 0) + 1
        priority_counts[g.priority] = priority_counts.get(g.priority, 0) + 1

    for p_data in pillar_stats.values():
        p_data["avgProgress"] = round(p_data["_sum"] / p_data["count"]) if p_data["count"] else 0
        p_data.pop("_sum", None)

    habit_dates = [(h, h.completed_dates()) for h in habits]
    streaks = [h.calculate_streak(dates) for h, dates in habit_dates]
    best_streak = max(streaks) if streaks else 0

    # Last 7-day Sadhana completion momentum
    today = date.today()
    weekly_momentum = []
    for i in range(6, -1, -1):
        day = today - timedelta(days=i)
        day_str = day.isoformat()
        done_today = sum(1 for _h, dates in habit_dates if day_str in dates)
        weekly_momentum.append(
            {
                "date": day_str,
                "label": day.strftime("%a"),
                "completed": done_today,
                "total": len(habits),
            }
        )

    upcoming = sorted(
        [g for g in goals if g.target_date and g.status != "completed"],
        key=lambda g: g.target_date,
    )[:5]

    badges = [
        {
            "id": "prarambh",
            "title": "Prarambh (First Pledge)",
            "desc": "Create your first Sankalp goal.",
            "unlocked": total_goals >= 1,
        },
        {
            "id": "sankalp_siddha",
            "title": "Sankalp Siddha",
            "desc": "Complete at least 1 life goal.",
            "unlocked": completed_goals >= 1,
        },
        {
            "id": "agni_streak",
            "title": "Agni Tapasya",
            "desc": "Maintain a 5+ day Sadhana habit streak.",
            "unlocked": best_streak >= 5,
        },
        {
            "id": "chatur_purushartha",
            "title": "Purushartha Balance",
            "desc": "Hold goals across all 4 life pillars.",
            "unlocked": all(pillar_stats[p]["count"] > 0 for p in PURUSHARTHAS),
        },
        {
            "id": "swadhyaya_sage",
            "title": "Swadhyaya Seeker",
            "desc": "Record 3 or more reflection entries.",
            "unlocked": journal_count >= 3,
        },
        {
            "id": "maharathi",
            "title": "Karma Maharathi",
            "desc": "Complete 10 or more milestones.",
            "unlocked": done_milestones >= 10,
        },
    ]

    payload = {
        "summary": {
            "totalGoals": total_goals,
            "completedGoals": completed_goals,
            "inProgressGoals": in_progress,
            "activeGoals": active,
            "pausedGoals": paused,
            "overdueGoals": overdue,
            "avgProgress": avg_progress,
            "totalMilestones": total_milestones,
            "completedMilestones": done_milestones,
            "bestStreak": best_streak,
            "habitsCount": len(habits),
            "journalCount": journal_count,
        },
        "pillarStats": pillar_stats,
        "categoryCounts": category_counts,
        "priorityCounts": priority_counts,
        "weeklyMomentum": weekly_momentum,
        "upcomingDeadlines": [g.to_dict() for g in upcoming],
        "badges": badges,
    }
    cache.set(cache_key, payload, timeout=45)
    return jsonify({**payload, "cached": False})
