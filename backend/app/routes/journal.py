from datetime import date
from flask import Blueprint, request, jsonify
from ..extensions import db, cache
from ..models import JournalEntry
from ..auth_utils import active_user_required, current_user, log_activity

journal_bp = Blueprint("journal", __name__, url_prefix="/api/journal")
VALID_MOODS = ("calm", "determined", "grateful", "reflective", "challenged")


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
    return jsonify({"entries": [e.to_dict() for e in entries]})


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

    entry = JournalEntry(
        user_id=user.id,
        entry_date=(data.get("entryDate") or date.today().isoformat()).strip(),
        title=title[:200],
        mood=mood,
        gratitude=(data.get("gratitude") or "").strip(),
        wins=(data.get("wins") or "").strip(),
        lessons=(data.get("lessons") or "").strip(),
        goal_id=data.get("goalId") or None,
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
    if "title" in data and (data["title"] or "").strip():
        entry.title = data["title"].strip()[:200]
    if "entryDate" in data and (data["entryDate"] or "").strip():
        entry.entry_date = data["entryDate"].strip()
    if data.get("mood") in VALID_MOODS:
        entry.mood = data["mood"]
    for field in ("gratitude", "wins", "lessons"):
        if field in data:
            setattr(entry, field, (data[field] or "").strip())
    if "goalId" in data:
        entry.goal_id = data["goalId"] or None
    db.session.commit()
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
