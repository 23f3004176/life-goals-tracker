from datetime import datetime, timedelta, timezone
from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required
from ..extensions import db, limiter
from ..models import FocusPresence, PURUSHARTHAS, utcnow
from ..auth_utils import active_user_required, current_user
from ..validators import parse_int

rooms_bp = Blueprint("rooms", __name__, url_prefix="/api/rooms")

CURATED_ROOMS = [
    {
        "slug": "brahma-muhurta",
        "title": "Brahma Muhurta Dawn",
        "devanagari": "ब्रह्म मुहूर्त",
        "description": "Quiet early-morning sanctuary for intention, study, and calm planning.",
        "pillar": "dharma",
        "preset": "dawn",
    },
    {
        "slug": "deep-code",
        "title": "Deep Code & Craft",
        "devanagari": "एकाग्रता कक्ष",
        "description": "Camera-free silent sprint for builders, engineers, designers, and writers.",
        "pillar": "artha",
        "preset": "deep",
    },
    {
        "slug": "exam-prep",
        "title": "Exam Prep Sabha",
        "devanagari": "स्वाध्याय सभा",
        "description": "Steady Pomodoro hall for UPSC, JEE, NEET, GATE & university aspirants.",
        "pillar": "dharma",
        "preset": "deep",
    },
    {
        "slug": "quiet-reading",
        "title": "Quiet Reading & Rest",
        "devanagari": "मौन अध्ययन",
        "description": "Unhurried room for books, journaling, breathwork, and evening wind-down.",
        "pillar": "moksha",
        "preset": "night",
    },
]
_ROOM_SLUGS = {r["slug"] for r in CURATED_ROOMS}


def _prune_stale(now: datetime):
    cutoff = now - timedelta(seconds=95)
    FocusPresence.query.filter(FocusPresence.last_seen_at < cutoff).delete()


def _serialize_rooms(viewer_id: int | None = None) -> list[dict]:
    now = utcnow()
    _prune_stale(now)
    db.session.commit()

    active_rows = FocusPresence.query.order_by(FocusPresence.last_seen_at.desc()).all()
    by_room: dict[str, list[FocusPresence]] = {slug: [] for slug in _ROOM_SLUGS}
    for row in active_rows:
        by_room.setdefault(row.room_slug, []).append(row)

    out = []
    for meta in CURATED_ROOMS:
        members = by_room.get(meta["slug"], [])
        out.append(
            {
                **meta,
                "activeCount": len(members),
                "joined": any(m.user_id == viewer_id for m in members) if viewer_id else False,
                "participants": [
                    {
                        "displayName": m.display_name,
                        "pillar": m.pillar,
                        "statusNote": m.status_note,
                        "endsAt": m.ends_at.isoformat() if m.ends_at else None,
                        "isSelf": viewer_id == m.user_id,
                    }
                    for m in members[:24]
                ],
            }
        )
    return out


@rooms_bp.get("")
@jwt_required(optional=True)
def list_rooms():
    user = current_user()
    return jsonify({"rooms": _serialize_rooms(user.id if user else None)})


@rooms_bp.post("/<string:slug>/heartbeat")
@active_user_required
@limiter.limit("60 per minute")
def room_heartbeat(slug: str):
    if slug not in _ROOM_SLUGS:
        return jsonify({"error": "Focus room not found."}), 404
    user = current_user()
    data = request.get_json(silent=True) or {}
    pillar = (data.get("pillar") or "artha").strip().lower()
    if pillar not in PURUSHARTHAS:
        pillar = "artha"
    note = (data.get("statusNote") or "Deep Focus").strip()[:80] or "Deep Focus"
    try:
        mins_left = parse_int(data.get("minutesLeft"), 25, min_val=1, max_val=180)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    now = utcnow()
    # Keep each user in one room at a time for honest counts
    FocusPresence.query.filter(
        FocusPresence.user_id == user.id, FocusPresence.room_slug != slug
    ).delete()

    first_name = (user.name or "Aspirant").split()[0][:40]
    row = FocusPresence.query.filter_by(room_slug=slug, user_id=user.id).first()
    ends_at = now + timedelta(minutes=mins_left)
    if row:
        row.display_name = first_name
        row.pillar = pillar
        row.status_note = note
        row.ends_at = ends_at
        row.last_seen_at = now
    else:
        db.session.add(
            FocusPresence(
                room_slug=slug,
                user_id=user.id,
                display_name=first_name,
                pillar=pillar,
                status_note=note,
                ends_at=ends_at,
                last_seen_at=now,
            )
        )
    db.session.commit()
    return jsonify({"rooms": _serialize_rooms(user.id)})


@rooms_bp.post("/<string:slug>/leave")
@active_user_required
def leave_room(slug: str):
    user = current_user()
    FocusPresence.query.filter_by(room_slug=slug, user_id=user.id).delete()
    db.session.commit()
    return jsonify({"rooms": _serialize_rooms(user.id)})
