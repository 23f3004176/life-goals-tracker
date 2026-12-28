import json
import re
import urllib.error
import urllib.request
from datetime import timedelta
from flask import Blueprint, current_app, jsonify, request
from ..extensions import limiter
from ..models import FocusSession, Goal, Habit, JournalEntry, Milestone, PURUSHARTHAS
from ..auth_utils import active_user_required, current_user, user_today
from ..validators import parse_int

ai_bp = Blueprint("ai", __name__, url_prefix="/api/ai")

_DOMAIN_BLUEPRINTS = [
    {
        "keywords": ("run", "marathon", "fitness", "gym", "weight", "yoga", "surya", "health", "walk", "sleep", "body", "muscle", "diet", "pranayama", "workout"),
        "pillar": "kama",
        "category": "health",
        "intention": "Build steady physical vitality, calm energy, and lifelong endurance.",
        "milestones": [
            "Record current baseline & pick a fixed daily practice window",
            "Complete the first 14 consistent days without overtraining",
            "Gradually increase intensity by 20% with recovery days",
            "Pass the halfway benchmark and review sleep & energy",
            "Complete final target milestone and celebrate consistency",
        ],
        "habits": [
            {"title": "20 min mindful movement or training", "sanskritName": "Prana Sadhana", "timeOfDay": "Morning"},
            {"title": "Lights out & screen-free wind-down", "sanskritName": "Nidra Vrata", "timeOfDay": "Night"},
        ],
    },
    {
        "keywords": ("code", "coding", "python", "vue", "react", "dsa", "leetcode", "app", "saas", "startup", "software", "backend", "frontend", "job", "career", "portfolio", "engineer", "ai", "ml", "launch", "ship", "product"),
        "pillar": "artha",
        "category": "career",
        "intention": "Channel focused deep work into tangible mastery and meaningful craft.",
        "milestones": [
            "Define concrete scope, architecture, and success criteria",
            "Build the core working foundation in focused daily blocks",
            "Complete real-world practice projects or key feature slices",
            "Polish quality, gather honest feedback, and refine weak spots",
            "Ship publicly, share learnings, and document your outcome",
        ],
        "habits": [
            {"title": "45 min distraction-free deep craft block", "sanskritName": "Ekagrata", "timeOfDay": "Morning"},
            {"title": "Write 3-line end-of-day progress log", "sanskritName": "Samiksha", "timeOfDay": "Evening"},
        ],
    },
    {
        "keywords": ("exam", "upsc", "jee", "neet", "cat", "gate", "study", "degree", "learn", "read", "book", "course", "language", "sanskrit", "hindi", "spanish", "french", "german", "cert", "research"),
        "pillar": "dharma",
        "category": "education",
        "intention": "Cultivate disciplined curiosity and lasting comprehension through calm revision.",
        "milestones": [
            "Map the syllabus and curate 2–3 high-signal primary sources",
            "Finish foundational modules with concise own-words notes",
            "Begin active recall & spaced-repetition drills weekly",
            "Complete timed mock assessments and patch weak areas",
            "Execute final synthesis revision with calm confidence",
        ],
        "habits": [
            {"title": "60 min focused study with phone away", "sanskritName": "Abhyasa", "timeOfDay": "Morning"},
            {"title": "15 min active recall & summary notes", "sanskritName": "Manana", "timeOfDay": "Evening"},
        ],
    },
    {
        "keywords": ("save", "saving", "money", "finance", "debt", "invest", "sip", "fund", "income", "freelance", "budget", "emergency", "tax", "wealth", "rupee", "dollar"),
        "pillar": "artha",
        "category": "financial",
        "intention": "Build calm financial steadiness and long-term freedom through wise stewardship.",
        "milestones": [
            "Audit income, fixed expenses, and exact target amount",
            "Automate monthly savings transfer on payday",
            "Reach the first 25% reserve milestone cleanly",
            "Trim 2 low-joy recurring leaks & hit 60% progress",
            "Achieve 100% target reserve and schedule quarterly review",
        ],
        "habits": [
            {"title": "Log daily mindful spending check-in", "sanskritName": "Artha Smriti", "timeOfDay": "Night"},
            {"title": "Weekly 10 min budget & savings review", "sanskritName": "Artha Vichara", "timeOfDay": "Evening"},
        ],
    },
    {
        "keywords": ("meditat", "gita", "spirit", "calm", "peace", "journal", "mindful", "gratitude", "silence", "temple", "prayer", "breath", "dhyana", "anxiety", "stress"),
        "pillar": "moksha",
        "category": "spiritual",
        "intention": "Anchor the mind in quiet equanimity, gratitude, and clear inner presence.",
        "milestones": [
            "Set up a quiet corner and a fixed daily anchor time",
            "Complete 14 mornings of gentle breath awareness",
            "Study foundational reflections and capture insights",
            "Carry mindful pauses into busy midday transitions",
            "Complete a 30-day stillness reflection manifesto",
        ],
        "habits": [
            {"title": "10 min morning stillness & slow breath", "sanskritName": "Dhyana", "timeOfDay": "Morning"},
            {"title": "Evening gratitude note in Swadhyaya", "sanskritName": "Kritajnata", "timeOfDay": "Night"},
        ],
    },
    {
        "keywords": ("music", "flute", "bansuri", "guitar", "piano", "sing", "paint", "draw", "write", "novel", "blog", "youtube", "design", "art", "creative", "photo", "dance"),
        "pillar": "kama",
        "category": "creative",
        "intention": "Invite unhurried beauty, self-expression, and joyful mastery into everyday life.",
        "milestones": [
            "Choose tools, inspiration references, and daily studio slot",
            "Complete 14 straight days of foundational practice drills",
            "Finish a rough draft or short Day-30 baseline piece",
            "Refine technique and polish one signature creation",
            "Share your finished piece proudly with loved ones",
        ],
        "habits": [
            {"title": "25 min daily creative riyaz / craft", "sanskritName": "Kala Sadhana", "timeOfDay": "Evening"},
            {"title": "Collect 1 inspiring idea or sketch", "sanskritName": "Prerana", "timeOfDay": "Afternoon"},
        ],
    },
    {
        "keywords": ("family", "parent", "friend", "partner", "marriage", "mentor", "community", "help", "seva", "volunteer", "kind", "relation"),
        "pillar": "dharma",
        "category": "relationships",
        "intention": "Nurture deeper presence, warmth, and dependable service with the people who matter most.",
        "milestones": [
            "Clarify the core relationship commitment and weekly rhythm",
            "Schedule dedicated distraction-free quality time weekly",
            "Practice active listening without rushing to solve",
            "Create one memorable shared experience or milestone",
            "Reflect together on growth and renew the next commitment",
        ],
        "habits": [
            {"title": "15 min device-free presence with loved ones", "sanskritName": "Satsang", "timeOfDay": "Evening"},
            {"title": "Send one sincere note of appreciation", "sanskritName": "Maitri", "timeOfDay": "Afternoon"},
        ],
    },
]


def _call_gemini(prompt: str, expect_json: bool = False) -> str | None:
    """Optional zero-dependency Gemini REST call. Returns None when unconfigured or unreachable."""
    api_key = current_app.config.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        return None
    model = current_app.config.get("GEMINI_MODEL", "gemini-2.5-flash").strip() or "gemini-2.5-flash"
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.4},
    }
    if expect_json:
        payload["generationConfig"]["responseMimeType"] = "application/json"

    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=8) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        candidates = body.get("candidates") or []
        parts = ((candidates[0].get("content") or {}).get("parts") or []) if candidates else []
        text = "".join(p.get("text", "") for p in parts).strip()
        return text or None
    except (urllib.error.URLError, TimeoutError, ValueError, KeyError, IndexError):
        return None


def _clean_title(raw: str) -> str:
    cleaned = re.sub(r"\s+", " ", (raw or "").strip()).strip(".!?")
    if not cleaned:
        return "Focused Personal Sankalp"
    return cleaned[0].upper() + cleaned[1:180]


def _fallback_decompose(prompt: str, duration_days: int) -> dict:
    lower = prompt.lower()
    matched = None
    best_score = 0
    for bp in _DOMAIN_BLUEPRINTS:
        score = sum(
            1
            for kw in bp["keywords"]
            if re.search(
                rf"(?<![a-z]){re.escape(kw)}(?![a-z])"
                if len(kw) <= 3
                else rf"(?<![a-z]){re.escape(kw)}",
                lower,
            )
        )
        if score > best_score:
            best_score = score
            matched = bp

    if matched:
        return {
            "title": _clean_title(prompt),
            "intention": matched["intention"],
            "pillar": matched["pillar"],
            "category": matched["category"],
            "priority": "high",
            "durationDays": duration_days,
            "milestones": list(matched["milestones"]),
            "habits": [dict(h) for h in matched["habits"]],
        }

    return {
        "title": _clean_title(prompt),
        "intention": "Turn a clear intention into calm, steady daily progress without burnout.",
        "pillar": "dharma",
        "category": "personal",
        "priority": "medium",
        "durationDays": duration_days,
        "milestones": [
            "Clarify the exact outcome and remove one obvious friction",
            "Complete the first 7 days of gentle daily action",
            "Hit 40% progress and adjust the plan from real feedback",
            "Push through the 75% stretch with calm consistency",
            "Finish the final step and record lessons in Swadhyaya",
        ],
        "habits": [
            {"title": f"20 min daily step toward { _clean_title(prompt)[:48] }", "sanskritName": "Sankalp Kriya", "timeOfDay": "Morning"},
            {"title": "2 min evening progress check-in", "sanskritName": "Samiksha", "timeOfDay": "Night"},
        ],
    }


@ai_bp.post("/decompose")
@active_user_required
@limiter.limit("15 per minute")
def decompose_goal():
    data = request.get_json(silent=True) or {}
    prompt = (data.get("prompt") or "").strip()[:500]
    if len(prompt) < 3:
        return jsonify({"error": "Please describe your goal in at least a few words."}), 400
    try:
        duration_days = parse_int(data.get("durationDays"), 90, min_val=7, max_val=365)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    ai_prompt = (
        "You are Sankalp, a calm, wise Indian life-planning guide rooted in the four Purusharthas "
        "(dharma, artha, kama, moksha). Break the user's goal into a crisp, realistic plan.\n"
        f"Goal: {prompt}\nDuration: {duration_days} days.\n"
        "Return strict JSON with keys: "
        "title (string, <=80 chars), intention (string, 1 calm sentence), "
        "pillar (one of dharma, artha, kama, moksha), "
        "category (one of career, education, health, financial, personal, relationships, spiritual, creative), "
        "priority (high|medium|low), milestones (array of exactly 5 concise actionable strings), "
        "habits (array of exactly 2 objects with title, sanskritName, timeOfDay in Morning|Afternoon|Evening|Night)."
    )
    raw = _call_gemini(ai_prompt, expect_json=True)
    if raw:
        try:
            parsed = json.loads(raw)
            pillar = str(parsed.get("pillar", "dharma")).lower()
            if pillar not in PURUSHARTHAS:
                pillar = "dharma"
            allowed_cats = {"career", "education", "health", "financial", "personal", "relationships", "spiritual", "creative"}
            category = str(parsed.get("category", "personal")).lower()
            if category not in allowed_cats:
                category = "personal"
            priority = str(parsed.get("priority", "medium")).lower()
            if priority not in ("high", "medium", "low"):
                priority = "medium"
            milestones = [str(m).strip()[:180] for m in (parsed.get("milestones") or []) if str(m).strip()][:6]
            habits = []
            for h in (parsed.get("habits") or [])[:3]:
                if isinstance(h, dict) and str(h.get("title", "")).strip():
                    tod = str(h.get("timeOfDay", "Morning")).title()
                    if tod not in ("Morning", "Afternoon", "Evening", "Night"):
                        tod = "Morning"
                    habits.append(
                        {
                            "title": str(h["title"]).strip()[:120],
                            "sanskritName": str(h.get("sanskritName", "")).strip()[:60],
                            "timeOfDay": tod,
                        }
                    )
            if milestones and habits:
                return jsonify(
                    {
                        "source": "gemini",
                        "plan": {
                            "title": _clean_title(str(parsed.get("title") or prompt)),
                            "intention": str(parsed.get("intention") or "").strip()[:260]
                            or "Steady effort transforms sincere intention into reality.",
                            "pillar": pillar,
                            "category": category,
                            "priority": priority,
                            "durationDays": duration_days,
                            "milestones": milestones,
                            "habits": habits,
                        },
                    }
                )
        except (ValueError, TypeError):
            pass

    return jsonify({"source": "local", "plan": _fallback_decompose(prompt, duration_days)})


@ai_bp.get("/weekly-narrative")
@active_user_required
@limiter.limit("20 per minute")
def weekly_narrative():
    user = current_user()
    today = user_today(user)
    week_start_str = (today - timedelta(days=6)).isoformat()

    habits = Habit.query.filter_by(user_id=user.id).all()
    checkins_7d = 0
    best_streak = 0
    pillar_activity = {p: 0 for p in PURUSHARTHAS}
    for h in habits:
        dates = h.completed_dates()
        wk_hits = sum(1 for d in dates if week_start_str <= d <= today.isoformat())
        checkins_7d += wk_hits
        pillar_activity[h.pillar] = pillar_activity.get(h.pillar, 0) + wk_hits
        st = h.calculate_streak(dates, today=today)
        if st > best_streak:
            best_streak = st

    focus_mins_7d = sum(
        s.duration_minutes
        for s in FocusSession.query.filter_by(user_id=user.id).all()
        if s.session_date >= week_start_str
    )
    journal_7d = (
        JournalEntry.query.filter(
            JournalEntry.user_id == user.id,
            JournalEntry.entry_date >= week_start_str,
        ).count()
    )
    goals = Goal.query.filter_by(user_id=user.id).all()
    goal_ids = [g.id for g in goals]
    milestones_7d = 0
    if goal_ids:
        for m in Milestone.query.filter(Milestone.goal_id.in_(goal_ids), Milestone.completed.is_(True)).all():
            if m.completed_at and m.completed_at.date() >= (today - timedelta(days=6)):
                milestones_7d += 1

    top_pillar = max(pillar_activity, key=lambda p: pillar_activity[p]) if any(pillar_activity.values()) else "dharma"
    weak_pillar = min(pillar_activity, key=lambda p: pillar_activity[p])

    stats = {
        "checkins7d": checkins_7d,
        "focusMinutes7d": focus_mins_7d,
        "journal7d": journal_7d,
        "milestones7d": milestones_7d,
        "bestStreak": best_streak,
        "topPillar": top_pillar,
        "weakPillar": weak_pillar,
    }

    prompt = (
        "Write a calm, encouraging 3-sentence weekly reflection ('Weekly Samiksha') for a Sankalp user. "
        "No hashtags, no emojis, warm grounded tone, specific to these numbers:\n"
        f"- Habit check-ins (7d): {checkins_7d}\n"
        f"- Focus minutes (7d): {focus_mins_7d}\n"
        f"- Swadhyaya journal entries (7d): {journal_7d}\n"
        f"- Milestones completed (7d): {milestones_7d}\n"
        f"- Best active streak: {best_streak} days\n"
        f"- Strongest pillar: {top_pillar.title()}, quietest pillar: {weak_pillar.title()}"
    )
    ai_text = _call_gemini(prompt, expect_json=False)
    if ai_text:
        return jsonify({"source": "gemini", "narrative": ai_text[:700], "stats": stats})

    # Grounded deterministic 3-sentence synthesis
    if checkins_7d == 0 and focus_mins_7d == 0 and journal_7d == 0:
        narrative = (
            "This past week was quiet, offering a clean slate to begin gently without guilt. "
            "Even a single five-minute ritual or brief reflection today resets your momentum. "
            f"Consider anchoring one tiny promise in {weak_pillar.title()} tomorrow morning."
        )
    else:
        s1 = (
            f"Over the last seven days you logged {checkins_7d} ritual check-in{'s' if checkins_7d != 1 else ''}, "
            f"{focus_mins_7d} minutes of focused Dhyana, and {journal_7d} reflection{'s' if journal_7d != 1 else ''}."
        )
        if milestones_7d > 0:
            s2 = (
                f"You also completed {milestones_7d} milestone{'s' if milestones_7d != 1 else ''} "
                f"while leading strongly in {top_pillar.title()} (best active streak: {best_streak} days)."
            )
        else:
            s2 = (
                f"Your steadiness shone brightest in {top_pillar.title()}, "
                f"with an active best streak of {best_streak} day{'s' if best_streak != 1 else ''}."
            )
        s3 = (
            f"For the week ahead, gently nourish {weak_pillar.title()} with one small morning commitment "
            "so your four pillars stay in calm harmony."
        )
        narrative = f"{s1} {s2} {s3}"

    return jsonify({"source": "local", "narrative": narrative, "stats": stats})
