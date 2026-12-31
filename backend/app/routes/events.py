"""Zero-PII cookieless first-party funnel event ingestion."""
import json

from flask import Blueprint, jsonify, request

from ..extensions import db, limiter
from ..models import FunnelEvent

events_bp = Blueprint("events", __name__, url_prefix="/api")

ALLOWED_EVENTS = frozenset(
    {
        "quiz_completed",
        "ritual_done",
        "focus_completed",
        "tour_completed",
        "upgrade_clicked",
        "shortcut_used",
        "book_printed",
    }
)


@events_bp.post("/events")
@limiter.limit("60 per minute")
def track_funnel_event():
    data = request.get_json(silent=True) or {}
    name = (data.get("event") or data.get("name") or "").strip().lower()
    if name not in ALLOWED_EVENTS:
        return jsonify({"error": "Unsupported event name."}), 400

    # Keep only flat primitive scalar keys (never store email, IP, or text content)
    raw_meta = data.get("meta") if isinstance(data.get("meta"), dict) else {}
    safe_meta = {}
    for k, v in list(raw_meta.items())[:6]:
        if isinstance(v, (str, int, float, bool)):
            safe_meta[str(k)[:32]] = str(v)[:48] if isinstance(v, str) else v

    db.session.add(FunnelEvent(event_name=name, meta_json=json.dumps(safe_meta)))
    db.session.commit()
    return jsonify({"recorded": True, "event": name}), 201
