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
