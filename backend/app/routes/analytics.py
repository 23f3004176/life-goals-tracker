from datetime import datetime, timedelta, timezone
from flask import Blueprint, jsonify
from ..extensions import cache
from ..models import FocusSession, Goal, Habit, JournalEntry, Milestone, PURUSHARTHAS
from ..auth_utils import active_user_required, current_user, get_user_tz, user_today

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
    tiers_list = [
        {"level": lv, "title": t, "subtitle": sub, "minXp": req, "reached": xp >= req}
        for lv, t, sub, req in TAPASYA_TIERS
    ]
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
            "tiers": tiers_list,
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
        "tiers": tiers_list,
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
    focus_sessions = FocusSession.query.filter_by(user_id=user.id).all()

    today = user_today(user)
    today_str = today.isoformat()
    week_start = (today - timedelta(days=6)).isoformat()
    month_start = (today - timedelta(days=29)).isoformat()
    journaled_today = (
        JournalEntry.query.filter_by(user_id=user.id, entry_date=today_str).first() is not None
    )

    total_goals = len(goals)
    completed_goals = sum(1 for g in goals if g.status == "completed")
    in_progress = sum(1 for g in goals if g.status == "in_progress")
    active = sum(1 for g in goals if g.status == "active")
    paused = sum(1 for g in goals if g.status == "paused")
    overdue = sum(
        1
        for g in goals
        if g.target_date and g.status != "completed" and g.target_date < today_str
    )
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
    streaks = [h.calculate_streak(dates, today=today) for h, dates in habit_dates]
    best_streak = max(streaks) if streaks else 0
    total_checkins = sum(len(dates) for _h, dates in habit_dates)

    # Focus session rollups
    focus_count = len(focus_sessions)
    focus_stats = {
        "totalSessions": focus_count,
        "totalMinutes": sum(s.duration_minutes for s in focus_sessions),
        "todayMinutes": sum(s.duration_minutes for s in focus_sessions if s.session_date == today_str),
        "weekMinutes": sum(s.duration_minutes for s in focus_sessions if s.session_date >= week_start),
        "monthMinutes": sum(s.duration_minutes for s in focus_sessions if s.session_date >= month_start),
    }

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

    # Tapasya XP derived directly from real persisted actions
    xp = (
        completed_goals * 100
        + done_milestones * 25
        + total_checkins * 10
        + journal_count * 20
        + focus_count * 15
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
            "focusSessionsCount": focus_count,
            "focusMinutes": focus_stats["totalMinutes"],
        },
        "timezone": user.timezone or "Asia/Kolkata",
        "today": today_str,
        "tapasya": tapasya,
        "focusStats": focus_stats,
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


@analytics_bp.get("/weekly-review")
@active_user_required
def weekly_review():
    """Guided Weekly Samiksha summary for the last 7 days in the user's timezone."""
    user = current_user()
    tz = get_user_tz(user)
    today = user_today(user)
    week_start = today - timedelta(days=6)
    prev_start = today - timedelta(days=13)
    week_start_iso = week_start.isoformat()
    prev_start_iso = prev_start.isoformat()

    goals = Goal.query.filter_by(user_id=user.id).all()
    habits = Habit.query.filter_by(user_id=user.id).all()
    journal_entries = JournalEntry.query.filter(
        JournalEntry.user_id == user.id, JournalEntry.entry_date >= week_start_iso
    ).count()
    focus_sessions = FocusSession.query.filter(
        FocusSession.user_id == user.id, FocusSession.session_date >= week_start_iso
    ).all()

    def _to_local_date(dt):
        if not dt:
            return None
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(tz).date()

    goals_completed = sum(
        1
        for g in goals
        if g.status == "completed" and g.updated_at and _to_local_date(g.updated_at) >= week_start
    )
    milestones_completed = sum(
        1
        for g in goals
        for m in g.milestones
        if m.completed and m.completed_at and _to_local_date(m.completed_at) >= week_start
    )

    habit_dates = [(h, h.completed_dates()) for h in habits]
    this_week = 0
    prev_week = 0
    perfect_days = 0
    for i in range(7):
        d = (week_start + timedelta(days=i)).isoformat()
        day_done = sum(1 for _h, dates in habit_dates if d in dates)
        this_week += day_done
        if habits and day_done == len(habits):
            perfect_days += 1
    for i in range(7):
        d = (prev_start + timedelta(days=i)).isoformat()
        prev_week += sum(1 for _h, dates in habit_dates if d in dates)

    if prev_week > 0:
        delta_pct = round(((this_week - prev_week) / prev_week) * 100)
    elif this_week > 0:
        delta_pct = 100
    else:
        delta_pct = 0

    # Top streak habit
    top_habit = None
    if habit_dates:
        scored = [(h.calculate_streak(dates, today=today), h) for h, dates in habit_dates]
        scored.sort(key=lambda x: x[0], reverse=True)
        if scored[0][0] > 0:
            top_habit = {"id": scored[0][1].id, "title": scored[0][1].title, "streak": scored[0][0]}

    # Neglected pillar (lowest average progress among all 4)
    pillar_avgs = {}
    for p in PURUSHARTHAS:
        pg = [g for g in goals if g.pillar == p]
        pillar_avgs[p] = round(sum(g.progress for g in pg) / len(pg)) if pg else -1
    neglected = min(PURUSHARTHAS, key=lambda p: pillar_avgs[p])

    # Top 3 active/in-progress goals to prioritize next week (high priority + closest finish)
    priority_rank = {"high": 3, "medium": 2, "low": 1}
    top_focus = sorted(
        [g for g in goals if g.status in ("active", "in_progress")],
        key=lambda g: (priority_rank.get(g.priority, 0), g.progress),
        reverse=True,
    )[:3]

    return jsonify(
        {
            "periodStart": week_start_iso,
            "periodEnd": today.isoformat(),
            "timezone": user.timezone or "Asia/Kolkata",
            "goalsCompleted": goals_completed,
            "milestonesCompleted": milestones_completed,
            "habitCheckins": this_week,
            "habitCheckinsPrev": prev_week,
            "deltaPct": delta_pct,
            "perfectDays": perfect_days,
            "focusSessions": len(focus_sessions),
            "focusMinutes": sum(s.duration_minutes for s in focus_sessions),
            "journalEntries": journal_entries,
            "neglectedPillar": neglected,
            "topStreakHabit": top_habit,
            "topFocusGoals": [
                {
                    "id": g.id,
                    "title": g.title,
                    "pillar": g.pillar,
                    "priority": g.priority,
                    "progress": g.progress,
                }
                for g in top_focus
            ],
        }
    )


@analytics_bp.get("/correlations")
@active_user_required
def habit_mood_correlations():
    """Deterministic Habit x Mood lift analysis + 365-day Year in Pixels poster grid."""
    user = current_user()
    today = user_today(user)
    start_365 = today - timedelta(days=364)
    start_iso = start_365.isoformat()

    habits = Habit.query.filter_by(user_id=user.id).all()
    entries = (
        JournalEntry.query.filter(
            JournalEntry.user_id == user.id,
            JournalEntry.entry_date >= start_iso,
        )
        .order_by(JournalEntry.entry_date.asc())
        .all()
    )

    positive_moods = {"calm", "grateful", "determined"}
    mood_by_date: dict[str, str] = {}
    for e in entries:
        mood_by_date[e.entry_date] = e.mood

    # Habit x Mood lift multipliers
    correlations = []
    weekday_counts = {i: 0 for i in range(7)}
    habit_dates_map = {}
    for h in habits:
        dates = h.completed_dates()
        habit_dates_map[h.id] = dates
        for d in dates:
            if d >= start_iso:
                try:
                    wd = datetime.fromisoformat(d).weekday()
                    weekday_counts[wd] += 1
                except ValueError:
                    pass

        if len(mood_by_date) >= 2:
            with_habit = [mood_by_date[d] for d in mood_by_date if d in dates]
            without_habit = [mood_by_date[d] for d in mood_by_date if d not in dates]
            if with_habit and without_habit:
                pos_with = sum(1 for m in with_habit if m in positive_moods) / len(with_habit)
                pos_without = sum(1 for m in without_habit if m in positive_moods) / len(without_habit)
                lift = round(pos_with / pos_without, 2) if pos_without > 0 else round(pos_with * 2, 2)
                if pos_with > pos_without:
                    correlations.append(
                        {
                            "habitId": h.id,
                            "habitTitle": h.title,
                            "pillar": h.pillar,
                            "positivePctWith": round(pos_with * 100),
                            "positivePctWithout": round(pos_without * 100),
                            "lift": lift,
                            "sampleDays": len(with_habit),
                            "summary": f"You feel Calm/Grateful/Determined {round(pos_with * 100)}% of days you complete {h.title} (vs {round(pos_without * 100)}% without).",
                        }
                    )
    correlations.sort(key=lambda c: (c["lift"], c["sampleDays"]), reverse=True)

    day_names = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    best_wd = max(weekday_counts, key=lambda k: weekday_counts[k]) if any(weekday_counts.values()) else None
    best_day = day_names[best_wd] if best_wd is not None else None

    # 365-day Year in Pixels (intensity 0..4 from habits completed + mood overlay)
    total_habits = max(1, len(habits)) if habits else 0
    pixels = []
    for i in range(365):
        day = start_365 + timedelta(days=i)
        d_iso = day.isoformat()
        done_count = sum(1 for ds in habit_dates_map.values() if d_iso in ds)
        ratio = (done_count / total_habits) if total_habits else 0
        level = 0 if done_count == 0 else (1 if ratio <= 0.25 else (2 if ratio <= 0.5 else (3 if ratio < 1 else 4)))
        pixels.append(
            {
                "date": d_iso,
                "count": done_count,
                "level": level,
                "mood": mood_by_date.get(d_iso),
            }
        )

    return jsonify(
        {
            "correlations": correlations[:5],
            "bestDayOfWeek": best_day,
            "totalTrackedDays": sum(1 for p in pixels if p["count"] > 0 or p["mood"]),
            "journalDays": len(mood_by_date),
            "yearPixels": pixels,
            "periodStart": start_iso,
            "periodEnd": today.isoformat(),
        }
    )


@analytics_bp.get("/badge/<int:user_id>.svg")
def public_streak_badge(user_id: int):
    """Embeddable live SVG badge (safe public stats only: rank, XP, best streak)."""
    from html import escape
    from flask import Response
    from ..models import User
    from ..extensions import db

    user = db.session.get(User, user_id)
    if not user or user.status != "active":
        return Response("Not found", status=404, mimetype="text/plain")

    today = user_today(user)
    habits = Habit.query.filter_by(user_id=user.id).all()
    habit_dates = [(h, h.completed_dates()) for h in habits]
    best_streak = max((h.calculate_streak(dates, today=today) for h, dates in habit_dates), default=0)
    total_checkins = sum(len(dates) for _h, dates in habit_dates)
    goals = Goal.query.filter_by(user_id=user.id).all()
    xp = (
        sum(1 for g in goals if g.status == "completed") * 100
        + sum(sum(1 for m in g.milestones if m.completed) for g in goals) * 25
        + total_checkins * 10
        + JournalEntry.query.filter_by(user_id=user.id).count() * 20
        + FocusSession.query.filter_by(user_id=user.id).count() * 15
        + best_streak * 5
    )
    rank = _compute_tapasya(xp)
    name = escape((user.name or "Aspirant").split()[0][:18])
    label = f"Sankalp · {name}"
    val = f"Lv {rank['level']} {rank['title']} · {best_streak}d streak"
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="320" height="32" role="img" aria-label="{escape(label)}: {escape(val)}">'
        '<linearGradient id="bg" x2="0" y2="100%"><stop offset="0" stop-color="#174e52"/><stop offset="1" stop-color="#0f2f33"/></linearGradient>'
        '<rect width="320" height="32" rx="8" fill="url(#bg)"/>'
        '<rect x="1" y="1" width="318" height="30" rx="7" fill="none" stroke="#d9aa4e" stroke-opacity="0.55"/>'
        f'<text x="12" y="20" fill="#f0ca72" font-family="Georgia, serif" font-size="12" font-weight="bold">{escape(label)}</text>'
        f'<text x="308" y="20" text-anchor="end" fill="#fff6e5" font-family="sans-serif" font-size="11.5" font-weight="600">{escape(val)}</text>'
        "</svg>"
    )
    return Response(
        svg,
        mimetype="image/svg+xml; charset=utf-8",
        headers={"Cache-Control": "public, max-age=300"},
    )


