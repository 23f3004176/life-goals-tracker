from datetime import date, timedelta
from flask import Blueprint, jsonify
from ..extensions import cache
from ..models import Goal, Habit, JournalEntry, PURUSHARTHAS
from ..auth_utils import active_user_required, current_user

analytics_bp = Blueprint("analytics", __name__, url_prefix="/api/analytics")

TAPASYA_TIERS = [
    (1, "Shishya", "Seeker", 0),
    (2, "Sadhaka", "Practitioner", 150),
    (3, "Abhyasi", "Devoted", 400),
    (4, "Tapasvi", "Steadfast", 800),
    (5, "Acharya", "Guide", 1400),
    (6, "Siddha", "Realized", 2400),
]


def _compute_tapasya(xp: int) -> dict:
    current = TAPASYA_TIERS[0]
    next_tier = None
    for idx, tier in enumerate(TAPASYA_TIERS):
        if xp >= tier[3]:
            current = tier
            next_tier = TAPASYA_TIERS[idx + 1] if idx + 1 < len(TAPASYA_TIERS) else None
    level, title, subtitle, start_xp = current
    if next_tier:
        next_xp = next_tier[3]
        span = max(1, next_xp - start_xp)
        progress_pct = min(100, max(0, round(((xp - start_xp) / span) * 100)))
        return {
            "level": level,
            "title": title,
            "subtitle": subtitle,
            "nextTitle": next_tier[1],
            "xp": xp,
            "tierStartXp": start_xp,
            "nextTierXp": next_xp,
            "xpToNext": max(0, next_xp - xp),
            "progressPct": progress_pct,
        }
    return {
        "level": level,
        "title": title,
        "subtitle": subtitle,
        "nextTitle": None,
        "xp": xp,
        "tierStartXp": start_xp,
        "nextTierXp": None,
        "xpToNext": 0,
        "progressPct": 100,
    }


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

    today = date.today()
    today_str = today.isoformat()
    journaled_today = (
        JournalEntry.query.filter_by(user_id=user.id, entry_date=today_str).first() is not None
    )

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
    total_checkins = sum(len(dates) for _h, dates in habit_dates)

    # Daily Pulse & ethical streak-at-risk detection
    done_today = sum(1 for _h, dates in habit_dates if today_str in dates)
    total_habits = len(habits)
    today_pct = round((done_today / total_habits) * 100) if total_habits else 0
    at_risk_ids = [
        h.id
        for (h, dates), st in zip(habit_dates, streaks)
        if st >= 2 and today_str not in dates
    ]

    # Last 7-day Sadhana completion momentum + week-over-week delta
    weekly_momentum = []
    this_week_checkins = 0
    last_week_checkins = 0
    for i in range(6, -1, -1):
        day = today - timedelta(days=i)
        day_str = day.isoformat()
        count_day = sum(1 for _h, dates in habit_dates if day_str in dates)
        this_week_checkins += count_day
        weekly_momentum.append(
            {
                "date": day_str,
                "label": day.strftime("%a"),
                "completed": count_day,
                "total": total_habits,
            }
        )
    for i in range(13, 6, -1):
        day_str = (today - timedelta(days=i)).isoformat()
        last_week_checkins += sum(1 for _h, dates in habit_dates if day_str in dates)

    if last_week_checkins > 0:
        delta_pct = round(((this_week_checkins - last_week_checkins) / last_week_checkins) * 100)
    elif this_week_checkins > 0:
        delta_pct = 100
    else:
        delta_pct = 0

    perfect_days_30 = 0
    if total_habits > 0:
        for i in range(29, -1, -1):
            day_str = (today - timedelta(days=i)).isoformat()
            if all(day_str in dates for _h, dates in habit_dates):
                perfect_days_30 += 1

    # Zeigarnik Effect: surface the closest-to-complete goal's next unchecked milestone
    next_milestone = None
    candidates = []
    for g in goals:
        if g.status in ("active", "in_progress"):
            unchecked = [m for m in sorted(g.milestones, key=lambda x: (x.position, x.id)) if not m.completed]
            if unchecked:
                candidates.append((g.progress, -len(unchecked), g, unchecked))
    if candidates:
        candidates.sort(key=lambda item: (item[0], item[1]), reverse=True)
        _, _, top_goal, unchecked = candidates[0]
        ms = unchecked[0]
        next_milestone = {
            "goalId": top_goal.id,
            "goalTitle": top_goal.title,
            "pillar": top_goal.pillar,
            "progress": top_goal.progress,
            "remainingCount": len(unchecked),
            "milestoneId": ms.id,
            "milestoneTitle": ms.title,
        }

    upcoming = sorted(
        [g for g in goals if g.target_date and g.status != "completed"],
        key=lambda g: g.target_date,
    )[:5]

    pillars_covered = sum(1 for p in PURUSHARTHAS if pillar_stats[p]["count"] > 0)
    badges = [
        {
            "id": "prarambh",
            "title": "Prarambh (First Pledge)",
            "desc": "Create your first Sankalp goal.",
            "unlocked": total_goals >= 1,
            "current": min(total_goals, 1),
            "target": 1,
        },
        {
            "id": "sankalp_siddha",
            "title": "Sankalp Siddha",
            "desc": "Complete at least 1 life goal.",
            "unlocked": completed_goals >= 1,
            "current": min(completed_goals, 1),
            "target": 1,
        },
        {
            "id": "agni_streak",
            "title": "Agni Tapasya",
            "desc": "Maintain a 5+ day Sadhana habit streak.",
            "unlocked": best_streak >= 5,
            "current": min(best_streak, 5),
            "target": 5,
        },
        {
            "id": "chatur_purushartha",
            "title": "Purushartha Balance",
            "desc": "Hold goals across all 4 life pillars.",
            "unlocked": pillars_covered == len(PURUSHARTHAS),
            "current": pillars_covered,
            "target": len(PURUSHARTHAS),
        },
        {
            "id": "swadhyaya_sage",
            "title": "Swadhyaya Seeker",
            "desc": "Record 3 or more reflection entries.",
            "unlocked": journal_count >= 3,
            "current": min(journal_count, 3),
            "target": 3,
        },
        {
            "id": "maharathi",
            "title": "Karma Maharathi",
            "desc": "Complete 10 or more milestones.",
            "unlocked": done_milestones >= 10,
            "current": min(done_milestones, 10),
            "target": 10,
        },
    ]

    next_badge = None
    locked_badges = [b for b in badges if not b["unlocked"]]
    if locked_badges:
        locked_badges.sort(key=lambda b: b["current"] / max(1, b["target"]), reverse=True)
        nb = locked_badges[0]
        next_badge = {
            **nb,
            "progressPct": round((nb["current"] / max(1, nb["target"])) * 100),
            "remaining": max(0, nb["target"] - nb["current"]),
        }

    # Tapasya XP derived directly from real actions (no DB migration required)
    xp = (
        completed_goals * 100
        + done_milestones * 25
        + total_checkins * 10
        + journal_count * 20
        + best_streak * 5
    )
    tapasya = _compute_tapasya(xp)

    # Actionable Drishti Insights (concise, real, zero fluff)
    insights = []
    if at_risk_ids:
        n = len(at_risk_ids)
        insights.append(
            {
                "kind": "warning",
                "title": f"Protect {n} active streak{'s' if n != 1 else ''}",
                "body": "Log today's rituals before midnight to keep your Tapasya flame unbroken.",
                "actionLabel": "Log Sadhana",
                "actionRoute": "/app/sadhana",
            }
        )
    elif total_habits > 0 and done_today == total_habits:
        insights.append(
            {
                "kind": "success",
                "title": "Purna Sadhana achieved today!",
                "body": "Every daily ritual is complete. Quiet pride compounds into destiny.",
                "actionLabel": "Reflect",
                "actionRoute": "/app/journal",
            }
        )

    if next_milestone and next_milestone["remainingCount"] == 1:
        insights.append(
            {
                "kind": "focus",
                "title": f"1 step left: {next_milestone['goalTitle']}",
                "body": f"Finish '{next_milestone['milestoneTitle']}' to claim Sankalp Siddha (+100 XP).",
                "actionLabel": "Open Goal",
                "actionRoute": f"/app/goals?goal={next_milestone['goalId']}",
            }
        )

    if this_week_checkins > last_week_checkins and last_week_checkins > 0:
        insights.append(
            {
                "kind": "success",
                "title": f"Momentum up +{delta_pct}% vs last week",
                "body": f"{this_week_checkins} ritual check-ins in the last 7 days (up from {last_week_checkins}).",
                "actionLabel": "View Drishti",
                "actionRoute": "/app/analytics",
            }
        )

    empty_pillars = [p for p in PURUSHARTHAS if pillar_stats[p]["count"] == 0]
    if empty_pillars and len(insights) < 3:
        missing = empty_pillars[0].capitalize()
        insights.append(
            {
                "kind": "wisdom",
                "title": f"Rebalance your {missing} pillar",
                "body": f"You have 0 active Sankalps in {missing}. One small pledge restores equilibrium.",
                "actionLabel": "Explore Blueprints",
                "actionRoute": "/app/templates",
            }
        )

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
            "habitsCount": total_habits,
            "totalCheckins": total_checkins,
            "journalCount": journal_count,
        },
        "tapasya": tapasya,
        "dailyPulse": {
            "doneToday": done_today,
            "totalHabits": total_habits,
            "todayPct": today_pct,
            "allDoneToday": total_habits > 0 and done_today == total_habits,
            "atRiskCount": len(at_risk_ids),
            "atRiskHabitIds": at_risk_ids,
            "journaledToday": journaled_today,
        },
        "momentumDelta": {
            "thisWeekCheckins": this_week_checkins,
            "lastWeekCheckins": last_week_checkins,
            "deltaPct": delta_pct,
            "perfectDaysLast30": perfect_days_30,
        },
        "nextMilestone": next_milestone,
        "nextBadge": next_badge,
        "insights": insights[:3],
        "pillarStats": pillar_stats,
        "categoryCounts": category_counts,
        "priorityCounts": priority_counts,
        "weeklyMomentum": weekly_momentum,
        "upcomingDeadlines": [g.to_dict() for g in upcoming],
        "badges": badges,
    }
    cache.set(cache_key, payload, timeout=45)
    return jsonify({**payload, "cached": False})
