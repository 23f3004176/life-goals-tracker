from datetime import date
from flask import Blueprint, request, jsonify
from ..extensions import db, cache
from ..models import JournalEntry, Goal
from ..auth_utils import active_user_required, current_user, log_activity
from ..validators import parse_int, parse_iso_date, paginate_list

journal_bp = Blueprint("journal", __name__, url_prefix="/api/journal")
VALID_MOODS = ("calm", "determined", "grateful", "reflective", "challenged")


def _resolve_goal_id(raw_goal_id, user_id: int) -> int | None:
    if raw_goal_id in (None, "", 0, "0"):
        return None
    gid = parse_int(raw_goal_id, min_val=1)
    goal = db.session.get(Goal, gid)
    if not goal or goal.user_id != user_id:
        raise ValueError("Linked Sankalp goal not found.")
    return gid


@journal_bp.get("")
@active_user_required
def list_entries():
    user = current_user()
    mood = (request.args.get("mood") or "").strip().lower()
    search = (request.args.get("search") or "").strip().lower()
    query = JournalEntry.query.filter_by(user_id=user.id)
    if mood in VALID_MOODS:
        query = query.filter_by(mood=mood)
    entries = query.order_by(JournalEntry.entry_date.desc(), JournalEntry.created_at.desc()).all()
    if search:
        entries = [
            e
            for e in entries
            if search in e.title.lower()
            or search in e.gratitude.lower()
            or search in e.wins.lower()
            or search in e.lessons.lower()
        ]
    try:
        page_items, meta = paginate_list(entries, request.args, default_per_page=20)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    return jsonify({"entries": [e.to_dict() for e in page_items], "pagination": meta})


@journal_bp.post("")
@active_user_required
def create_entry():
    user = current_user()
    data = request.get_json(silent=True) or {}
    title = (data.get("title") or "").strip()
    if not title:
        return jsonify({"error": "Reflection title is required."}), 400
    mood = (data.get("mood") or "determined").lower()
    if mood not in VALID_MOODS:
        mood = "determined"

    try:
        from ..auth_utils import user_today

        entry_date = parse_iso_date(data.get("entryDate")) or user_today(user).isoformat()
        goal_id = _resolve_goal_id(data.get("goalId"), user.id)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    entry = JournalEntry(
        user_id=user.id,
        entry_date=entry_date,
        title=title[:200],
        mood=mood,
        gratitude=(data.get("gratitude") or "").strip(),
        wins=(data.get("wins") or "").strip(),
        lessons=(data.get("lessons") or "").strip(),
        goal_id=goal_id,
        is_encrypted=bool(data.get("isEncrypted", False)),
    )
    db.session.add(entry)
    db.session.commit()
    cache.delete(f"analytics_user_{user.id}")
    log_activity("JOURNAL_CREATED", f"Swadhyaya reflection recorded: '{entry.title}'", user, "info")
    return jsonify({"entry": entry.to_dict()}), 201


@journal_bp.put("/<int:entry_id>")
@active_user_required
def update_entry(entry_id: int):
    user = current_user()
    entry = db.session.get(JournalEntry, entry_id)
    if not entry or entry.user_id != user.id:
        return jsonify({"error": "Journal entry not found."}), 404
    data = request.get_json(silent=True) or {}
    if "title" in data:
        clean_title = (data["title"] or "").strip()
        if not clean_title:
            return jsonify({"error": "Reflection title cannot be empty."}), 400
        entry.title = clean_title[:200]
    if "entryDate" in data and (data["entryDate"] or "").strip():
        try:
            entry.entry_date = parse_iso_date(data["entryDate"]) or entry.entry_date
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400
    if data.get("mood") in VALID_MOODS:
        entry.mood = data["mood"]
    for field in ("gratitude", "wins", "lessons"):
        if field in data:
            setattr(entry, field, (data[field] or "").strip())
    if "isEncrypted" in data:
        entry.is_encrypted = bool(data["isEncrypted"])
    if "goalId" in data:
        try:
            entry.goal_id = _resolve_goal_id(data["goalId"], user.id)
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400
    db.session.commit()
    cache.delete(f"analytics_user_{user.id}")
    return jsonify({"entry": entry.to_dict()})


@journal_bp.delete("/<int:entry_id>")
@active_user_required
def delete_entry(entry_id: int):
    user = current_user()
    entry = db.session.get(JournalEntry, entry_id)
    if not entry or entry.user_id != user.id:
        return jsonify({"error": "Journal entry not found."}), 404
    db.session.delete(entry)
    db.session.commit()
    cache.delete(f"analytics_user_{user.id}")
    return jsonify({"message": "Reflection deleted."})


@journal_bp.get("/coach-prompt")
@active_user_required
def coach_prompt():
    """Adaptive 1-question reflection coach grounded in recent entries & mood history."""
    user = current_user()
    recent = (
        JournalEntry.query.filter_by(user_id=user.id)
        .order_by(JournalEntry.entry_date.desc(), JournalEntry.created_at.desc())
        .limit(5)
        .all()
    )
    if not recent:
        return jsonify(
            {
                "prompt": "What single quiet promise would make tomorrow feel deeply worthwhile?",
                "followUp": "Notice one small blessing already present today before writing your goal.",
                "context": "First reflection",
                "suggestedMood": "calm",
            }
        )

    last = recent[0]
    challenged_count = sum(1 for e in recent if e.mood == "challenged")
    grateful_count = sum(1 for e in recent if e.mood in ("grateful", "calm"))

    if last.mood == "challenged":
        prompt = f"In '{last.title}' you felt challenged — what small kindness or boundary eased that weight today?"
        follow_up = "Write down one friction you can remove tomorrow morning in under 5 minutes."
        mood = "reflective"
        ctx = f"Following up on {last.entry_date}"
    elif challenged_count >= 2:
        prompt = "The past few reflections carried extra effort. What gave you even a brief moment of relief or steadiness?"
        follow_up = "Consider shrinking one habit to its gentlest 5-minute floor until energy returns."
        mood = "calm"
        ctx = f"{challenged_count} intense days recently"
    elif last.goal_id and last.linked_goal:
        prompt = f"You recently reflected on '{last.linked_goal.title}'. What tiny step feels easiest to enjoy next?"
        follow_up = "Celebrate progress already made before planning the next milestone."
        mood = "determined"
        ctx = f"Linked to {last.linked_goal.title}"
    elif grateful_count >= 3:
        prompt = "Your recent entries radiate gratitude and calm. What ritual or person helped keep that glow alive?"
        follow_up = "Name one win worth protecting for the week ahead."
        mood = "grateful"
        ctx = f"{grateful_count} steady reflections"
    else:
        prompt = f"Building on '{last.title}' ({last.entry_date}), what lesson from that day showed up again today?"
        follow_up = "Turn that lesson into a single sentence you'd tell a close friend."
        mood = "reflective"
        ctx = f"Continuing from {last.entry_date}"

    return jsonify(
        {
            "prompt": prompt,
            "followUp": follow_up,
            "context": ctx,
            "suggestedMood": mood,
        }
    )


@journal_bp.get("/export/markdown")
@active_user_required
def export_journal_markdown():
    """Export all Swadhyaya entries as clean YAML-frontmatter Markdown (Obsidian/Notion ready)."""
    from flask import Response

    user = current_user()
    entries = (
        JournalEntry.query.filter_by(user_id=user.id)
        .order_by(JournalEntry.entry_date.desc(), JournalEntry.id.desc())
        .all()
    )
    parts = [
        "---",
        f"title: Swadhyaya Journal — {user.name}",
        "source: Sankalp Calm Life OS",
        f"entries: {len(entries)}",
        "---",
        "",
        f"# Swadhyaya Journal ({len(entries)} reflections)",
        "",
    ]
    for e in entries:
        parts.append(f"## {e.entry_date} — {e.title}")
        parts.append(f"- **Mood:** {e.mood}")
        if e.linked_goal:
            parts.append(f"- **Sankalp Goal:** {e.linked_goal.title}")
        if e.gratitude:
            parts.append(f"\n### Gratitude\n{e.gratitude}")
        if e.wins:
            parts.append(f"\n### Wins\n{e.wins}")
        if e.lessons:
            parts.append(f"\n### Lessons\n{e.lessons}")
        parts.append("\n---\n")

    md = "\n".join(parts)
    return Response(
        md,
        mimetype="text/markdown; charset=utf-8",
        headers={
            "Content-Disposition": 'attachment; filename="swadhyaya_journal.md"',
            "Cache-Control": "no-store",
        },
    )


